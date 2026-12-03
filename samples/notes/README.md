# Notes sample (Kotlin Multiplatform)

A small, real Compose Multiplatform app for Android and iOS: a notes list and a note editor,
stored in Room. It is the **test bed for the skills in this repository** — UI tests, screenshot
tests, Maestro flows and snippet compilation are run against it. Keep it small and keep the
[test tag contract](#test-tag-contract) stable.

## Layout

| Path | What |
|---|---|
| `shared/` | `com.android.kotlin.multiplatform.library` + Kotlin Multiplatform: targets `android`, `iosArm64`, `iosSimulatorArm64` (no `iosX64`, no `androidTarget`). All UI, ViewModels, Room and Koin live in `commonMain`. Framework `SharedKit` (static). |
| `androidApp/` | `com.android.application` with AGP built-in Kotlin. `MainActivity` hosts `App()` and enables `testTagsAsResourceId`. |
| `iosApp/` | Xcode project. SwiftUI `@main App` with a `WindowGroup` (scene-based lifecycle) hosting `MainViewController()` through `UIViewControllerRepresentable`. A Run Script phase calls `./gradlew :shared:embedAndSignAppleFrameworkForXcode`. |
| `shared/schemas/` | Room schema JSON, one file per database version. Commit it. |
| `shared/screenshots/` | Roborazzi iOS goldens. Commit them. |
| `.maestro/` | Maestro flows (added separately). |

Package `com.example.app`; application id and iOS bundle id `com.example.app.notes`.
Architecture: Composable → ViewModel (one immutable `UiState` per screen as `StateFlow`, updated with
`_state.update { }`; one-off events through a `Channel`) → `NoteRepository` → Room DAO.
Navigation 3 (`NavDisplay` + a serializable back stack) moves list → editor → back.

## Versions (checked 2026-12-03)

All versions are pinned only in [`gradle/libs.versions.toml`](gradle/libs.versions.toml).

| Component | Version | Source |
|---|---|---|
| Kotlin | 2.5.0 | Maven Central `kotlin-gradle-plugin`; kotlinlang.org multiplatform compatibility guide |
| Android Gradle Plugin | 9.4.1 | Google Maven; Kotlin 2.5.0 tested AGP range is 8.8.2–9.4.1 |
| Gradle | 9.8.1 | services.gradle.org (sha256 pinned in the wrapper). AGP 9.4 needs ≥ 9.6.0; Kotlin 2.5.0 supports 8.14–9.8.1 |
| KSP | 2.3.15 | github.com/google/ksp releases (needs KGP ≥ 2.2.10) |
| Compose Multiplatform | 1.13.0 | compose-multiplatform CHANGELOG (needs compileSdk 37.1, minSdk 24) |
| Material 3 (CMP) | 1.13.0 | same CHANGELOG (based on Jetpack Material3 1.5.0) |
| Lifecycle (CMP) | 2.11.0 | same CHANGELOG |
| Navigation 3 (CMP) | 1.2.0 | same CHANGELOG (`org.jetbrains.androidx.navigation3:navigation3-ui`) |
| Room 3 / SQLite bundled | 3.0.3 / 2.7.1 | Google Maven (`androidx.room3`, `androidx.sqlite`) |
| Koin | 4.2.2 | Maven Central (classic DSL, no compiler plugin) |
| kotlinx-coroutines / serialization | 1.11.0 / 1.13.0 | Maven Central |
| activity-compose | 1.13.0 | Google Maven |
| Compose UI test (Jetpack, device tests) / androidx.test runner | 1.13.0 / 1.7.0 | Google Maven |
| Roborazzi | 1.81.0 | Maven Central; takahirom.github.io/roborazzi/compose-multiplatform.html |
| SDK levels | compileSdk 37.1, targetSdk 36, minSdk 24 | |
| iOS deployment target | 18.5 | Compose's bundled ICU object is built for iOS 18.5 |

The `org.jetbrains.compose` Gradle plugin is not applied: the sample uses no Compose resources,
all Compose libraries are declared by coordinate, and with AGP 9.4.1 the plugin's
`copyAndroidDeviceTestComposeResourcesToAndroidAssets` task fails configuration validation for the
Android device-test variant.

## Build and test

Requirements: JDK 17+ (21 used), Android SDK with platform `android-37.1`, Xcode 27 with an iOS
27 simulator. Gradle reads the SDK from `ANDROID_HOME` or an uncommitted `local.properties`.

```bash
export ANDROID_HOME="$HOME/Library/Android/sdk"   # or write sdk.dir to local.properties

./gradlew :shared:testAndroidHostTest            # commonTest on the JVM (skips *UiTest classes)
./gradlew :shared:iosSimulatorArm64Test          # commonTest + iosTest on the iOS simulator, incl. Compose UI tests
./gradlew :shared:connectedAndroidDeviceTest     # commonTest incl. Compose UI tests on a device or emulator
./gradlew :androidApp:assembleDebug              # Android APK

./gradlew :shared:recordRoborazziIosSimulatorArm64   # re-record iOS screenshot goldens
./gradlew :shared:verifyRoborazziIosSimulatorArm64   # fail on screenshot differences

xcodebuild -project iosApp/iosApp.xcodeproj -scheme iosApp \
  -destination 'platform=iOS Simulator,name=iPhone 17' -configuration Debug build
```

Or open `iosApp/iosApp.xcodeproj` in Xcode and run the `iosApp` scheme.

Tests:

- `NotesListViewModelTest` (commonTest) — ViewModel against a fake repository with
  `kotlinx-coroutines-test`.
- `NotesListContentUiTest` (commonTest) — Compose UI test on the v2 API
  (`androidx.compose.ui.test.v2.runComposeUiTest`). Runs on iOS and as an Android device test;
  common Compose UI tests cannot run as Android host tests, so `testAndroidHostTest` filters out
  `*UiTest`.
- `NotesListScreenshotTest` (iosTest) — Roborazzi screenshot of the list. Roborazzi's iOS support
  is experimental.

## Test tag contract

Set with `Modifier.testTag` (constants in `shared/.../ui/TestTags.kt`). On Android, `MainActivity`
sets `testTagsAsResourceId = true` at the root, so UiAutomator and Maestro see them as resource ids.

| Tag | Element |
|---|---|
| `notes_list` | The list of notes (only when there is at least one note) |
| `note_row_<id>` | One note row; `<id>` is the Room id |
| `empty_state` | "No notes yet" text |
| `add_note_button` | "New note" floating action button |
| `editor_title_field` | Editor title field |
| `editor_body_field` | Editor body field |
| `save_note_button` | Editor "Save" action (disabled while title and body are blank) |
| `editor_back_button` | Editor "Back" action (leaves without saving) |
