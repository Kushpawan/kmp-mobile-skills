# Measuring performance on Android

Contents

1. Release-like builds
2. Startup
3. Baseline Profiles in KMP modules (Benchmark 1.5)
4. Frames and system traces
5. Trace sections from your code
6. Memory, leaks and memory kills
7. Battery and wake locks
8. App size and R8
9. Recording results

Analysis belongs to Google's skills — [`profilers/android-profiler`](https://github.com/android/skills/tree/main/profilers/android-profiler)
for traces and heap dumps, [`jetpack-compose-performance`](https://github.com/android/skills/tree/main/jetpack-compose/jetpack-compose-performance)
for Compose, [`r8-analyzer`](https://github.com/android/skills/tree/main/performance/r8-analyzer) for keep
rules. This page lists the capture commands and the KMP-specific details. Tool status is as of
December 2026; check the linked release notes before relying on a beta or early-access feature.

## 1. Release-like builds

A non-debuggable variant with R8 on — `release`, or a `staging` / `benchmark` build type that
inherits from it. `./gradlew :composeApp:assembleRelease` (installing needs a signing config;
benchmark build types commonly sign with the debug key).

## 2. Startup

```bash
PKG=com.example.app
for i in $(seq 1 6); do                       # discard the first run
  adb shell am force-stop $PKG
  adb shell am start -W -n $PKG/.MainActivity | grep TotalTime
done
```

Logcat also prints `Displayed com.example.app/.MainActivity: +…ms` for each launch.

For repeatable numbers, a Macrobenchmark module (`androidx.benchmark:benchmark-macro-junit4`)
measures cold start with `StartupTimingMetric` and scrolling with `FrameTimingMetric`. `ArtMetric`
reports JIT compilation and unoptimised class loading, which shows whether a Baseline Profile is
covering the measured path. Adding a benchmark module is net-new work — propose it rather than
treating it as part of a quick fix.

```kotlin
@Test
fun coldStartup() = benchmarkRule.measureRepeated(
    packageName = "com.example.app",
    metrics = listOf(StartupTimingMetric(), ArtMetric()),
    iterations = 5,
    startupMode = StartupMode.COLD,
) {
    pressHome()
    startActivityAndWait()
}
```

## 3. Baseline Profiles in KMP modules (Benchmark 1.5)

Benchmark 1.5.0 (September 2026) has **partial** support for generating Baseline Profiles for
Kotlin Multiplatform modules that use the `com.android.kotlin.multiplatform.library` plugin. The
usual `baselineProfile(project(":baselineprofile"))` line inside `androidMain.dependencies {}` does
not work; declare the producer through the plugin's extension instead.

```toml
# gradle/libs.versions.toml
[versions]
benchmark = "x.y.z"          # 1.5.0 or later for KMP consumer support

[plugins]
androidx-baselineprofile-consumer = { id = "androidx.baselineprofile.consumer", version.ref = "benchmark" }
```

```kotlin
// shared/build.gradle.kts — the KMP library that should ship a profile
plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidKotlinMultiplatformLibrary)
    alias(libs.plugins.androidx.baselineprofile.consumer)
}

baselineProfile {
    variants {
        androidMain {
            from(project(":baselineprofile"))   // the module that runs BaselineProfileRule
        }
    }
}
```

Follow the plugin aliases the project already uses. "Partial" means some setups may not work yet —
if generation fails, generate the profile for the app module only and say so. Source:
[Benchmark release notes](https://developer.android.com/jetpack/androidx/releases/benchmark).

## 4. Frames and system traces

Quick frame statistics without a trace:

```bash
adb shell dumpsys gfxinfo com.example.app reset
# ... perform the scroll or animation ...
adb shell dumpsys gfxinfo com.example.app | grep -E "Total frames|Janky frames"
```

A system trace shows **why** frames are late (composition, layout, draw, GC, binder, lock
contention). Ways to record one:

- **Android Studio Profiler → System Trace.** The trace viewer is Android Performance Analyzer
  (APA), built on Perfetto.
- **Android CLI:** `android profiler systemtrace` (APA-powered; run `android profiler systemtrace
  --help` for options). Pair it with the `android-profiler` skill.
- **On the device:**

  ```bash
  adb shell perfetto -o /data/misc/perfetto-traces/trace.perfetto-trace -t 10s \
    sched freq idle am wm gfx view binder_driver hal dalvik input res memory
  adb pull /data/misc/perfetto-traces/trace.perfetto-trace
  ```

Open the file in Android Studio, in the APA standalone desktop app (open beta since May 2026;
Windows, macOS, Linux; no Studio project needed), or at ui.perfetto.dev. APA and Perfetto both run
**PerfettoSQL** queries over a trace, which is the fastest way to answer "how long was the main
thread blocked in this slice across all frames". Name the janky frames and the slice that dominates
them in the report.

**Compose recomposition tracing (Compose 1.13).** Builds on composition tracing and adds the state
reads and writes behind each recomposition, with stack traces, to the Perfetto trace. It adds
overhead: use it to find *why* something recomposes, then turn it off for measurements. Setup:
[Composition tracing](https://developer.android.com/develop/ui/compose/tooling/tracing).

## 5. Trace sections from your code

androidx.tracing 2.0 (stable since August 2026) adds an in-process tracing API with Perfetto flows
and annotations, category filtering, and `traceCoroutine {}`, which follows a coroutine across
thread switches. Apps add the `androidx.tracing:tracing-wire` sink.

- Google Maven publishes `androidx.tracing` for **Android and JVM (desktop) only**. Do not call it
  from a `commonMain` source set that also compiles for iOS; trace from `androidMain` or behind an
  interface with an `os_signpost` implementation on iOS.
- The 2.0.0 notes say the new API records to an in-process buffer that Studio's system-trace
  recording did not yet capture; Benchmark 1.5 merges it into its traces by default. Check the
  [Tracing release notes](https://developer.android.com/jetpack/androidx/releases/tracing) for the
  current state before relying on it in Studio.
- `android.os.Trace` / `trace {}` are not deprecated and still record into the system trace.

## 6. Memory, leaks and memory kills

```bash
adb shell dumpsys meminfo com.example.app                    # Java heap, native heap, totals
adb shell am dumpheap com.example.app /data/local/tmp/app.hprof
adb pull /data/local/tmp/app.hprof                           # open in Android Studio
```

`android profiler heapdump` captures heap dumps from the CLI (Perfetto format needs API 31+, hprof
API 29+). Take one dump after warm-up and one after repeating the suspect flow several times;
compare retained instances of your classes rather than totals.

**LeakCanary.** From Android Studio Quail 2 the Profiler has a LeakCanary task that runs the heap
analysis on the development machine. The library (`com.squareup.leakcanary:leakcanary-android`,
added as `debugImplementation(libs.leakcanary.android)` through the version catalog) still works
in debug builds.

From the terminal, `android profiler leakcanary` (Android CLI 1.1.17205650, December 2026) watches a
debuggable app and analyses heap dumps on the host. It needs API 29+ and Google's own artifact in the
app, `com.android.tools.studio.leakcanary:leakcanary` 1.1.0 or newer, not the Square library above. Use
`start` (with `--project` or `--package`), `events`, `dump` and `stop`; run
`android profiler leakcanary --help` for the options.

**Android 17 memory limiter.** Android 17 sets per-app memory limits based on the device's total
RAM. From Android 17 QPR2 (API 37.2), an affected session ends with `ApplicationExitInfo` reason
`REASON_MEMORY_LIMITER` (17). On API 37.0 and 37.1 the reason is `REASON_OTHER` and the description
contains `MemoryLimiter:AnonSwap` (reading exit reasons: `kmp-crash-triage`, Android reference).
Trigger-based profiling with `TRIGGER_TYPE_ANOMALY` collects a heap dump when the limit is hit. Test
locally on a device that imposes limits:

```bash
adb shell am memory-limiter status                      # current limits for visible / non-visible processes
adb shell am memory-limiter manual <pid> <limit-in-MB>  # impose a tighter limit on one process
adb shell am memory-limiter manual <pid> none           # restore the system default
```

**Google Play memory and bitmap limits (from 15 Feb 2027).** Play checks the 90th percentile in Android
vitals, for phones and tablets
([thresholds](https://support.google.com/googleplay/android-developer/answer/18852573)). The table for
every RAM class is in the `mobile-release` skill's store requirements.

- **Memory** is anonymous RSS plus swap. The platform limiter measures something else (resident memory
  plus file cache, no swap), so do not use one number as the target for the other.
- **Bitmaps:** 200 MB in user-perceived services and in the background, 400 MB when cached; no
  foreground limit. If the background number is high, release image caches when the UI is hidden. A
  running foreground service can hold back `TRIM_MEMORY_UI_HIDDEN`, so also release them on
  `ProcessLifecycleOwner` `ON_STOP`.
- Measure with Google's
  [`bitmap-memory-analyzer`](https://github.com/android/skills/tree/main/performance/bitmap-memory-analyzer);
  confirm the result in Android vitals after the release.

Field data: `android signals heaps` lists heap dumps that Crashlytics collected on low-memory
events (needs `android auth login` and a Crashlytics project; field heap dumps were early access in
November 2026).

## 7. Battery and wake locks

```bash
adb shell dumpsys batterystats --reset
# ... use the app or leave it in the background for the period in question ...
adb shell dumpsys batterystats com.example.app      # wakelocks, jobs, alarms, network per app
adb shell dumpsys jobscheduler | grep -A5 com.example.app
adb shell dumpsys alarm | grep -A3 com.example.app
```

**Excessive partial wake locks** is a Play core vital. A session is excessive when the app holds
more than 2 cumulative hours of non-exempt partial wake locks in 24 hours; the bad-behaviour
threshold is 5% of sessions over the last 28 days. Since 1 March 2026 Play may leave titles over
the threshold out of discovery surfaces and may show a battery warning on the listing. Android
vitals lists wake lock tags with P90/P99 durations; Google suggests investigating any tag above
60 minutes. Give wake locks you create a recognisable tag so the vitals table points at your code.
Source: [wake-lock metric out of beta](https://developer.android.com/blog/posts/raising-the-bar-on-battery-performance-excessive-partial-wake-locks-metric-is-now-out-of-beta).

## 8. App size and R8

- Build → Analyze APK in Android Studio, or `android analyze <apk-or-aab>` (`--analysis=optimization`
  for R8 results, `--format=json` for CI). Pointed at a library (AAR, JAR), it reports the library's
  size and the keep rules it ships to consumers.
- **R8 Configuration Analyzer** (AGP 9.3 or later) scores the R8 configuration and ranks keep rules
  by cost:

  ```bash
  ./gradlew :composeApp:analyzeReleaseR8Config   # pattern: :<module>:analyze<Variant>R8Config
  # report under <module>/build/reports/r8/
  ```

  Use the `r8-analyzer` skill to act on it. On older AGP, that skill describes the alternative.
- KMP libraries: a shared module's broad consumer keep rules cost every app that uses it.

## 9. Recording results

Record each measurement with: device model and OS, build variant, number of runs, median and
range, and the exact command or tool. Use the same values for the after-measurement. Numbers from
a debug build, an emulator, or a build with recomposition tracing on are labelled "directional".
