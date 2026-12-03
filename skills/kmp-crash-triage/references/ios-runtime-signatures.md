# iOS runtime crash signatures in KMP apps — depth

Contents

1. Threading crashes
2. Swift ↔ Kotlin casting crashes
3. `SQLITE_MISUSE`: two SQLite copies in one app
4. Watchdog kills and jetsam
5. Legacy memory-model exceptions
6. Compose Multiplatform `PlistSanityCheck` abort
7. iOS 27 SDK: the app does not launch without UIScene

## 1. Threading crashes

- **UIKit off the main thread.** A Kotlin callback, completion handler or flow emission delivered
  on a background thread into Swift code that touches UI. In debug, Xcode's Main Thread Checker
  (scheme → Run → Diagnostics) reports it (*typical*: "Main Thread Checker: UI API called on a
  background thread"); in release it shows up as random UI corruption or `EXC_BAD_ACCESS`. Do not
  assume which thread a Kotlin callback arrives on — hop to the main actor in Swift, or emit UI
  state on `Dispatchers.Main` in Kotlin.
- **Swift runtime isolation checks.** In the Swift 6 language mode, a closure isolated to
  `@MainActor` that is invoked from another thread can trap at runtime (top frame *typically*
  `_dispatch_assert_queue_fail`). Kotlin calling a Swift closure from `Dispatchers.Default` is a
  common way to get there.
- **Deinit on the GC thread.** Swift/ObjC objects referenced from Kotlin are released only after a
  Kotlin GC. Their `deinit` runs on the main thread if they were passed to Kotlin on the main
  thread; it runs on a GC thread if they were passed on another thread or if the main queue is not
  being processed. A view or view controller released there can crash in UIKit. Pass UI objects to
  Kotlin on the main thread only — better, do not let Kotlin hold UI objects. The
  `kotlin.native.binary.objcDisposeOnMain` Gradle property controls this behaviour.

## 2. Swift ↔ Kotlin casting crashes

A failed `as!` or a force-unwrapped `nil` traps: `EXC_BREAKPOINT (SIGTRAP)` on arm64, with the
Swift line in frame 0, and the console *typically* says `Could not cast value of type '…' to '…'`.
Kotlin-specific ways to get there:

- Generic types lose their type arguments in the Objective-C header (variance in particular), so
  Swift sees `Any` or a base type and force-casts.
- Kotlin numbers inside generics and lambdas arrive as boxed `KotlinInt`, `KotlinLong`, … (subclasses
  of `NSNumber`), not Swift `Int32` / `Int64`.
- Sealed classes are a class hierarchy in Swift; a `switch` that force-casts to the expected
  subclass breaks when a new subclass is added. SKIE can expose sealed hierarchies as exhaustive
  Swift enums.

Fix with `as?` and an explicit fallback, or expose a concrete, non-generic type from Kotlin for the
Swift caller.

## 3. `SQLITE_MISUSE`: two SQLite copies in one app

Room KMP's `BundledSQLiteDriver` compiles SQLite into your binary. `NativeSQLiteDriver` (and
SQLDelight's native driver) use the system library, which is why their setup adds the `-lsqlite3`
linker option. An app should link **one** SQLite.

Observed failure (one production app, release builds on iOS 26): a framework using
`BundledSQLiteDriver` shipped in an app that also linked system SQLite — `-lsqlite3` had been added
for a *different* framework that used the native driver. Room calls failed with `SQLITE_MISUSE`
(error code 21; *typical* message "bad parameter or other API misuse") and crashed. The team's
analysis was that the linker bound `sqlite3_*` calls to the system library instead of the bundled
copy; removing `-lsqlite3` from the binary that used the bundled driver fixed it. Treat the
mechanism as a strong hypothesis, not documented behaviour; the checks below tell you whether you
are exposed.

```bash
# Is system SQLite linked into the app?
otool -L MyApp.app/MyApp | grep -i sqlite
# Does the Kotlin framework define its own sqlite3 symbols (bundled), or import them?
nm -gU Shared.framework/Shared | grep -c ' _sqlite3_'     # defined here
nm -u  Shared.framework/Shared | grep ' _sqlite3_'        # expected from another image
# Who adds -lsqlite3?
grep -rn "lsqlite3" --include='*.kts' --include='*.pbxproj' --include='*.xcconfig' --include='Package.swift' .
```

For a static framework, run the `nm` checks on the final app executable. If two parts of the app
genuinely need different drivers, move them to the same driver; verify any linker workaround on a
release build on a real device, because debug builds and simulators may not show the failure.

Other `SQLITE_MISUSE` causes are ordinary bugs: using a connection or statement after closing it,
or using one connection from several threads in a way the driver does not allow.

## 4. Watchdog kills and jetsam

- **Watchdog:** `EXC_CRASH (SIGKILL)`, `Termination Reason: Namespace SPRINGBOARD, Code 0x8badf00d`.
  The main thread was blocked too long at launch, resume or during a scene transition. Look at the
  main thread's backtrace for synchronous I/O, a `runBlocking`-style bridge, a lock, or Kotlin
  initialisation done eagerly at startup (DI graph, database open). Fix with
  `mobile-performance-fix`.
- **Jetsam:** the OS killed the app for memory. There is no crash report — look for
  `JetsamEvent_<DateTime>` logs and Organizer's memory metrics. Investigate growth with
  `mobile-performance-fix` (memory section).

Neither appears in Organizer's Crashes list; check the device's Analytics Data, MetricKit, or
Organizer's other metrics.

## 5. Legacy memory-model exceptions

`InvalidMutabilityException`, `IncorrectDereferenceException`, `FreezingException` and
`freeze()` belong to the old Kotlin/Native memory model, which was removed from the compiler in
Kotlin 1.9.20. Seeing them means the app (or a library in it) is built with a very old Kotlin
version: upgrade before investigating further.

## 6. Compose Multiplatform `PlistSanityCheck` abort

Signature: `EXC_CRASH (SIGABRT)` on a background `libdispatch` thread, with
`kfun:androidx.compose.ui.uikit.PlistSanityCheck` under `terminateWithUnhandledException`. It fires
once, shortly after the first `ComposeUIViewController` appears, so it can look like a crash in
whatever the user was doing (typing, tapping). The Kotlin message says `Info.plist` lacks
`CADisableMinimumFrameDurationOnPhone = true`.

Check the built app, not the project settings — a build setting
`INFOPLIST_KEY_CADisableMinimumFrameDurationOnPhone` is ignored by Xcode's generated Info.plist:

```bash
/usr/libexec/PlistBuddy -c 'Print CADisableMinimumFrameDurationOnPhone' path/to/App.app/Info.plist
```

Fix: add `<key>CADisableMinimumFrameDurationOnPhone</key><true/>` to an `Info.plist` file and set
`INFOPLIST_FILE` to it. Source: the check in Compose Multiplatform's `PlistSanityCheck.ios.kt`
([compose-multiplatform-core](https://github.com/JetBrains/compose-multiplatform-core/blob/jb-main/compose/ui/ui/src/iosMain/kotlin/androidx/compose/ui/uikit/PlistSanityCheck.ios.kt)).

## 7. iOS 27 SDK: the app does not launch without UIScene

Apple, WWDC26 session 278: "UIScene lifecycle is now required when building with the latest SDKs.
Without it, your application will no longer launch." The trigger is the **SDK** the app is built
with (Xcode 27, iOS 27 SDK), not the device's iOS version — so the failure appears right after a
toolchain upgrade, with no code change. Apple did not publish a crash signature for it; treat
"launches with Xcode 26, does not launch with Xcode 27" as this cause until ruled out.

KMP hosts most at risk: a UIKit `AppDelegate` that creates the `UIWindow` itself in
`application(_:didFinishLaunchingWithOptions:)` and sets a `ComposeUIViewController` (or a Kotlin
view controller) as root. A SwiftUI `@main App` already uses scenes.

```bash
# Does the app declare a scene manifest and a scene delegate?
plutil -p iosApp/iosApp/Info.plist | grep -A8 UIApplicationSceneManifest
grep -rn "UIApplicationSceneManifest_Generation" iosApp/iosApp.xcodeproj/project.pbxproj
grep -rln "UIWindowSceneDelegate\|@main" --include='*.swift' iosApp/
```

Fix: add a `UIWindowSceneDelegate` that creates the window in `scene(_:willConnectTo:options:)`,
declare it in the scene manifest, and move window setup out of the app delegate (Apple's
"Transitioning to the UIKit scene-based life cycle" article). Xcode 27 also ships an app
modernization agent skill that can do this conversion; `xcrun agent skills export` exports Xcode's
skills for other agents. Verify by building with the iOS 27 SDK and launching on a device and a
simulator. Source: [WWDC26 session 278](https://developer.apple.com/videos/play/wwdc2026/278/).
