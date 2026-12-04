# Setup per target, and migrating v1 to v2

- [Version catalog](#version-catalog)
- [Common, iOS, desktop and web](#common-ios-desktop-and-web)
- [Android with the Android-KMP library plugin](#android-with-the-android-kmp-library-plugin)
- [Android with the legacy androidTarget](#android-with-the-legacy-androidtarget)
- [Migrating v1 to v2](#migrating-v1-to-v2)
- [Configuring a run (CMP 1.13+)](#configuring-a-run-cmp-113)
- [Sources](#sources)

## Version catalog

Reuse the Compose Multiplatform version key the project already has. The Jetpack test artifacts for
Android use the **Jetpack Compose version that this Compose Multiplatform release is based on**
(listed in the "Dependencies" table of each "What's new in Compose Multiplatform" page; CMP 1.13.0
is based on Jetpack Compose 1.13.0).

```toml
[versions]
composeMultiplatform = "1.13.0"      # the project's existing key and value
androidx-compose = "1.13.0"          # Jetpack Compose version CMP is based on

[libraries]
compose-ui-test = { module = "org.jetbrains.compose.ui:ui-test", version.ref = "composeMultiplatform" }
androidx-compose-ui-test-junit4-android = { module = "androidx.compose.ui:ui-test-junit4-android", version.ref = "androidx-compose" }
androidx-compose-ui-test-manifest = { module = "androidx.compose.ui:ui-test-manifest", version.ref = "androidx-compose" }
```

Screen tests that replace `Dispatchers.Main` also need `kotlinx-coroutines-test` in `commonTest`;
most projects already have it for unit tests.

## Common, iOS, desktop and web

```kotlin
// shared/build.gradle.kts
kotlin {
    sourceSets {
        commonTest.dependencies {
            implementation(kotlin("test"))
            implementation(libs.compose.ui.test)
            implementation(libs.kotlinx.coroutines.test)
        }
        jvmTest.dependencies {               // only with a jvm() desktop target
            implementation(compose.desktop.currentOs)
        }
    }
}
```

- iOS: nothing extra. `iosSimulatorArm64Test` runs `commonTest` + `iosTest` on a booted or
  auto-launched simulator. Device targets (`iosArm64`) compile but cannot run tests on the Mac.
- Desktop: the JetBrains docs also describe a JUnit-rule API (`createComposeRule`) for desktop-only
  tests. Use it only if the project already does; common tests are the default.
- Web: `wasmJsTest` runs in a headless browser. Resource loading is asynchronous there, see
  `awaitPendingResourceStateLoads()` in the examples reference.

## Android with the Android-KMP library plugin

Modules on `com.android.kotlin.multiplatform.library` have no Android test source sets until you
opt in. The device-test source set must join the `test` source-set tree, or it will not compile
`commonTest`:

```kotlin
// shared/build.gradle.kts
kotlin {
    android {
        // namespace, compileSdk, minSdk: keep what the module has
        withDeviceTestBuilder {
            sourceSetTreeName = "test"           // androidDeviceTest depends on commonTest
        }.configure {
            instrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
            animationsDisabled = true            // fewer timing differences on emulators
        }
    }
    sourceSets {
        getByName("androidDeviceTest").dependencies {
            implementation(libs.androidx.compose.ui.test.junit4.android)
            implementation(libs.androidx.compose.ui.test.manifest)
        }
    }
}
```

- `withDeviceTestBuilder { }` returns a value whose `configure { }` receives the device-test options
  (`instrumentationRunner`, `animationsDisabled`, `managedDevices`, ...). Checked against the AGP 9.3
  API. The Google plugin page shows the same `sourceSetTreeName = "test"` line.
- `androidLibrary { }` is the old name of the `android { }` block (deprecated since AGP
  9.1.0-alpha09). The JetBrains test page still shows `androidLibrary { withDeviceTestBuilder { ... } }`:
  the content is the same, so use the block name the module already uses.
- The JetBrains page puts the two Jetpack test artifacts in `androidApp/build.gradle.kts`
  (`androidTestImplementation` and `debugImplementation`) and the runner in
  `androidApp`'s `defaultConfig`. When the tests live in the shared module's `androidDeviceTest`,
  as above, the dependencies belong to that source set. If the first run fails to resolve a
  `ui-test-junit4` class, check which module the project's other device tests use.
- Create `shared/src/androidDeviceTest/AndroidManifest.xml` even if every test is in `commonTest`.
  It declares the activity the tests launch:

```xml
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">
    <application>
        <activity
            android:name="androidx.activity.ComponentActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
```

- Run with `./gradlew :shared:connectedAndroidDeviceTest` under the Android-KMP plugin, or
  `:shared:connectedAndroidTest` on the legacy `androidTarget()` setup (the JetBrains page). Compile
  the test APK without a device with `:shared:assembleAndroidDeviceTest`. Confirm the names with
  `./gradlew :shared:tasks --all | grep -i -e connected -e DeviceTest`.
- If the module applies the `org.jetbrains.compose` Gradle plugin and has no Compose resources, the
  device-test variant can fail in `copyAndroidDeviceTestComposeResourcesToAndroidAssets`
  ("`outputDirectory` doesn't have a configured value"). Seen with Compose Multiplatform 1.13.0 and
  AGP 9.4.1; one fix is to drop that plugin and declare the Compose libraries by coordinate, keeping
  the Compose compiler plugin.
- Host tests (`withHostTest {}`, task `testAndroidHostTest`) are for unit tests. The JetBrains page
  says common Compose Multiplatform UI tests cannot run with Android local test configurations, so
  the IDE gutter "Android" run does not work for them either.

## Android with the legacy androidTarget

Modules still on `com.android.library` with `androidTarget()` (AGP 8.x; with AGP 9 the Kotlin Multiplatform
plugin is no longer compatible with `com.android.library`) link the instrumented variant to the `test` tree instead:

```kotlin
kotlin {
    androidTarget {
        @OptIn(ExperimentalKotlinGradlePluginApi::class)
        instrumentedTestVariant.sourceSetTree.set(KotlinSourceSetTree.test)
    }
}

android {
    defaultConfig {
        testInstrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
    }
}

dependencies {
    androidTestImplementation(libs.androidx.compose.ui.test.junit4.android)
    debugImplementation(libs.androidx.compose.ui.test.manifest)
}
```

Moving the module to the Android-KMP plugin is a build migration, not part of adding UI tests.
Mention it; do not do it unasked.

## Migrating v1 to v2

Compose Multiplatform 1.11.0 deprecated `runComposeUiTest`, `runSkikoComposeUiTest` and
`runDesktopComposeUiTest` in favour of v2 versions in the `androidx.compose.ui.test.v2` package.
v2 runs composition on a `StandardTestDispatcher` instead of an `UnconfinedTestDispatcher`, so
queued coroutines run in order, as in production, but only when the test lets them.

1. Confirm the project is on CMP 1.11+ (`gradle/libs.versions.toml`).
2. Change one test class at a time:
   `import androidx.compose.ui.test.runComposeUiTest` becomes
   `import androidx.compose.ui.test.v2.runComposeUiTest`. Finders, actions and assertions keep
   their `androidx.compose.ui.test` imports.
3. Run the class on the JVM and on iOS. Typical failures and fixes:
   - an assertion on a callback list or fake fails: add `waitForIdle()` before it;
   - a value set in `LaunchedEffect` is missing: query a node first, or call `waitForIdle()`;
   - a `delay` never finishes: `mainClock.advanceTimeBy(ms)`;
   - a test hangs until the timeout on screens with an infinite animation (an indeterminate
     progress indicator): set `mainClock.autoAdvance = false` and step frames, or render a state
     without the animation.
4. Delete the `@Suppress("DEPRECATION")` the old tests carried, if any.
5. Done when `grep -rn "import androidx.compose.ui.test.runComposeUiTest" --include=*.kt` is empty
   and the deprecation warnings are gone.

CMP 1.13.0 also fixed a v2 bug where input events needed an extra `waitForIdle` to be processed.
On 1.11 or 1.12, an extra `waitForIdle()` after `perform*` calls may be needed.

## Configuring a run (CMP 1.13+)

```kotlin
@Test
fun should_finishLongImport_when_manyNotes() = runComposeUiTest(
    ComposeUiTestConfig(testTimeout = 2.minutes),
) {
    // ...
}
```

- `ComposeUiTestConfig` (package `androidx.compose.ui.test`) bundles `effectContext`,
  `runTestContext`, `testTimeout`, `inputMode`, `failurePolicy` and `boundsAssertionTolerance`.
  In 1.13.0 the iOS, desktop and web implementation throws if `inputMode`, `failurePolicy` or
  `boundsAssertionTolerance` is set; only the first three work everywhere.
- `runComposeUiTest(effectContext, runTestContext, testTimeout) { }` is deprecated in 1.13 in favour
  of `runComposeUiTest(ComposeUiTestConfig(effectContext, runTestContext, testTimeout)) { }`. On 1.11
  and 1.12, use the parameters.
- `effectContext` with a `TestDispatcher` makes composition and `mainClock` use it. `runTestContext`
  and `effectContext` must not share a `TestCoroutineScheduler`.

## Sources

- [Testing Compose Multiplatform UI](https://kotlinlang.org/docs/multiplatform/compose-test.html)
- [What's new in Compose Multiplatform 1.11](https://kotlinlang.org/docs/multiplatform/whats-new-compose-111.html)
- [What's new in Compose Multiplatform 1.13](https://kotlinlang.org/docs/multiplatform/whats-new-compose-113.html)
- [Android-KMP library plugin](https://developer.android.com/kotlin/multiplatform/plugin)
- [Compose Multiplatform CHANGELOG](https://github.com/JetBrains/compose-multiplatform/blob/master/CHANGELOG.md)
- `org.jetbrains.compose.ui:ui-test:1.13.0` sources jar on Maven Central (v2 signatures,
  `ComposeUiTestConfig`, platform limits).
