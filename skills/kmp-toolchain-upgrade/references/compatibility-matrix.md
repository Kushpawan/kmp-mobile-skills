# KMP toolchain compatibility matrix

**Checked: 2026-12-27** for Kotlin, Gradle, Xcode, KSP, AGP 9.5 and 9.6, SKIE, KMP-NativeCoroutines,
Koin and the `xcode-27` image; the other cells were checked on 2026-12-03. Re-check before you rely
on any cell: this changes monthly. The official
pages linked under each table are the source of truth; this file is a dated snapshot of them. A cell
that says **check** could not be confirmed from a primary source on that date.

## Contents

1. [Kotlin and Xcode](#1-kotlin-and-xcode)
2. [Kotlin, Gradle and AGP](#2-kotlin-gradle-and-agp)
3. [Kotlin 2.5.0 breaking items](#3-kotlin-250-breaking-items)
4. [AGP, Gradle, JDK and API level](#4-agp-gradle-jdk-and-api-level)
5. [Compose Multiplatform, Kotlin and Android SDK](#5-compose-multiplatform-kotlin-and-android-sdk)
6. [KSP and Kotlin](#6-ksp-and-kotlin)
7. [Swift bridging: SKIE, KMP-NativeCoroutines, Swift export](#7-swift-bridging-skie-kmp-nativecoroutines-swift-export)
8. [Library floors: Room 3 and Koin](#8-library-floors-room-3-and-koin)
9. [CI runner images](#9-ci-runner-images)
10. [Cells still to confirm](#10-cells-still-to-confirm)

## 1. Kotlin and Xcode

| Kotlin Multiplatform plugin | Xcode it is paired with |
|---|---|
| 2.5.0 | 27.0 |
| 2.4.20–2.4.21 | 26.4 |
| 2.4.0–2.4.10 | 26.4 |
| 2.3.0–2.3.21 | 26.0 |
| 2.2.21 | 26.0 |
| 2.2.20 | 16.4 |

- Source: [KMP compatibility guide, "Version compatibility"](https://kotlinlang.org/docs/multiplatform/multiplatform-compatibility-guide.html).
- Kotlin 2.5.0: "the Kotlin/Native compiler supports Xcode 27.0"
  ([What's new in Kotlin 2.5.0](https://kotlinlang.org/docs/whatsnew25.html)).
- Xcode 27 "is now Apple silicon only" ([Apple Newsroom, 8 Jun 2026](https://www.apple.com/newsroom/2026/06/apple-aids-app-development-with-new-intelligence-frameworks-and-advanced-tools/)).
  Moving to Kotlin 2.5 therefore also moves every iOS developer Mac and iOS CI runner to Apple silicon.
- **Deadline:** from April 2027, App Store uploads must be built with the iOS 27 SDK
  ([Apple](https://developer.apple.com/app-store/submitting/)), which means Xcode 27. Kotlin 2.5.0 is
  the first version paired with it, so plan the Kotlin 2.5 move before then. The guide names Xcode 27.0
  only; later 27.x versions are not listed.

## 2. Kotlin, Gradle and AGP

"Fully supported" range from the Kotlin docs. Newer Gradle or AGP versions may work but "you might
encounter deprecation warnings or some new features might not work". The minimums are hard floors.

| Kotlin Gradle plugin | Gradle | AGP |
|---|---|---|
| 2.5.0 | 8.14–9.8.1 | 8.8.2–9.4.1 |
| 2.4.20–2.4.21 | 7.6.3–9.7.0 | 8.5.2–9.3.1 |
| 2.4.0–2.4.10 | 7.6.3–9.5.0 | 8.5.2–9.1.0 |
| 2.3.20–2.3.21 | 7.6.3–9.3.0 | 8.2.2–9.0.0 |
| 2.3.10 | 7.6.3–9.0.0 | 8.2.2–9.0.0 |
| 2.3.0 | 7.6.3–9.0.0 | 8.2.2–8.13.0 |

- Source: [Configure a Gradle project, KGP compatibility table](https://kotlinlang.org/docs/gradle-configure-project.html)
  and the same columns in the [KMP compatibility guide](https://kotlinlang.org/docs/multiplatform/multiplatform-compatibility-guide.html).
- Kotlin 2.5.0 raised the minimum AGP to 8.8.2 ([whatsnew25](https://kotlinlang.org/docs/whatsnew25.html)).
- **Gap on 2026-12-27:** AGP 9.5.x (latest stable) is above Kotlin 2.5.0's fully supported AGP 9.4.1.
  AGP 9.4.1 + Kotlin 2.5.0 is the newest pair that is inside both ranges.
- The current Gradle release is 9.9.4 ([services.gradle.org/versions/current](https://services.gradle.org/versions/current)),
  above Kotlin 2.5.0's fully supported 9.8.1.

## 3. Kotlin 2.5.0 breaking items

Released 2 Dec 2026. Source: [What's new in Kotlin 2.5.0](https://kotlinlang.org/docs/whatsnew25.html).

| Change | Effect on an upgrade |
|---|---|
| AGP "direct integration" deprecated unconditionally, on every AGP version including 8.x | `androidTarget {}` with `com.android.application` or `com.android.library` warns. Library modules move to `com.android.kotlin.multiplatform.library` and rename `androidTarget` to `android`. Under AGP 9 the KMP plugin is incompatible with those two plugins in the same module ([AGP 9 migration](https://kotlinlang.org/docs/multiplatform/multiplatform-project-agp-9-migration.html)) |
| Compiler on a JDK below 17 is a compilation error | Bypass with `-Xallow-pre-17-runtime-jdk`; the option is removed in 2.5.20, when JDK 17 becomes mandatory |
| `watchosArm32` deprecation raised to error; `macosX64`, `tvosX64`, `watchosX64` now error | Remove those targets before the bump |
| Android NDK targets (`androidNative*`) deprecated | Plan removal |
| `-language-version` 2.0 and 2.1 unsupported | Raise `languageVersion` / `apiVersion` first |
| Swift export is Beta; `swiftExport {}` becomes `kotlin { export { swift {} } }`; `flattenPackage` becomes `rootPackage` | Rewrite the Swift export block in the same commit as the bump |

`iosX64` is **not** in Kotlin 2.5.0's error list. Compose Multiplatform 1.11+ and Room 3 already
dropped it (sections 5 and 8). The exact Kotlin deprecation level for `iosX64` in 2.5.0: **check**.

## 4. AGP, Gradle, JDK and API level

| AGP | Minimum Gradle | JDK | Maximum API level |
|---|---|---|---|
| 9.6 (release candidate, 9.6.0-rc01) | 9.9.3 | 17 | 37 |
| 9.5 (latest stable patch 9.5.3) | 9.6.0 | 17 | 37 |
| 9.4 | 9.6.0 | 17 | 37 |
| 9.3 | 9.5.0 | 17 | 37 |
| 9.2 | 9.4.1 | 17 | 37.0 |

- Sources: [AGP 9.6 release notes](https://developer.android.com/build/releases/agp-9-6-0-release-notes),
  [AGP 9.5](https://developer.android.com/build/releases/gradle-plugin),
  [AGP 9.4](https://developer.android.com/build/releases/agp-9-4-0-release-notes),
  [AGP 9.3](https://developer.android.com/build/releases/agp-9-3-0-release-notes),
  [AGP 9.2](https://developer.android.com/build/releases/agp-9-2-0-release-notes).
- **AGP 9.6 conflicts with Kotlin 2.5.0's range:** it needs Gradle 9.9.3, above the fully supported
  9.8.1, although AGP 9.6 itself defaults to Kotlin Gradle plugin 2.5.0 (minimum 2.2.10). Treat the pair
  as untested until the Kotlin table lists it.
- Gradle itself needs a JVM between 17 and 27 ([Gradle compatibility matrix](https://docs.gradle.org/current/userguide/compatibility.html)).
- AGP 9.2 states its maximum as "37.0" while 9.3+ state "37". Whether 9.2 accepts `compileSdk` 37.1: **check**.
  Prefer AGP 9.3+ for 37.1.
- **AGP 10.0** has no date. Google says its timeline, previews included, "is to be determined because
  AGP 10.0 depends on Gradle 10". It removes the `android.newDsl` and `android.builtInKotlin` opt-outs, the legacy
  variant API (`applicationVariants`, `libraryVariants`, `variantFilter`), eager
  `buildConfigField()`/`resValue()`, and SDK accessors such as `sdkDirectory`. Plugins on legacy
  extension types fail with `ClassCastException: ... cannot be cast to class BaseExtension`
  ([AGP roadmap](https://developer.android.com/build/releases/gradle-plugin-roadmap)).

## 5. Compose Multiplatform, Kotlin and Android SDK

| CMP | Kotlin floor | Android | iOS | Apple x86_64 targets |
|---|---|---|---|---|
| 1.13.0 (1 Dec 2026) | Built with 2.4.20; minimum 2.4.0 for Kotlin/Native, 2.4.20 for JS/Wasm | `compileSdk` 37.1 required; minSdk 24 | 14 | Removed |
| 1.12.x | **check** (not stated in the 1.12 changelog) | **check** | 14 | Removed |
| 1.11.0 (May 2026) | 2.3 for native and web; 2.3.20 for JS/Wasm; language/API version 2.2 | — | 14 (raised from 13) | `iosX64` and `macosX64` removed from all modules |

- Sources: [CMP CHANGELOG](https://github.com/JetBrains/compose-multiplatform/blob/master/CHANGELOG.md),
  [What's new in CMP 1.13](https://kotlinlang.org/docs/multiplatform/whats-new-compose-113.html),
  [What's new in CMP 1.11](https://kotlinlang.org/docs/multiplatform/whats-new-compose-111.html),
  [Compatibility and versions](https://kotlinlang.org/docs/multiplatform/compose-compatibility-and-versioning.html).
- CMP 1.13 also deletes `compose.web.targets(...)` and stops bundling Skottie.
- The `org.jetbrains.kotlin.plugin.compose` compiler plugin always uses the Kotlin version.
- CMP 1.13.0 component lines: Material3 `1.13.0`, Lifecycle `2.11.0`, Navigation `2.10.0`,
  Navigation3 `1.2.0`, Navigation Event `1.1.0`, Savedstate `1.4.0` (the "Dependencies" table on the
  CMP 1.13 page). Take these from the release notes, not from the CMP version.
- The `compileSdk` 37.1 syntax is `compileSdk { version = release(37) { minorApiLevel = 1 } }`.

## 6. KSP and Kotlin

| KSP line | Kotlin rule |
|---|---|
| KSP2, standalone `2.x.y` (2.3.0 and later) | Decoupled from the Kotlin version. Needs KGP 2.2.10+, Gradle 8.13+, AGP 8.12.0+ (9.0.0-alpha14+ with built-in Kotlin), JDK 17+ on Gradle 9 or AGP |
| KSP1, `<kotlin>-<ksp>` (for example `2.2.20-2.0.4`) | The prefix must equal the project's Kotlin version exactly |

- Source: [KSP README, "Compatibility and Minimum Requirements"](https://github.com/google/ksp/blob/main/README.md)
  and [KSP releases](https://github.com/google/ksp/releases).
- Latest: 2.3.16. 2.3.13 carries a known regression for concurrent KSP executions; skip it.
- Google's `agp-9-upgrade` skill asks for KSP 2.3.6 or newer on AGP 9.

## 7. Swift bridging: SKIE, KMP-NativeCoroutines, Swift export

| Tool | Latest | Newest Kotlin supported | Kotlin 2.5.0 |
|---|---|---|---|
| SKIE | 0.10.17 (15 Dec 2026) | 2.5.0 (0.10.16: 2.4.21; 0.10.15: 2.4.20) | Supported from 0.10.17 |
| KMP-NativeCoroutines | 1.0.8 | 2.5.0 (1.0.7: 2.4.21) | Supported from 1.0.8 |
| Swift export | ships with Kotlin | — | Beta in 2.5.0, new `export { swift {} }` DSL |

- Sources: [SKIE on Maven Central](https://repo1.maven.org/maven2/co/touchlab/skie/gradle-plugin/maven-metadata.xml),
  [SKIE pull request 215, Kotlin 2.5.0 support](https://github.com/touchlab/SKIE/pull/215),
  [KMP-NativeCoroutines releases](https://github.com/rickclephas/KMP-NativeCoroutines/releases),
  [whatsnew25](https://kotlinlang.org/docs/whatsnew25.html).
- SKIE 0.10.17 is on Maven Central, but on 2026-12-27 it had no GitHub release or changelog page. Check
  Maven Central for new versions, not only GitHub. The pull request lists test suites its author did
  not run, so build and test the iOS app after the bump.
- SKIE is a compiler plugin tied to exact Kotlin versions: an unsupported Kotlin fails the iOS build.
  KMP-NativeCoroutines publishes `-kotlin-<version>` variants for Kotlin versions other than its
  default; the variant must match the project's Kotlin.

## 8. Library floors: Room 3 and Koin

| Library | Floor or rule | Source |
|---|---|---|
| Room 3.0.x (3.0.0 on 1 Jul 2026; 3.0.3 latest stable) | New `androidx.room3` group; KSP required; a `SQLiteDriver` required. Publishes `iosarm64` and `iossimulatorarm64` but **no `iosx64`** artifact (Room 2.x does). Kotlin floor for 3.0.x: **check** | [Room3 release notes](https://developer.android.com/jetpack/androidx/releases/room3); [Google Maven room3 index](https://dl.google.com/android/maven2/androidx/room3/group-index.xml) |
| Room 3.1.0-alpha | alpha03 requires kotlinc 2.2; alpha04 removes `watchosArm32` | [Room3 release notes](https://developer.android.com/jetpack/androidx/releases/room3) |
| Koin skills baseline | Kotlin 2.3.20+, Koin 4.2.2+, Koin Compiler Plugin 1.2.3+ | [koin-skills README](https://github.com/InsertKoinIO/koin-skills/blob/main/README.md) |
| Koin Compiler Plugin 1.2.x (latest stable 1.2.4) | Verified on Kotlin 2.3.20, 2.4.0, 2.4.10, 2.4.20. **Breaks on 2.5.0**: a `@Module` class crashes the compiler with `NoSuchMethodError: IrUtilsKt.hasDefaultValue` | [Releases](https://github.com/InsertKoinIO/koin-compiler-plugin/releases) |
| Koin Compiler Plugin 1.3.0-Beta1 | Adds Kotlin 2.4.21 and 2.5.0. It is a beta; no stable release supported 2.5.0 on 2026-12-27 | [Release notes](https://github.com/InsertKoinIO/koin-compiler-plugin/releases/tag/1.3.0-Beta1) |

## 9. CI runner images

GitHub-hosted, from [actions/runner-images](https://github.com/actions/runner-images):

| Label | Arch | Xcode installed |
|---|---|---|
| `xcode-27` (or `xcode-27-xlarge`), macOS 27 | arm64 | 27.0, 27.1 (default), 27.2, 27.3 release candidate |
| `macos-26`, `macos-latest` | arm64 | 26.0.1 to 26.6 (default 26.6) |
| `macos-15` | arm64 | Up to 26.3: no 26.4, so not even Kotlin 2.4.x's pair |
| `macos-26-intel`, `macos-15-intel` | x64 | Cannot run Xcode 27 |

The `xcode-27` label became generally available on 23 Nov 2026
([runner-images issue #15397](https://github.com/actions/runner-images/issues/15397)). A Kotlin 2.5
iOS job needs `runs-on: xcode-27`; `macos-latest` does not carry Xcode 27.

Select the Xcode per job (`sudo xcode-select -s /Applications/Xcode_27.0.app`) instead of relying on
the image default. Other CI systems: read their image documentation.

## 10. Cells still to confirm

Re-check these before acting on them:

- A stable Koin Compiler Plugin for Kotlin 2.5.0 (1.3.0 was in beta).
- Room 3.0.x minimum Kotlin.
- CMP 1.12.x Kotlin and `compileSdk` floors.
- The deprecation level of `iosX64` in Kotlin 2.5.0.
- Whether AGP 9.2 accepts `compileSdk` 37.1.
- AGP 10.0 release date and its Kotlin pairing.
