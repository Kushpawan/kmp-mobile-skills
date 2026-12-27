---
name: compose-multiplatform-calf
description: 'Use when a Compose Multiplatform app should look native on iOS from shared code, or already uses Calf (com.mohamedrejeb.calf) — AdaptiveButton, AdaptiveSwitch, AdaptiveAlertDialog, AdaptiveBottomSheet, AdaptiveDatePicker, AdaptiveTopBar, AdaptiveNavDisplay, Cupertino or Liquid Glass controls, SF Symbols, or its file/image/camera picker, share sheet, WebView, runtime permissions, KmpFile, foldable and iPhone Duo panes. Also for "my iOS app looks like Android", an iOS bar that slides with the page, an unresolved Calf artifact, or a Calf and Compose version mismatch.'
license: Apache-2.0
compatibility: Kotlin Multiplatform project with Compose Multiplatform UI in commonMain. Calf 1.0.0 needs Compose Multiplatform 1.13, minSdk 24 and compileSdk 37.1; older projects use an older Calf. iOS steps need macOS with Xcode.
metadata:
  category: ui
  platforms: android, ios
---

# Calf: native look and platform APIs for Compose Multiplatform

[Calf](https://github.com/MohamedRejeb/Calf) (Compose Adaptive Look & Feel, Apache-2.0) gives one
common composable per control: Material 3 on Android, Cupertino on iOS, Liquid Glass on iOS 26+. It
also wraps the system pickers, share sheet, WebView and permissions. **Core principle:** the version
of Calf follows the version of Compose, and most `ios*` parameters are plain data that you must fill
in yourself, or iOS shows an empty control.

API facts here were checked against the 0.13.0, 0.14.0 and 1.0.0 sources (December 2026). For any
other version, check the source of that tag before you write the call.

## When to use

- Shared Compose UI should feel native on iOS without a separate SwiftUI screen.
- Shared code needs a file, photo or camera picker, a save dialog, a share sheet, a WebView or a
  runtime permission.
- Adding, upgrading or debugging a `com.mohamedrejeb.calf` dependency.

## When not to use

- The iOS UI is SwiftUI over shared logic → `kmp-swiftui-interop`.
- The app has a brand design system that must look the same on both platforms → keep it, and use
  `compose-design-system-component`. Calf ignores much of a custom style on iOS.
- The project already has a library for the job (FileKit, moko-permissions, its own `expect`/`actual`
  picker) → keep it. Do not add a second one.
- Ordinary navigation with Compose transitions → `compose-multiplatform-navigation`.

## Step 0 — Read the project first

1. Read `gradle/libs.versions.toml`: Kotlin, Compose Multiplatform, Material 3, `minSdk`,
   `compileSdk`, navigation library, and any existing Calf, picker or permission library.
2. Find the iOS framework block (`binaries.framework`, XCFramework or CocoaPods) and the
   `ComposeUIViewController` entry point in `iosMain`.
3. Find the design-system wrappers. If screens call `AppButton`, put Calf **inside** `AppButton`;
   do not scatter `Adaptive*` calls through the screens.
4. Note how strings are localised. `iosTitle` and dialog texts are `String`, so use `stringResource`.

## Workflow

### 1. Pick the Calf version

| Calf | Built with Kotlin | Built with Compose | Android |
|---|---|---|---|
| 1.0.0 | 2.5.0 | 1.13.0 | minSdk 24, compileSdk 37.1 |
| 0.14.0 | 2.4.20 | 1.12.0 | minSdk 23, compileSdk 37 |
| 0.13.0 | 2.4.10 | 1.11.1 | minSdk 23, compileSdk 36 |
| 0.12.0 | 2.3.20 | 1.10.3 | see the [table for older versions](https://mohamedrejeb.github.io/Calf/installation/) |

Take the newest row whose **Compose version is not above the project's**, and whose Kotlin is the same
minor or older. Gradle resolves to the highest version it sees, so a newer Calf silently upgrades
Compose and Material 3 for the whole app. If the feature needs 1.0.0 and the project is older, say so
and do the upgrade as its own change (`kmp-toolchain-upgrade`).

**Not everything exists in every version:**

| Feature | 0.13.0 | 0.14.0 | 1.0.0 |
|---|---|---|---|
| Adaptive controls, dialog, sheet, bars, scaffold | yes | yes | yes, more parameters |
| Date range and compact date picker, `selectableDates`, `DateBounds` | no | yes | yes |
| File picker, save dialog, share, camera, WebView, permissions | yes | yes | yes |
| `onError` on the picker and saver; `getSize`, `getMimeType`, bookmarks on `KmpFile` | no | no | yes |
| `AdaptiveBarHostUIViewController`, `UIKitUIBarButtonItem.back`, item `label` | no | no | yes |
| `sheetGesturesEnabled`; `skipHiddenState` and `initialValue` on the sheet state | no | no | yes |
| `calf-navigation`, `calf-foldable`, `calf-foldable-navigation3` | not published | not published | yes, experimental |

`calf-geo`, `calf-maps`, `calf-media` and `calf-notifications` are folders in the repository with no
published artifact. Do not depend on them.

### 2. Add only the artifacts you need

```toml
# gradle/libs.versions.toml
[versions]
calf = "0.14.0" # from the table above

[libraries]
calf-ui = { module = "com.mohamedrejeb.calf:calf-ui", version.ref = "calf" }
calf-file-picker = { module = "com.mohamedrejeb.calf:calf-file-picker", version.ref = "calf" }
calf-permissions-camera = { module = "com.mohamedrejeb.calf:calf-permissions-camera", version.ref = "calf" }
```

```kotlin
// build.gradle.kts of the module that builds the iOS framework
kotlin {
    listOf(iosArm64(), iosSimulatorArm64()).forEach { target ->
        target.binaries.framework {
            export(libs.calf.ui) // Calf's docs require this for calf-ui on iOS
        }
    }
    sourceSets.commonMain.dependencies {
        api(libs.calf.ui) // `api`, because only api dependencies can be exported
        implementation(libs.calf.file.picker)
    }
}
```

Only `calf-ui` needs the export. Add **one permission module per permission**. The umbrella
`calf-permissions` links Bluetooth, Contacts, Calendar and Location into the iOS binary, and App
Review can ask for a usage text for each one.

### 3. Opt in

| Annotation | Needed for | Without it |
|---|---|---|
| `ExperimentalCalfUiApi` | top bar, navigation bar, toolbar, scaffold, drop-down, `AdaptiveBasicAlertDialog`, bar host | warning |
| `ExperimentalCalfApi` | save dialog, share launcher | **error** |
| `ExperimentalPermissionsApi` | all permission state | **error** |
| `ExperimentalCalfNavigationApi` | all of `calf-navigation` | **error** |
| `ExperimentalMaterial3Api` (Material 3, not Calf) | `rememberAdaptiveSheetState`; on Calf 0.14.0 also `rememberAdaptiveDatePickerState` | **error** |
| `ExperimentalCalfFoldableApi`, `CalfIosOnlyApi` | foldable values, `ios*` values | warning |

Opt in at the wrapper or screen that uses the API, not for the whole module. That keeps the
experimental surface easy to find on the next upgrade.

### 4. Use the components

Fill in **both** halves: the Material slots and the `ios*` data.

```kotlin
@Composable
fun DeleteNoteDialog(onConfirm: () -> Unit, onDismiss: () -> Unit) {
    AdaptiveAlertDialog(
        onConfirm = onConfirm,
        onDismiss = onDismiss,
        title = stringResource(Res.string.delete_note_title),
        text = stringResource(Res.string.delete_note_message),
        confirmText = stringResource(Res.string.delete),
        dismissText = stringResource(Res.string.cancel),
        // The defaults are the other way round: Cancel would be red and Delete plain.
        iosConfirmButtonStyle = AlertDialogIosActionStyle.Destructive,
        iosDismissButtonStyle = AlertDialogIosActionStyle.Cancel,
    )
}
```

- Controls, dialogs, sheets, pickers, bars and icons: [references/ui-components.md](references/ui-components.md).
- Files, camera, share, WebView and permissions: [references/platform-apis.md](references/platform-apis.md).
- `calf-navigation`, the iOS bar host and foldables (1.0.0): [references/navigation-and-foldables.md](references/navigation-and-foldables.md).

### 5. Keep the layers clean

Launchers and permission states are created in a composable. The composable passes the result to the
ViewModel as an action; the ViewModel reads bytes, validates and uploads. Do not read a picked file
or call a repository in the composable, and do not hold a launcher in a ViewModel.

```kotlin
val picker = rememberFilePickerLauncher(
    type = FilePickerFileType.Image,
    selectionMode = FilePickerSelectionMode.Single,
    onResult = { files -> files.firstOrNull()?.let(viewModel::onPhotoPicked) }, // empty list = cancelled
)
AdaptiveButton(onClick = picker::launch) { Text(stringResource(Res.string.add_photo)) }
```

## Quick reference

| Need | Artifact | API |
|---|---|---|
| Button, switch, slider, spinner | `calf-ui` | `AdaptiveButton`, `AdaptiveIconButton`, `AdaptiveSwitch`, `AdaptiveSlider`, `AdaptiveCircularProgressIndicator` |
| Dialog, sheet, menu | `calf-ui` | `AdaptiveAlertDialog`, `AdaptiveBottomSheet`, `AdaptiveDropDown` |
| Date and time | `calf-ui` | `AdaptiveDatePicker`, `AdaptiveTimePicker` and their `rememberAdaptive…State` |
| Bars | `calf-ui` | `AdaptiveScaffold`, `AdaptiveTopBar`, `AdaptiveNavigationBar`, `AdaptiveToolbar` |
| iOS press feedback | `calf-ui` | `Modifier.adaptiveClickable` |
| SF Symbol names (iOS only) | `calf-ui` | `UIKitImage.SystemName(SFSymbol.houseFill)` |
| Apple-style icons everywhere | `calf-cupertino-icons` | `CupertinoIcon(CupertinoIcons.houseFill)` |
| Pick or save a file | `calf-file-picker` | `rememberFilePickerLauncher`, `rememberFileSaverLauncher` |
| Show a picked file with Coil 3 | `calf-file-picker-coil` | `KmpFileFetcher.Factory()` |
| Take a photo | `calf-camera-picker` | `rememberCameraPickerLauncher` |
| Share | `calf-share` | `rememberShareLauncher`, `ShareContent` |
| Web page | `calf-webview` | `WebView`, `rememberWebViewState` |
| Permission | `calf-permissions-<name>` | `rememberPermissionState(Permission.Camera)` |

## Verify

Report every check as **PASS**, **FAIL** or **NOT RUN (reason)**; never claim one you did not run.
Task names depend on the module; list them with `./gradlew :composeApp:tasks --all`.

```bash
./gradlew :composeApp:dependencyInsight --dependency org.jetbrains.compose.foundation --configuration iosSimulatorArm64CompileKlibraries
./gradlew :composeApp:assembleDebug
./gradlew :composeApp:linkDebugFrameworkIosSimulatorArm64    # links the exported calf-ui
```

The first command must show the project's own Compose version, not a higher one requested by Calf.
Compiling proves little about look, so run the screen and check:

1. Android, and iOS **both** on 26+ (Liquid Glass) and below (Cupertino): they are separate code paths.
2. Dark mode, and the largest text size, on both platforms.
3. The iOS title, bar items, tab titles and menu items are present and localised.
4. Pickers: pick, cancel, and pick twice. Permissions: allow, deny, deny again, then change in Settings.
5. VoiceOver and TalkBack read every control; UI-test ids still resolve (`mobile-accessibility-test-ids`).

## Common mistakes

| Mistake | Why it bites | Fix |
|---|---|---|
| Newest Calf on an older Compose | Gradle upgrades Compose for the whole app; `compileSdk` errors follow | Choose from the version table |
| `implementation(libs.calf.ui)` plus `export` | Only `api` dependencies can be exported | `api` + `export` in the framework module |
| Only the Material slots filled in | Empty title, bar or menu on iOS, with no compiler error | Fill in `iosTitle`, `iosItems`, `iosLeadingItems`, `iosTrailingItems` |
| Default dialog styles on a delete dialog | `iosDismissButtonStyle` defaults to `Destructive`: Cancel is red | Set both styles |
| Expecting `shape`, `border`, `elevation` on iOS | Material only, ignored | Accept the system shape, or use your own component |
| `AdaptiveSwitch(colors = …)` for brand colours | iOS 26+ ignores `colors` for the switch | Accept the system colours there |
| One meaning for `shouldShowRationale` | `true` on iOS means already denied, so no prompt will appear; on Android it means you may ask again | Branch as in `references/platform-apis.md` |
| Camera picker without a `FileProvider` | Android throws on launch; Calf does not declare one | Declare `${applicationId}.provider` |
| Waiting for a camera cancel callback | `onResult` is not called on cancel | Never show a blocking loader around it |
| Local time in the date picker | The state holds UTC midnight; the day shifts west of UTC | Convert with `TimeZone.UTC` in both directions |
| Umbrella `calf-permissions` | Links every permission framework on iOS | One module per permission |
| `calf-navigation` next to an existing `NavHost` | Two owners of the back stack | Migrate a whole graph, or use the bar host |

## Related skills

- `compose-design-system-component` — wrap Calf controls in the app's own components.
- `compose-multiplatform-screen` — where launchers and permission states meet the ViewModel.
- `compose-multiplatform-navigation` — Navigation 3 and navigation-compose without native containers.
- `kmp-toolchain-upgrade` — reach Compose 1.13 for Calf 1.0.0.
- `kmp-gradle-version-catalog`, `kmp-expect-actual`, `mobile-platform-parity`.
- [Calf documentation](https://mohamedrejeb.github.io/Calf/) and its
  [sample app](https://github.com/MohamedRejeb/Calf/tree/main/sample).
