# Alternatives to Roborazzi

- [Compose Preview Screenshot Testing (Android only)](#compose-preview-screenshot-testing-android-only)
- [Paparazzi (Android only)](#paparazzi-android-only)
- [swift-snapshot-testing (SwiftUI host screens)](#swift-snapshot-testing-swiftui-host-screens)
- [Choosing when a project mixes them](#choosing-when-a-project-mixes-them)

Versions below were checked on 3 Dec 2026. Read the project's catalog first and keep what it uses.

## Compose Preview Screenshot Testing (Android only)

Google's tool turns `@Preview` composables annotated with `@PreviewTest` into host-side screenshot
tests rendered by Layoutlib. It is **alpha** (engine `0.0.1-alpha16`), and Google warns that its APIs may still change
substantially. Its known-issues list says it does not
support non-Android targets in KMP projects, so previews in `commonMain` are out of reach. Use it in
an Android-only module (for example `:androidApp`) when the team already drives UI work from
previews.

Two setups exist:

| | AGP test suites (recommended by Google) | Standalone plugin (deprecated, no longer maintained) |
|---|---|---|
| Needs | AGP 9.5.0-alpha03+, engine 0.0.1-alpha16+, JDK 17+ | AGP 8.5.0+ (Gradle tasks only), engine 0.0.1-alpha16, JDK 17+ |
| Flags in root `gradle.properties` | `android.experimental.enableScreenshotTest=true`, `android.experimental.testSuiteSupport=true` | `android.experimental.enableScreenshotTest=true` |
| Build file | `android { testOptions { screenshotTests.create("screenshotTest") { ... } } }` | plugin `com.android.compose.screenshot` + `screenshotTestImplementation(...)` |
| Test sources | `src/<suiteName>/kotlin/` | `src/screenshotTest/kotlin/` |
| Record | `update{SuiteName}{Target}{Variant}TestSuite`, e.g. `updateScreenshotTestDefaultDemoDebugTestSuite` | `update{Variant}ScreenshotTest`, e.g. `updateDebugScreenshotTest` |
| Verify | `test{SuiteName}{Target}{Variant}TestSuite` | `validate{Variant}ScreenshotTest` |
| Goldens | `src/{suiteName}{Target}{Variant}/reference/` | `src/screenshotTest{Variant}/reference/` |
| Report | `build/reports/tests/{taskName}/index.html` | `build/reports/screenshotTest/preview/{variant}/index.html` |

Test-suite setup with the version kept in the catalog:

```toml
[versions]
screenshot = "0.0.1-alpha16"

[libraries]
screenshot-validation-api = { module = "com.android.tools.screenshot:screenshot-validation-api", version.ref = "screenshot" }
androidx-compose-ui-tooling = { module = "androidx.compose.ui:ui-tooling" }
```

```kotlin
// androidApp/build.gradle.kts
android {
    testOptions {
        screenshotTests.create("screenshotTest") {
            engineVersion = libs.versions.screenshot.get()
            targetVariants.add("debug")
            dependencies {
                implementation(libs.androidx.compose.ui.tooling)
                implementation(libs.screenshot.validation.api)
            }
        }
    }
}
```

```kotlin
// androidApp/src/screenshotTest/kotlin/com/example/app/notes/NotesListPreviews.kt
@PreviewTest
@Preview(showBackground = true, uiMode = Configuration.UI_MODE_NIGHT_YES)
@Preview(showBackground = true, fontScale = 1.5f)
@Composable
fun NotesListPreview() {
    NotesTheme { NotesListContent(state = NotesListState(notes = NotesFixtures.notes), onAction = {}) }
}
```

Notes:

- Golden file names include a hash of the preview parameters; renaming a `@PreviewTest` function
  breaks the link to its golden, so re-record after a rename.
- Host tests are memory hungry: `android.compose.screenshot.maxHeapSize=4g` in `gradle.properties`.
- Task names come from the suite name, target and variant. List them with
  `./gradlew :androidApp:tasks --all | grep -i screenshot` before scripting CI.
- Roborazzi can also generate tests from previews (including CMP `@Preview` in `commonMain`, run as
  Android unit tests with Robolectric) through ComposablePreviewScanner. See the Roborazzi docs,
  "Experimental Compose Preview Support".

## Paparazzi (Android only)

Paparazzi renders Views and composables with Layoutlib on the JVM, without Robolectric. Latest
stable on Maven Central is **1.3.5**; the 2.0 line is still **alpha** (`2.0.0-alpha05.1`,
28 Sep 2026). 2.0.0-alpha04 requires Java 21+ to build; 2.0.0-alpha05 added support for the
Android KMP library plugin. The Roborazzi README notes that Paparazzi cannot share a test with
Robolectric. Keep it only where a module already uses it; do not mix both tools in one module.

```toml
[versions]
paparazzi = "2.0.0-alpha05.1"   # or the 1.3.x line the project already uses

[plugins]
paparazzi = { id = "app.cash.paparazzi", version.ref = "paparazzi" }
```

```kotlin
class NoteRowPaparazziTest {
    @get:Rule val paparazzi = Paparazzi(deviceConfig = DeviceConfig.PIXEL_5)

    @Test
    fun should_matchGolden_when_rowShowsNote() {
        paparazzi.snapshot { NotesTheme { NoteRow(note = NotesFixtures.notes.first(), onClick = {}) } }
    }
}
```

| Task | Effect |
|---|---|
| `recordPaparazziDebug` | writes goldens to `src/test/snapshots` (source-controlled) |
| `verifyPaparazziDebug` | fails on a diff; diffs under `build/paparazzi/failures` |
| `testDebug` | runs tests and writes an HTML report under `build/reports/paparazzi/` |

Paparazzi recommends Git LFS for snapshots. For a KMP-library-plugin module, check the task names
with `./gradlew :shared:tasks --all | grep -i paparazzi`; this skill has not verified them.

## swift-snapshot-testing (SwiftUI host screens)

Point-Free's library (MIT, latest **1.19.7**, 21 Oct 2026) snapshots SwiftUI views, UIKit view
controllers and plain values from XCTest or Swift Testing. Use it for screens written in SwiftUI in
the iOS host app. Compose Multiplatform screens are rendered by Compose, so use Roborazzi iOS for
those instead.

Add the package to the iOS test target (Xcode: File > Add Package Dependencies, or `Package.swift`):

```swift
.package(url: "https://github.com/pointfreeco/swift-snapshot-testing", from: "1.19.7"),
// test target dependency:
.product(name: "SnapshotTesting", package: "swift-snapshot-testing"),
```

```swift
// iosApp/iosAppTests/NotesListViewSnapshotTests.swift
import SnapshotTesting
import SwiftUI
import Testing
@testable import iosApp

@MainActor
@Suite(.snapshots(record: .missing))       // record only snapshots that have no reference yet
struct NotesListViewSnapshotTests {
    @Test func listWithNotesInDarkMode() {
        let view = NotesListView(notes: NotesFixtures.notes)
        assertSnapshot(
            of: view,
            as: .image(
                perceptualPrecision: 0.98,   // tolerate sub-visible colour noise only
                layout: .device(config: .iPhone13),
                traits: UITraitCollection(userInterfaceStyle: .dark)
            )
        )
    }
}
```

- The first run without a reference records it and **fails** on purpose; run again to compare.
- Record modes: `.all`, `.failed`, `.missing`, `.never`, per assertion (`record:`), per scope
  (`withSnapshotTesting(record:)`), per suite (`.snapshots(record:)`) or through the
  `SNAPSHOT_TESTING_RECORD` environment variable. Keep CI on `.never` so a missing golden fails.
- References go to a `__Snapshots__` folder next to the test file. Commit it.
- The project README warns that snapshots must be compared on the exact simulator that recorded
  them. Pin the Xcode version and simulator runtime in CI and record there.
- `precision` is the fraction of pixels that must match; `perceptualPrecision` is how close a pixel
  must be (0.98 to 0.99 approximates the human eye). Lower them only for a known noise source.
- Fonts and dynamic type: pass a fixed `preferredContentSizeCategory` in `traits` for font-scale
  variants instead of relying on the simulator setting.

## Choosing when a project mixes them

| UI layer | Tool |
|---|---|
| Compose Multiplatform screens in `commonMain` | Roborazzi: Android goldens via Robolectric, iOS goldens experimental |
| Android-only Compose screens in `:androidApp` | the project's existing tool; otherwise Roborazzi, or Compose Preview Screenshot Testing for preview-driven teams |
| SwiftUI screens in `iosApp` | swift-snapshot-testing |
| Whole-app flows on a device | not a screenshot unit test; use `kmp-maestro-e2e` |

One tool per layer. Two tools capturing the same composable double the goldens to review and
disagree about every anti-aliased edge.
