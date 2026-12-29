# Ordered upgrade sequence and blockers

**Checked: 2026-12-27.** The order below follows from the constraints in
[compatibility-matrix.md](compatibility-matrix.md) (the only file this one links to). Re-check the
matrix first: one new release can reorder the steps.

## Contents

1. [Blocker graph](#1-blocker-graph)
2. [The default order](#2-the-default-order)
3. [Step details](#3-step-details)
4. [AGP 10 readiness](#4-agp-10-readiness)
5. [Swift bridging checks before a Kotlin bump](#5-swift-bridging-checks-before-a-kotlin-bump)
6. [Partial goals](#6-partial-goals)
7. [Plan template](#7-plan-template)

## 1. Blocker graph

Read each row as "the left side must be done before the right side".

| Do first | Before | Why |
|---|---|---|
| Remove `iosX64` (and `macosX64`) targets | CMP 1.11+ or Room 3 | Neither publishes x86_64 Apple artifacts; dependency resolution fails for that target |
| Remove `macosX64`, `tvosX64`, `watchosX64`, `watchosArm32` | Kotlin 2.5.0 | The compiler errors on them |
| Raise `languageVersion` / `apiVersion` above 2.1 | Kotlin 2.5.0 | 2.0 and 2.1 are unsupported |
| Delete removed Compose compiler flags (`StrongSkipping`, `IntrinsicRemember`) | Kotlin 2.5.0 | Error since 2.4.0, removed in 2.5.0 |
| JDK 17 for Gradle, the Kotlin daemon and CI | AGP 9.x, Gradle 9.x, Kotlin 2.5.0 | All three require it |
| Gradle wrapper inside the target AGP's minimum and the target Kotlin's range | AGP bump | AGP 9.4/9.5 refuse Gradle below 9.6.0; AGP 9.6 needs 9.9.3 |
| Xcode 27 on every iOS developer Mac and CI runner (Apple silicon) | Kotlin 2.5.0 | 2.5.0 is paired with Xcode 27.0; Xcode 27 is Apple silicon only |
| Confirm SKIE / KMP-NativeCoroutines / Koin Compiler Plugin support the target Kotlin | Kotlin bump | Compiler plugins are pinned to Kotlin versions; an unsupported one breaks the build |
| Kotlin 2.4.0+ (2.4.20 for JS/Wasm) | CMP 1.13 | CMP 1.13 floor |
| `compileSdk` 37.1 (and AGP that supports API 37) | CMP 1.13 | CMP 1.13 requires it |
| `minSdk` 24 | CMP 1.13 | CMP 1.13 floor |
| Split a combined `:composeApp` (application plugin + KMP) into `androidApp` + `shared` | AGP 9 | KMP plugin is incompatible with `com.android.application`/`library` in one module under AGP 9 |
| Move library modules from `androidTarget` + `com.android.library` to `com.android.kotlin.multiplatform.library` + `android {}` | Kotlin 2.5.0 warnings turning into errors in a later Kotlin release; AGP 9 | Deprecated on every AGP version from 2.5.0 |
| Remove `android.newDsl=false`, `android.builtInKotlin=false`, legacy variant API use | AGP 10 | AGP 10 removes the opt-outs and the API |

## 2. The default order

For a project moving to the December 2026 set (Kotlin 2.5.0, CMP 1.13.0, AGP 9.x, Xcode 27).
Skip any step the project already satisfies. One step per commit, build check after each.

1. **Clean the target list.** Drop `iosX64`, `macosX64`, `tvosX64`, `watchosX64`, `watchosArm32`
   (after confirming with the user that no Intel-simulator or 32-bit-watch consumer remains).
2. **JDK 17 everywhere.** Gradle daemon toolchain, `kotlin { jvmToolchain(17) }` if used, CI
   `setup-java`.
3. **Gradle wrapper** to a version inside both the target AGP's minimum and the target Kotlin's
   fully supported range (for AGP 9.4/9.5 with Kotlin 2.5.0: 9.6.0–9.8.1).
4. **Module layout for AGP 9.** If an app module combines `com.android.application` with KMP, split
   it into `androidApp` + `shared`. Move library modules to the Android-KMP library plugin. This is a
   structural change: get the user's agreement and route to the JetBrains AGP 9 migration skill.
5. **AGP** to the newest 9.x inside the *current* Kotlin's range (for example 9.3.1 on Kotlin 2.4.20).
6. **`compileSdk` 37.1** (keep `targetSdk` where it is; it is a separate decision with behaviour
   changes). Raise `minSdk` to 24 if CMP 1.13 is the goal.
7. **Kotlin to the newest patch of the current line** (for example 2.4.21), with KSP, SKIE,
   KMP-NativeCoroutines and the Koin Compiler Plugin moved to versions built for it.
8. **Compose Multiplatform** to the target (1.13.0 needs Kotlin 2.4.0+, so this works before the
   Kotlin 2.5 bump), with Material3, Lifecycle and Navigation lines taken from its release notes.
9. **Xcode 27 on CI and developer Macs**, while Kotlin is still 2.4.x. Expect Kotlin 2.4.x plus
   Xcode 27 to be outside the documented pair; this step only proves the runner works. If the iOS
   build fails here, do steps 9 and 10 together in one commit.
10. **Kotlin 2.5.0**, with: the Swift export DSL rewrite (if used), SKIE / NativeCoroutines / Koin
    plugin versions that name 2.5.0, and AGP kept at or below 9.4.1 unless the user accepts running
    outside Kotlin's fully supported range.
11. **AGP 9.5.x** last, if wanted (outside Kotlin 2.5.0's fully supported range on 2026-12-27). AGP 9.6 also
    needs Gradle 9.9.3, above that range.
12. **AGP 10 readiness** (section 4) as a separate, optional task.

## 3. Step details

| Step | Files touched | Build check after it |
|---|---|---|
| Targets | module `build.gradle.kts`, KSP `add("kspIosX64", ...)` lines, CI matrix | iOS compile for the remaining targets |
| JDK | `gradle/gradle-daemon-jvm.properties` or CI, toolchain blocks | `./gradlew --version`, `./gradlew help` |
| Gradle wrapper | `./gradlew wrapper --gradle-version <v>` (updates the properties and the jar) | `./gradlew help` |
| Module split | `settings.gradle.kts`, new `androidApp/`, `shared/` build files | Android assemble, iOS framework link |
| AGP | `gradle/libs.versions.toml` (`agp`) | Android assemble and unit tests |
| `compileSdk` | catalog keys or convention plugin | Android assemble |
| Kotlin patch | catalog `kotlin`, plus compiler-plugin versions | full check, both platforms |
| CMP | catalog `compose-multiplatform` and component lines | full check, both platforms |
| Xcode | CI `runs-on` / `xcode-select`, `.xcode-version` if present | iOS framework link and Xcode project build |
| Kotlin minor | catalog `kotlin`, Swift export block, plugin versions | full check, both platforms, Xcode build |

**One library module off `androidTarget()`** (AGP 8.12+), when the JetBrains migration skill is not
installed:

1. Catalog: add the plugin id `com.android.kotlin.multiplatform.library` with the existing `agp` version
   key. Declare it with `apply false` in the root build file if the other plugins are declared there.
2. Module: replace the `com.android.library` alias with it, delete `androidTarget()` and the top-level
   `android { }` block, and move `namespace`, `compileSdk` and `minSdk` into `kotlin { android { } }`.
3. Turn on what the module uses, because all of it is off by default: `withHostTest {}`,
   `withDeviceTest {}`, `androidResources { enable = true }`, `withJava()`.
4. Rename `src/androidUnitTest` to `src/androidHostTest`. Build types, flavours and `BuildConfig` do not
   exist in this plugin; pass those values in from the app.
5. Leave the iOS targets alone, then run the Android assemble and an iOS compile.

## 4. AGP 10 readiness

AGP 10 has no release date: Google says it "is to be determined because AGP 10.0 depends on Gradle
10". Readiness means the project builds warning-free on the latest AGP 9.x with AGP 10 behaviour forced on:

```properties
# gradle.properties — test AGP 10 behaviour on AGP 9.x
android.newDsl=true
android.builtInKotlin=true
```

Then search for what AGP 10 removes:

```bash
grep -rnE 'applicationVariants|libraryVariants|testVariants|unitTestVariants|variantFilter' --include='*.gradle.kts' --include='*.kt' . | grep -v /build/
grep -rnE 'sdkDirectory|ndkDirectory|bootClasspath|adbExecutable' --include='*.gradle.kts' --include='*.kt' . | grep -v /build/
grep -nE 'android\.(newDsl|builtInKotlin|newDsl\.optOut|enableLegacyVariantApi)' gradle.properties
```

Every hit is a readiness item. Third-party Gradle plugins on legacy extension types fail with
`ClassCastException: ... cannot be cast to class BaseExtension`; list them and their AGP 10 status.
Do not upgrade to AGP 10 until it is released and the Kotlin compatibility table lists it.

## 5. Swift bridging checks before a Kotlin bump

```bash
grep -nE 'skie|nativecoroutines|kmp-nativecoroutines' gradle/libs.versions.toml
grep -rnE 'swiftExport|export \{|swift \{|cocoapods|swiftPMDependencies' --include='*.gradle.kts' . | grep -v /build/
```

| Found | Before bumping Kotlin |
|---|---|
| SKIE | Kotlin 2.5.0 needs SKIE 0.10.17 or later. For a newer Kotlin, check Maven Central and the SKIE repository. If no release names the target Kotlin, stop: stay on the current Kotlin, or plan the move to Swift export (a separate project; see `kmp-swiftui-interop`) |
| KMP-NativeCoroutines | Kotlin 2.5.0 needs 1.0.8. Otherwise pick the release (or `-kotlin-<version>` variant) built for the target Kotlin; a pre-release only is a reason to wait |
| `swiftExport {}` and Kotlin 2.5.0 target | Rewrite to `kotlin { export { swift { ... } } }`, `flattenPackage` to `rootPackage`, in the bump commit |
| CocoaPods plugin | Unchanged by the bump, but Swift export does not work with it; moving to SwiftPM is a separate task |
| Koin Compiler Plugin | Kotlin 2.5.0 needs 1.3.0-Beta1 or later: 1.2.4 and older crash the compiler on a `@Module` class. If the team does not accept a beta, stay on Kotlin 2.4.x. For other versions, check the verified list in its release notes |

## 6. Partial goals

The user rarely wants everything. Map the request to the smallest prefix of section 2.

| Goal | Minimum steps |
|---|---|
| "Get on CMP 1.13" | 1 (iosX64), 6 (`compileSdk` 37.1, minSdk 24), Kotlin 2.4.0+ (2.4.20 with web), 8 |
| "Get on Kotlin 2.5" | 1, 2, 3, bridging checks, 9, 10; module-layout migration recommended, not forced (2.5.0 only warns) |
| "Get on AGP 9" | 2, 3, 4, 5 |
| "Prepare for AGP 10" | Section 4 only |
| "Move CI to Xcode 27" | Only together with Kotlin 2.5.0 (or prove Kotlin 2.4.x builds with it first) |
| "Just tell me where we are" | Step 0 and the report; no edits |

## 7. Plan template

```markdown
## Toolchain upgrade plan (matrix checked <date>)

Current: Kotlin <x>, CMP <x>, AGP <x>, Gradle <x>, JDK <x>, Xcode <x> (local) / <x> (CI),
compileSdk <x>, targets <list>, bridging <SKIE x | NativeCoroutines x | Swift export | none>

Goal (as the user stated it): <...>

| # | Bump | From → to | Blocked by | Build check | Status |
|---|---|---|---|---|---|
| 1 | Remove iosX64 | present → removed | user OK | iOS compile | NOT RUN |

Not recommended now: <bump> — <reason, cell in the matrix>
Unverified cells this plan depends on: <list>
```
