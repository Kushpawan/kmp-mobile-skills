# iOS SDKs and screens: SwiftPM import and iOS 27 resizing

Two `iosMain` topics that changed in late 2026: reaching a Swift package's Objective-C API from
Kotlin, and replacing screen, scale and idiom reads that iOS 27's resizable iPhone windows break.

## Contents

1. [Swift packages from `iosMain`: SwiftPM import](#1-swift-packages-from-iosmain-swiftpm-import)
2. [Screen, scale and idiom: iOS 27 resizable windows](#2-screen-scale-and-idiom-ios-27-resizable-windows)

## 1. Swift packages from `iosMain`: SwiftPM import

Checked 2026-12-03. Kotlin 2.5.0's release notes call SwiftPM import **Beta**; the setup page still
labels it Alpha. It lets a KMP module depend on a Swift package (for example a vendor SDK) and call
its Objective-C API from `iosMain`, replacing the CocoaPods plugin for that job. Use it only when the
project already does, or has no iOS dependency manager in Gradle yet; moving existing pods is a
separate task (JetBrains publishes a CocoaPods-to-SwiftPM migration skill).

```toml
# gradle/libs.versions.toml
[versions]
firebase-ios = "12.5.0"
```

```kotlin
// shared/build.gradle.kts
kotlin {
    iosArm64()
    iosSimulatorArm64()

    swiftPMDependencies {
        swiftPackage(
            url = url("https://github.com/firebase/firebase-ios-sdk.git"),
            version = from(libs.versions.firebase.ios.get()),   // also exact(), branch(), revision()
            products = listOf(product("FirebaseAnalytics")),
        )
        // iosMinimumDeploymentTarget.set("16.0")   // only if a package needs a higher target
    }
}
```

First time only, link the Xcode project to the generated package and commit both:

```bash
XCODEPROJ_PATH="$PWD/iosApp/iosApp.xcodeproj" ./gradlew :shared:integrateLinkagePackage
```

Imported symbols live under `swiftPMImport.<Gradle group>.<project name>`, for example
`swiftPMImport.<group>.shared.FIRAnalytics`; let the IDE complete the import after a Gradle sync.
Wrap the SDK behind a `commonMain` interface exactly as in the main workflow, so Android and tests
never see it.

| Limit (Kotlin 2.5.0) | Consequence |
|---|---|
| Objective-C APIs only | Pure Swift APIs need an `@objc` wrapper target in a local package (`localSwiftPackage(directory = ..., products = listOf(...))`) or a Swift-implemented interface (see the Swift-only APIs recipe in the skill) |
| A module that uses SwiftPM import cannot yet be exported as a Swift package | Swift export's package generation and SwiftPM import do not combine until Kotlin 2.5.20 (KT-90005) |
| Dynamic frameworks can report duplicate Objective-C classes | The docs' fix is `isStatic = true` on the framework binary |
| `Package.resolved` is generated and locks versions | Commit it with the generated package |

## 2. Screen, scale and idiom: iOS 27 resizable windows

With the iOS 27 SDK, iPhone apps are fully resizable on iPad and in iPhone Mirroring while still
running under the phone idiom, and apps without the UIScene lifecycle no longer launch (WWDC26
session 278, "Modernize your UIKit app"). `UIScreen.main` has been deprecated since iOS 26. An
`actual` that reads the screen or the idiom to make layout decisions is wrong in those windows.

| Found in `iosMain` | Why it is wrong now | Replace with |
|---|---|---|
| `UIScreen.mainScreen.bounds` for a width or height | The window is not the screen, and it changes size at runtime | The size Compose gives the composable (`BoxWithConstraints`, the project's window size class), or the hosting view's bounds passed in by the caller |
| `UIScreen.mainScreen.scale` | Tied to the main screen, not the window's display | `traitCollection.displayScale` of a view or view controller the caller passes in |
| `UIScreen.mainScreen` for anything else | Deprecated since iOS 26 | `view.window?.windowScene?.screen` from the caller's view |
| `UIDevice.currentDevice.userInterfaceIdiom` deciding layout | Apple: stop checking the idiom for layout; an iPhone app on iPad still reports the phone idiom | Size classes or the available size |
| Interface orientation deciding layout | Apple: orientation should not drive layout; iPhone Mirroring always reports portrait | The available size |

Reading the idiom for non-layout reasons (analytics, a device label) is fine. Keep a `UIViewController`
or `UIView` only for the duration of the call; never store one in a singleton `actual`.
