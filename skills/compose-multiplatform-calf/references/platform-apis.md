# Calf platform APIs

Contents: [File picker](#file-picker) · [KmpFile](#kmpfile) · [Save dialog](#save-dialog) ·
[Camera](#camera) · [Share](#share) · [Permissions](#permissions) · [WebView](#webview)

## File picker

`rememberFilePickerLauncher(type, selectionMode, settings, onResult)` from
`com.mohamedrejeb.calf.picker`. The system photo picker and document picker need **no permission** on
either platform, so do not request a gallery permission just to pick a photo.

- Types: `Image`, `Video`, `ImageVideo`, `Audio`, `Document`, `Pdf`, `Text`, `Folder`, `All`,
  `Custom(listOf("application/json"))` (MIME types), `Extension(listOf("csv"))`.
- Selection: `Single`, `Multiple`, `Multiple(maxItems = 5)`.
- Cancel gives `onResult` an empty list.
- `onError` (**1.0.0**) is called before `onResult` when picking fails. Before 1.0.0 a failure is not
  reported.
- iOS converts HEIC photos to JPEG by default. Set
  `FilePickerSettings(imageRepresentationMode = ImageRepresentationMode.Current)` to keep the original.

To show a `KmpFile` with Coil 3, add `calf-file-picker-coil` and register
`KmpFileFetcher.Factory()` in the app's one `ImageLoader`.

## KmpFile

`KmpFile` (`com.mohamedrejeb.calf.io`) wraps a `content:` URI on Android and a file URL on iOS. It is a
common type, so a ViewModel can take it. To keep the ViewModel testable, turn it into bytes or an
upload source behind an interface in the data layer.

| Call | Note |
|---|---|
| `readByteArray()` | Suspends; loads the whole file into memory |
| `source()` | 0.14.0+. A kotlinx-io `RawSource`: stream large files and close it |
| `getName()`, `exists()`, `isDirectory()` | |
| `getPath()` | 1.0.0: a real path, and **`null` for Android `content:` URIs**. Before 1.0.0 it returned the URI string |
| `toUriString()`, `getSize()`, `getMimeType()` | **1.0.0** |
| `createBookmark()`, `KmpFile.fromBookmark(…)`, `releaseBookmark()` | **1.0.0**. The only way to keep access after a restart; a stored URI string is not enough |

Check the size before you read. Copy the file into app storage if you need it later.

## Save dialog

`rememberFileSaverLauncher(onResult)` needs `ExperimentalCalfApi`. Call
`launch(bytes = …, baseName = "export", extension = "csv")`, or pass `file = kmpFile` to avoid loading
it into memory. `onResult(null)` means cancelled; before 1.0.0 it can also mean failed.

## Camera

`rememberCameraPickerLauncher { file -> }` from `calf-camera-picker`. The docs barely cover it; these
points come from the source.

**Android.** The module declares no `FileProvider`, but asks for the authority `<applicationId>.provider`.
Add it to the app manifest, or `launch()` throws:

```xml
<provider
    android:name="androidx.core.content.FileProvider"
    android:authorities="${applicationId}.provider"
    android:exported="false"
    android:grantUriPermissions="true">
    <meta-data android:name="android.support.FILE_PROVIDER_PATHS" android:resource="@xml/filepaths" />
</provider>
```

```xml
<!-- res/xml/filepaths.xml: Calf writes the photo to cacheDir -->
<paths><cache-path name="cache" path="." /></paths>
```

- If the app already has a `FileProvider` with another authority, a second one needs its own class
  (an empty subclass), or the manifest merger fails.
- If the manifest lists `android.permission.CAMERA` for any reason, Android requires it to be
  **granted** before the camera opens. Request it first.
- The Android launcher keeps the first `onResult` it was given. Pass a stable callback, such as a
  ViewModel method, and not a lambda that captures changing state.

**iOS.** Add `NSCameraUsageDescription`, or the app is killed when the camera opens. The simulator has
no camera, so Calf opens the photo library there. The photo is a full-size PNG: compress it before
upload.

**Both.** Cancelling does not call `onResult`.

## Share

`rememberShareLauncher { result -> }` needs `ExperimentalCalfApi`.

```kotlin
val share = rememberShareLauncher { result ->
    if (result == ShareResult.Unavailable) onShareUnavailable()
}
share.launch(ShareContent.Url(url = noteUrl))
```

Contents are `Text(text, subject)`, `Url(url)`, `File(file, mimeType)` and `Files(files, mimeType)`.
Do not treat `Success` as proof that the user sent something: Android never reports `Dismissed`, only
`Success` or `Unavailable`.

## Permissions

Add `calf-permissions-<name>` for: `camera`, `microphone`, `gallery`, `location`,
`background-location`, `bluetooth`, `contacts`, `calendar`, `notifications`, `wifi`. Each one brings in
`calf-permissions-core`.

| Permission | Android manifest | iOS `Info.plist` |
|---|---|---|
| `Permission.Camera` | `CAMERA` | `NSCameraUsageDescription` |
| `Permission.RecordAudio` | `RECORD_AUDIO` | `NSMicrophoneUsageDescription` |
| `Permission.FineLocation`, `CoarseLocation` | `ACCESS_FINE_LOCATION`, `ACCESS_COARSE_LOCATION` | `NSLocationWhenInUseUsageDescription` |
| `Permission.Notification` | merged automatically (API 33+) | none |
| `Permission.ReadContacts` | `READ_CONTACTS` | `NSContactsUsageDescription` |
| `Permission.ReadCalendar` | `READ_CALENDAR` | `NSCalendarsUsageDescription` |

A missing iOS key kills the app at the request, and a missing Android entry denies it silently.

**`shouldShowRationale` differs by platform.** On iOS this holds for the camera, microphone, gallery,
location, contacts and notifications helpers:

| State | Android | iOS |
|---|---|---|
| Never asked | `false` | `false` |
| Denied once | `true`: you may ask again | `true`: the system will **not** ask again |
| Denied for good | `false` | `true` |

So on iOS go to Settings when it is `true`. On Android go to Settings only when a request has just come
back denied and it is `false`:

```kotlin
@OptIn(ExperimentalPermissionsApi::class)
@Composable
fun ScanButton(isIos: Boolean, onReady: () -> Unit) {
    var deniedOnce by rememberSaveable { mutableStateOf(false) }
    val camera = rememberPermissionState(Permission.Camera) { granted ->
        if (granted) onReady() else deniedOnce = true
    }
    val status = camera.status
    val mustOpenSettings = !status.isGranted &&
        if (isIos) status.shouldShowRationale else deniedOnce && !status.shouldShowRationale

    AdaptiveButton(
        onClick = {
            when {
                status.isGranted -> onReady()
                mustOpenSettings -> camera.openAppSettings()
                else -> camera.launchPermissionRequest()
            }
        },
    ) { Text(stringResource(if (mustOpenSettings) Res.string.open_settings else Res.string.scan)) }
}
```

Call `launchPermissionRequest()` and `openAppSettings()` from a click or an effect, never during
composition. In previews the state is always `Granted`.

## WebView

`WebView(state = rememberWebViewState(url), modifier)` from `com.mohamedrejeb.calf.ui.web`.
JavaScript is **off** by default: set `state.settings.javaScriptEnabled = true` only for pages you
trust, and run a `mobile-security-review` before you load remote content or pass tokens in cookies.
`state.evaluateJavaScript(code) { result -> }` needs JavaScript to be on.
