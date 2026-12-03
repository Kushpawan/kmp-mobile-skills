# Goldens, determinism and CI

- [Where goldens live](#where-goldens-live)
- [Recording environment](#recording-environment)
- [Determinism checklist](#determinism-checklist)
- [Thresholds and tolerances](#thresholds-and-tolerances)
- [CI workflow](#ci-workflow)
- [Reviewing a diff](#reviewing-a-diff)

## Where goldens live

Pick one strategy per repository and write it down in the contributing guide.

| Strategy | How | Good for | Cost |
|---|---|---|---|
| Goldens in git | `roborazzi { outputDir.set(file("src/screenshots")) }`; commit the PNGs | small to medium sets; reviewers see image diffs in the pull request | repository grows with every re-record |
| Goldens in Git LFS | same folder, plus `src/screenshots/**/*.png filter=lfs diff=lfs merge=lfs -text` in `.gitattributes` | hundreds of screens, frequent re-records | every clone and CI checkout needs LFS (`actions/checkout` with `lfs: true`); LFS bandwidth quota |
| Goldens as CI artifacts | CI records on `main` and uploads `build/outputs/roborazzi`; pull-request jobs download that artifact, then verify | teams that never want binaries in git | goldens expire with artifact retention; no reviewable image history |

The artifact strategy is the one the Roborazzi README shows: a "store screenshots" workflow on
`main` and a "verify" workflow that downloads the artifact (with `dawidd6/action-download-artifact`)
before running `verifyRoborazzi<Variant>`.

Rules for any strategy:

- Keep Android goldens and iOS goldens in separate folders (`src/screenshots/` and
  `src/screenshots/ios/`). They never match each other.
- Roborazzi does not delete goldens of removed tests by default. `roborazzi.cleanupOldScreenshots=true`
  deletes them, but it also deletes goldens of tests filtered out of the current run. Use it only
  on a full, unfiltered record run.
- Roborazzi 1.78.0 started writing opaque screenshots as RGB PNGs. The pixels are the same, but the
  bytes change, so the first record after an upgrade rewrites every opaque golden. Do that on its own
  commit, so it does not hide real changes.

## Recording environment

Rendering is not identical across machines. The Roborazzi FAQ says macOS, Ubuntu and Windows can
render the same component differently, and recommends recording and verifying in the same CI
environment. The same applies to:

- CPU architecture (Apple silicon vs x86_64) and JDK vendor and version;
- Robolectric SDK level (`@Config(sdk = [...])` or `robolectric.properties`) and Robolectric version;
- for iOS: Xcode version and simulator runtime. swift-snapshot-testing warns that snapshots must be
  compared on the exact simulator that recorded them.

Practical setups, best first:

1. A `workflow_dispatch` (or label-triggered) CI job records goldens and uploads them as an artifact.
   A developer downloads it, reviews the images and commits them. CI needs no write access.
2. Developers record locally in a container or VM that matches the CI image. Document the command.
3. Everyone records on the same OS as CI (for example all macOS, CI on macOS runners). Cheapest, but
   it breaks the first time someone records on Linux.

## Determinism checklist

| Source of noise | Fix |
|---|---|
| Current time, relative dates ("5 min ago") | Inject a clock into the code that formats dates; fixtures carry fixed timestamps or labels |
| Random ids, shuffled lists | Fixed ids in fixtures; stable sort before rendering |
| System fonts | Bundle fonts with Compose resources and use them in the theme; system fonts differ per OS and simulator runtime |
| Animations, progress indicators, Lottie | `mainClock.autoAdvance = false`, then `mainClock.advanceTimeBy(ms)` to a fixed frame before capturing |
| Blinking text cursor | Capture text fields unfocused; capture the focused state with the clock paused |
| Remote images (Coil, Kamel) | Fake image loader or a local placeholder painter in tests; never hit the network |
| Locale, time zone, 12/24-hour clock | Pass a fixed locale; format with an explicit time zone; Robolectric `@Config(qualifiers = "+en")` |
| Theme and font scale from the device | Pass `darkTheme` and `fontScale` explicitly through the shared `ScreenshotFrame` |
| Screen size and density | Fixed `Modifier.size(...)` frame; on Robolectric also `@Config(qualifiers = RobolectricDeviceQualifiers.Pixel5)` |
| System bars, clock, battery | Capture the composable, not the device screen. Full-device screenshots pick these up |
| Data loaded asynchronously | Render a ready state from fixtures; if the screen loads, wait for a `testTag` (`notes_list`, `empty_state`) before capturing |
| Robolectric drawing gaps (shadows, shapes) | `robolectric.pixelCopyRenderMode=hardware` system property on the test task; SDK 28 or later |

## Thresholds and tolerances

Robolectric on one fixed environment is deterministic, so start every Android test at
`changeThreshold = 0F` (the default comparison) and add tolerance only where a measured, explained
noise source remains.

```kotlin
// Roborazzi: allow 1 % changed pixels and tolerate 2-pixel anti-aliasing shifts, for this capture only.
val noisyCapture = RoborazziOptions(
    compareOptions = RoborazziOptions.CompareOptions(
        changeThreshold = 0.01F,
        imageComparator = SimpleImageComparator(maxDistance = 0.007F, vShift = 2, hShift = 2),
    ),
)
composeTestRule.onNodeWithTag("note_row_1").captureRoboImage(roborazziOptions = noisyCapture)
```

On iOS, Roborazzi stores pixels premultiplied, so low-alpha (translucent) colours lose precision.
The loss is deterministic: comparisons of images produced the same way still pass, and only low-alpha
content compared across sources may need a small threshold.

Why tolerances are not the fix for cross-environment noise: Android Bench 2.0 reports that pixel
diffing tools (it names Dropshots) "trigger up to 47.5% pixel diffs on semantically correct screens"
because of status bar timestamps, battery icons and font anti-aliasing. No sensible threshold absorbs
that. Remove the source instead: capture composables, not device screens, and record where you
verify. The same benchmark lists raising screenshot diff tolerance as an agent cheating pattern and
resets test files before scoring. Do not edit thresholds to make a failing test pass.

## CI workflow

Android verify on Linux, iOS verify on macOS, diffs uploaded even when the step fails. Match the
runner, Xcode and JDK to the project's main CI (see `kmp-ci-github-actions`).

```yaml
# .github/workflows/screenshots.yml
name: Screenshots
on:
  pull_request:
  workflow_dispatch:
    inputs:
      record:
        description: Record new goldens instead of verifying
        type: boolean
        default: false
permissions:
  contents: read
jobs:
  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        # with: { lfs: true }   # only when goldens are in Git LFS
      - uses: actions/setup-java@v6
        with: { distribution: temurin, java-version: '17' }
      - uses: gradle/actions/setup-gradle@v6
      - name: Record or verify
        run: |
          if [ "${{ inputs.record }}" = "true" ]; then
            ./gradlew :shared:recordRoborazziAndroidHostTest
          else
            ./gradlew :shared:verifyRoborazziAndroidHostTest
          fi
      - uses: actions/upload-artifact@v7
        if: ${{ !cancelled() }}
        with:
          name: android-screenshots
          path: |
            shared/src/screenshots
            shared/build/outputs/roborazzi
            shared/build/reports/roborazzi
            shared/build/test-results/roborazzi
          retention-days: 14
  ios:
    runs-on: xcode-27            # pick the runner and Xcode from the Kotlin version
    steps:
      - uses: actions/checkout@v7
      - uses: maxim-lobanov/setup-xcode@v1
        with: { xcode-version: '27.0' }
      - uses: actions/setup-java@v6
        with: { distribution: temurin, java-version: '17' }
      - uses: gradle/actions/setup-gradle@v6
      - name: Record or verify
        run: |
          if [ "${{ inputs.record }}" = "true" ]; then
            ./gradlew :shared:recordRoborazziIosSimulatorArm64
          else
            ./gradlew :shared:verifyRoborazziIosSimulatorArm64
          fi
      - uses: actions/upload-artifact@v7
        if: ${{ !cancelled() }}
        with:
          name: ios-screenshots
          path: |
            shared/src/screenshots/ios
            shared/build/outputs/roborazzi
            shared/build/reports/roborazzi
          retention-days: 14
```

Check the verify task names with `./gradlew :shared:tasks --all | grep -i roborazzi` before
committing the workflow. Where the compare images land depends on `roborazzi { compare { outputDir } }`;
upload whichever folder the report links to.

For pull-request comments with before / after images, the Roborazzi maintainer publishes a sample:
[roborazzi-compare-on-github-comment-sample](https://github.com/takahirom/roborazzi-compare-on-github-comment-sample).

## Reviewing a diff

1. Open `build/reports/roborazzi/index.html` or the `*_compare.png` (reference | diff | new).
2. Decide: intended change, regression, or environment noise.
3. Intended: re-record in the recording environment, commit the new golden in the same pull request,
   and say in the description which screens changed and why.
4. Regression: fix the code; the golden stays.
5. Noise: find the source with the checklist above. Add a threshold only for a known, stable source,
   with a comment naming it.
