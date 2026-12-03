# Fix patterns: UI, end-to-end and screenshot tests

- [1. Compose UI tests v2: `StandardTestDispatcher` timing](#1-compose-ui-tests-v2-standardtestdispatcher-timing)
- [2. Maestro flows: waits and animations](#2-maestro-flows-waits-and-animations)
- [3. Screenshot tests: pixel noise](#3-screenshot-tests-pixel-noise)
- [4. Swift tests: repeat one case](#4-swift-tests-repeat-one-case)

These flakes have the same root as the unit-test ones: the test does not control time, animation or
the rendering environment. The sections below cover triage only. Writing the tests is owned by
`compose-multiplatform-ui-testing`, `kmp-maestro-e2e` and `kmp-screenshot-testing`.

## 1. Compose UI tests v2: `StandardTestDispatcher` timing

Compose Multiplatform 1.11 (May 2026) added the v2 `ComposeUiTest` APIs
(`androidx.compose.ui.test.v2.runComposeUiTest`) for non-Android targets and deprecated the v1
`runComposeUiTest`. v2 uses `StandardTestDispatcher` as the default test dispatcher instead of
`UnconfinedTestDispatcher`. Coroutines now run in event-queue order, as in production, and no longer
run eagerly.

Symptoms:

- a test that passed on v1 fails after the import moves to `...test.v2`;
- an assertion right after `performClick()` sees the old UI;
- a `LaunchedEffect`, or a ViewModel load started from composition, has not run yet when the test
  asserts;
- the test passes on one target and fails on another, or only under CI load.

Fixes:

- Let the test synchronise before it asserts: `waitForIdle()` (or `awaitIdle()` from a suspend
  context) after an action, and `waitUntil { … }` for a condition that depends on asynchronous work.
- Drive animations and delays with the test clock (`mainClock.advanceTimeBy(…)`) instead of
  waiting in real time.
- Give the screen fakes that return at once, or a `CompletableDeferred` gate that the test
  completes. A repository on a hard-coded `Dispatchers.IO` escapes the test clock here too.
- Do not go back to the deprecated v1 API, or force an unconfined dispatcher, only to hide the
  ordering. That hides the same race users will hit. The v2 `effectContext` parameter exists to set
  the coroutine context of compositions; read its documentation before you override it.

## 2. Maestro flows: waits and animations

Maestro waits for the UI to settle, and `assertVisible` keeps retrying up to a default timeout of
7 seconds. Most Maestro flakes are steps that need longer than that, or taps that land while
something is still moving.

| Symptom | Cause | Fix |
|---|---|---|
| First step after `launchApp` fails on CI only | Cold start on a slow emulator takes longer than the default wait | `extendedWaitUntil` with `visible: { id: "<screen>_screen" }` and a `timeout` (milliseconds) for that step only |
| Tap hits the wrong element or nothing | The tap landed during a transition or list animation | Disable system animations on CI emulators (`adb shell settings put global window_animation_scale 0`, the same for `transition_animation_scale` and `animator_duration_scale`); `waitForAnimationToEnd` before the tap |
| Passes locally, fails in another language or after a copy change | `text:` selectors | Select by `id:` (a `testTag` exposed with `testTagsAsResourceId` on Android); see `mobile-accessibility-test-ids` |
| Fails only when data differs | Live backend data | A fixed test account or a fake backend |
| Element "not found" on iOS but visible | The id is not in the accessibility tree | Inspect the tree (Maestro MCP `inspect_screen`, or `maestro hierarchy`) before changing waits |

- `waitForAnimationToEnd` **succeeds** when its timeout (default 15 seconds) runs out while the
  animation is still running. It does not prove the screen is static.
- Maestro has a `retry` command for flows. Treat it like a test-retry plugin: it hides the cause.
- Reproduce with a loop (`for i in $(seq 1 20); do maestro test flow.yaml || break; done`) on the
  same device type CI uses, and keep the failure's screenshot and hierarchy.

## 3. Screenshot tests: pixel noise

Google's Android Bench 2.0 methodology reports that pixel-diffing tools such as Dropshots produced
up to 47.5% pixel diffs on semantically correct screens. The differences came from system-level
noise: status-bar time, battery icons and font anti-aliasing
([Android Bench 2.0 methodology](https://developer.android.com/bench/methodology/2)). A screenshot
test that compares whole device screens therefore fails on correct UI.

- Capture the composable, not the device screen, so the status bar and system UI are not in the image.
- Record and compare goldens on the same OS and CI image. Font rendering differs between macOS and
  Linux, and between emulator images.
- Fix every input: clock, locale, font scale, dark mode, data, and animations (capture at a fixed
  frame).
- If a tolerance is needed, set a small one per test or per module, with a comment that says why.
  Raising one global threshold until CI passes also hides real regressions.
- Never re-record goldens to make CI green without reading the diff images.

Tool setup (Roborazzi, Compose Preview Screenshot Testing and others) is in `kmp-screenshot-testing`.

## 4. Swift tests: repeat one case

For XCTest or Swift Testing tests in the iOS host app or in a Swift package:

```bash
# Swift 6.4+ (ST-0024): repeat only the test cases that meet the condition, not the whole target
swift test --filter NotesStoreTests --maximum-repetitions 50 --repeat-until fail

# Xcode project: repeat in xcodebuild (confirm the flags with `man xcodebuild` for your Xcode)
xcodebuild test -project iosApp/iosApp.xcodeproj -scheme iosApp \
  -destination 'platform=iOS Simulator,name=<simulator>' \
  -only-testing:iosAppTests/NotesStoreTests -test-iterations 50 -run-tests-until-failure
```

- `--repeat-until` takes `pass` or `fail`. Without it, every test repeats the maximum number of
  times.
- Before Swift 6.4, a repetition condition met by one case repeated every test in the target. From
  6.4 (ST-0024), only the matching case repeats.
- The underlying Swift Testing flag is `--repetitions`; `swift test` names it `--maximum-repetitions`.
