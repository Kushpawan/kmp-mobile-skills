# Measuring performance on iOS and Kotlin/Native

Contents

1. Release-like builds
2. Instruments from Xcode and the command line
3. SwiftUI and hitches
4. Launch time and hangs
5. Power and battery
6. MetricKit and Organizer (watch item)
7. Kotlin/Native GC and binary options
8. Framework size
9. Recording results

For Swift-side analysis use the Instruments-focused skills in
[CharlesWiltgen/Axiom](https://github.com/CharlesWiltgen/Axiom) and
[Dimillian/Skills `swiftui-performance-audit`](https://github.com/Dimillian/Skills/tree/main/swiftui-performance-audit).
This page lists the capture steps and the Kotlin/Native details. Tool status is as of December 2026.

## 1. Release-like builds

Xcode's **Profile** action (Product → Profile, ⌘I) builds the scheme's Profile configuration,
Release by default. Kotlin frameworks built through the Xcode Gradle build phase follow the Xcode
configuration; check that a Release Xcode build links the **release** Kotlin framework. Profile on a
**device**; the Simulator uses the Mac's CPU and memory.

## 2. Instruments from Xcode and the command line

Useful templates: Time Profiler (CPU), SwiftUI, Animation Hitches, Hangs, App Launch,
Allocations, Leaks, Power Profiler, os_signpost. Template names differ between Xcode versions —
list them first.

```bash
xcrun xctrace list templates
xcrun xctrace list devices
# Attach to the running app on a device for 20 seconds
xcrun xctrace record --template 'Time Profiler' --device '<device name or UDID>' \
  --attach '<app process name>' --time-limit 20s --output scroll-before.trace
# Allocations while launching a process (see `xcrun xctrace help record` for launch options)
xcrun xctrace record --template 'Allocations' --launch -- <path-to-executable-or-app>
xcrun xctrace export --input scroll-before.trace --toc   # list what the trace contains
```

Kotlin frames appear with `kfun:` names. Release builds need the dSYMs available to Instruments to
show names instead of addresses. Instruments can compare two runs of the same template, which is
the simplest before/after view.

## 3. SwiftUI and hitches

- **SwiftUI instrument (Instruments 26, Xcode 26 or later).** The SwiftUI template records view body
  updates alongside Time Profiler and hang/hitch data, and shows a cause-and-effect graph of which
  state change triggered which view updates. For SwiftUI over shared Kotlin state, look for a
  Kotlin-backed observable that invalidates large view trees on every emission.
- **Compose Multiplatform on iOS:** Compose work shows in Time Profiler as `kfun:` frames on the
  main thread; there is no Compose-specific instrument. Use Animation Hitches to find the frames,
  then Time Profiler for the stack.
- To mark your own regions, use `os_signpost` from Swift, or call it from `iosMain` through
  `platform.os` interop, and view them with the os_signpost instrument.

## 4. Launch time and hangs

- **App Launch** template in Instruments for one launch in detail.
- Xcode Organizer → Launch Time and Hangs, for field data from TestFlight / App Store users. Apple
  measures launch from the tap to the first drawn frame; compare against that, not against a timer
  started in your own code.
- A UI test that measures launch repeatedly:

```swift
func testLaunchPerformance() throws {
    measure(metrics: [XCTApplicationLaunchMetric()]) {
        XCUIApplication().launch()
    }
}
```

- On the device, Settings → Developer → Hang Detection flags hangs while you use the app.

## 5. Power and battery

**Power Profiler** (Instruments 26) records system and per-app power impact. Record tethered to
Instruments, or record on the device without a cable (from Developer settings) and open the trace
on the Mac later — useful for background behaviour and real network conditions. Run it with the
SwiftUI instrument when a screen is suspected of both hitches and drain. Organizer's energy reports
give the field view.

## 6. MetricKit and Organizer (watch item)

At WWDC26 Apple said MetricKit is being rebuilt with a Swift-first API based on Swift concurrency,
and that much of the existing API is marked to be deprecated. Apple also mentioned State Reporting
(metrics sliced by app state) and Crash Report Extensions, and Organizer **metric goals** that
compare battery, launch, hitch and hang metrics with comparable apps.

- Before adding MetricKit code, read Apple's current MetricKit documentation and do not start new
  code on APIs marked deprecated. This skill does not name the new API types because they were
  not confirmed in primary documentation when it was written.
- Existing `MXHangDiagnostic` / `MXCrashDiagnostic` collection keeps working until Apple says
  otherwise; plan its migration rather than extending it.

## 7. Kotlin/Native GC and binary options

Kotlin/Native uses a tracing GC. **Concurrent mark and sweep (CMS) is the default from Kotlin
2.4.0**; it marks concurrently with application threads, so pauses are shorter than with the
previous default (parallel mark, concurrent sweep — PMCS). If an upgrade to 2.4 shows a measured
regression, compare with `kotlin.native.binary.gc=pmcs` and report it to the Kotlin issue tracker.

Set options in `gradle.properties` (all binaries) or per binary with `binaryOption(...)`:

```properties
# gradle.properties — diagnostic profiling builds
kotlin.native.binary.enableSafepointSignposts=true
```

| Option | Default | Use it for |
|---|---|---|
| `enableSafepointSignposts` | `false` | GC pauses as signposts in Instruments: os_signpost instrument, subsystem `org.kotlinlang.native.runtime`, category `safepoint` |
| `gc` | `cms` (2.4.0+) | `pmcs`, `stwms`, `noop` exist for comparison and debugging only |
| `objcDisposeOnMain` | `true` | `false` runs Swift/ObjC `deinit` for objects released by Kotlin on a GC thread instead of main. Consider only when a trace shows those deinits causing main-thread hitches **and** none of them touch UIKit |
| `appStateTracking` | `disabled` | Experimental: in the background, run the timer-based GC only when memory use is high |
| `mmapTag` | `246` | The VM Tracker region tag for the Kotlin heap |
| `smallBinary` | `false` | Experimental since 2.2.20: smaller release binaries (section 8) |
| `latin1Strings` | `false` | Experimental since 2.2.0: Latin-1 string storage to cut size and memory |

Full list and status: [Kotlin/Native binary options](https://kotlinlang.org/docs/native-binary-options.html).
Experimental options can change or disappear; record which ones a measurement used.

GC logs on stderr (visible in the Xcode console):

```kotlin
kotlin {
    targets.withType<org.jetbrains.kotlin.gradle.plugin.mpp.KotlinNativeTarget> {
        binaries.all {
            freeCompilerArgs += "-Xruntime-logs=gc=info"   // diagnostic builds only
        }
    }
}
```

A steadily growing number of stable references in the root set suggests Swift/ObjC objects held by
Kotlin are not being released — the memory reference covers what to do about it.

## 8. Framework size

- Export an archive with app thinning to get the *App Thinning Size Report*, and check the Kotlin
  framework's share of it.
- `export(...)` puts all of an exported dependency's API into the framework and disables dead-code
  elimination for it. Export only what Swift calls, and avoid `transitiveExport = true`, which the
  Kotlin docs say can increase binary size and compile time.
- Trial `kotlin.native.binary.smallBinary=true` for release binaries; it is experimental, so
  measure size and launch time before and after, and keep it only if both are acceptable.
- Slow framework **builds** are a different problem: JetBrains'
  [`kotlin-tooling-native-build-performance`](https://github.com/Kotlin/kotlin-agent-skills/tree/main/skills/kotlin-tooling-native-build-performance).

## 9. Recording results

Record each measurement with: device model and iOS version, build configuration, Kotlin version
and any `kotlin.native.binary.*` options, number of runs, median and range, and the Instruments
template. Numbers from the Simulator or a Debug build are labelled "directional".
