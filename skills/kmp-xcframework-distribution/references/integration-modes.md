# Integration modes, generated packages and the 2026 toolchain

Checked against the Kotlin, Swift and CocoaPods sources linked in each section on 2026-12-03.
Kotlin's Swift package tooling changes with each release; re-read the linked page when the project
is on a newer Kotlin than 2.5.0.

Contents

1. Direct integration (Xcode run script)
2. SwiftPM import and the generated `Package.swift`
3. Swift export package generation (`swiftPackageIntegration`)
4. The SwiftPM import + Swift export conflict (KT-90005)
5. CocoaPods in 2026
6. Privacy manifest inside the Kotlin framework
7. `.kar` publication format (library authors)
8. Toolchain pairing and Swift Build

## 1. Direct integration (Xcode run script)

From the [direct integration docs](https://kotlinlang.org/docs/multiplatform/multiplatform-direct-integration.html).
Put a Run Script phase **before** Compile Sources, with "Based on dependency analysis" unchecked:

```bash
if [ "YES" = "$OVERRIDE_KOTLIN_BUILD_IDE_SUPPORTED" ]; then
  echo "Skipping Gradle build task invocation due to OVERRIDE_KOTLIN_BUILD_IDE_SUPPORTED environment variable set to \"YES\""
  exit 0
fi
cd "$SRCROOT/.."
./gradlew :shared:embedAndSignAppleFrameworkForXcode
```

Set **User Script Sandboxing** (`ENABLE_USER_SCRIPT_SANDBOXING`) to `No`, then run `./gradlew --stop`
once so a sandboxed daemon is not reused. Swift export replaces the task with
`embedSwiftExportForXcode` (see `kmp-swiftui-interop`).

## 2. SwiftPM import and the generated `Package.swift`

SwiftPM import (`swiftPMDependencies { swiftPackage(...) }`) lets Kotlin code in `iosMain` call
Objective-C APIs of Swift packages such as Firebase or Google Maps. It is **Beta in Kotlin 2.5.0**
([What's new in 2.5.0](https://kotlinlang.org/docs/whatsnew25.html)). The
[SwiftPM import page](https://kotlinlang.org/docs/multiplatform/multiplatform-spm-import.html) still
labels it Alpha; the release notes are newer.

What it changes for distribution:

- An XCFramework built from such a module needs those Swift packages at the consumer's link. You
  must ship a Swift package that declares them, not a bare `binaryTarget`.
- `assemble<Name>XCFramework` writes a `Package.swift` (and other SwiftPM files) next to the
  XCFramework when the module uses SwiftPM dependencies. The
  [2.4.20 release notes](https://kotlinlang.org/docs/whatsnew2420.html) introduce this; the
  [SPM export page](https://kotlinlang.org/docs/multiplatform/multiplatform-spm-export.html) says
  "starting with Kotlin 2.5.0-RC2". On 2.4.20–2.4.21, look in the output folder before relying on it.
- Read the generated manifest before publishing. Make sure it names the zip you upload, the
  checksum of that exact zip, and the dependency versions you tested. Commit it at the tag, as
  for a hand-written manifest.
- Commit the lock files SwiftPM import writes (`.swiftpm-locks/`, or per-module `Package.resolved`)
  so every build resolves the same Swift package versions.
- First-time Xcode wiring for the app in the same repo uses
  `XCODEPROJ_PATH=… ./gradlew :<module>:integrateLinkagePackage`. Commit the generated package and the
  Xcode project changes.
- Dynamic Kotlin frameworks with SwiftPM import can hit `Undefined symbols`, `dyld: Symbol not found`
  or "Class … is implemented in both". The docs' general fix is `isStatic = true`.

Moving from `kotlin("native.cocoapods")` to `swiftPMDependencies` is a migration: use the JetBrains
[kotlin-tooling-cocoapods-spm-migration](https://github.com/Kotlin/kotlin-agent-skills/tree/main/skills/kotlin-tooling-cocoapods-spm-migration)
skill (requires Kotlin 2.4.0-Beta2+).

## 3. Swift export package generation (`swiftPackageIntegration`)

Kotlin 2.5.0 moves Swift export to Beta. `export { swift { swiftPackageIntegration { } } }` makes
Gradle generate a self-contained Swift package with the Swift API sources, bridge and runtime
headers, and an XCFramework of the compiled Kotlin code
([setup page](https://kotlinlang.org/docs/native-swift-export-setup.html)):

```kotlin
// shared/build.gradle.kts
import org.jetbrains.kotlin.gradle.swiftexport.ExperimentalSwiftExportDsl

kotlin {
    iosArm64()
    iosSimulatorArm64()

    export {
        @OptIn(ExperimentalSwiftExportDsl::class)
        swift {
            moduleName = "Shared"
            rootPackage = "com.example.app"
            swiftPackageIntegration {
                outputDirectory.set(layout.projectDirectory.dir("SwiftPackage"))   // optional; this is the default
            }
        }
    }
}
```

- Tasks: `./gradlew :shared:exportDebugSwiftPackage` → `shared/SwiftPackage/Debug`,
  `./gradlew :shared:exportReleaseSwiftPackage` → `shared/SwiftPackage/Release`. Generate on macOS
  with Xcode installed.
- The consumer adds the `Debug` or `Release` folder itself (not the parent) and the product
  `<moduleName>Library` (here `SharedLibrary`); Swift code writes `import Shared`. Xcode's build
  configuration does not switch folders: pick the Release package for release builds.
- App deployment target: iOS 18.0 or later. No Gradle run script in Xcode.
- `binaries.framework { }`, `XCFramework(...)`, `export(...)`, `isStatic` and `linkerOpts` do not
  apply to Swift export. Keep them only while some consumer still needs the Objective-C framework,
  and never link both into one Xcode target: that embeds two Kotlin runtimes.
- Rerun the export task after every Kotlin or configuration change.
- SwiftUI previews crash with the generated package: Editor → Canvas → Use Legacy Previews
  Execution, or make the package product dynamic (KT-91412).

Remote distribution of this generated package (zip, host, tag) has no official recipe yet. Treat the
Release folder like any other Swift package you publish, and confirm with the user before you design
a pipeline around a Beta feature.

## 4. The SwiftPM import + Swift export conflict (KT-90005)

In Kotlin 2.5.0 you cannot generate a Swift export package from a project that imports Swift
packages with `swiftPMDependencies`. The release notes plan support for 2.5.20.
[KT-90005](https://youtrack.jetbrains.com/issue/KT-90005) ("Declare the SwiftPM import packages in
the exported Swift package") lists 2.5.20-Beta1 as "Available in"; its state on 2026-12-03 is
"Verification Pending".

Until the project is on a Kotlin release that includes the fix:

- Project with `swiftPMDependencies` → Objective-C framework + XCFramework, with the generated
  `Package.swift` from section 2, or direct integration.
- Project that wants a Swift export package → no `swiftPMDependencies` in the exported graph.

## 5. CocoaPods in 2026

CocoaPods planned to stop accepting new podspecs on trunk permanently on 2 December 2026
([trunk read-only plan](https://blog.cocoapods.org/CocoaPods-Specs-Repo/)). Existing pods still
resolve, but nothing new is published there. Do not start new CocoaPods distribution. To move a KMP
project off `kotlin("native.cocoapods")`, use the JetBrains migration skill linked in section 2.
Swift export does not support CocoaPods at all.

## 6. Privacy manifest inside the Kotlin framework

App Store Connect rejects uploads whose code calls a required-reason API without a declared reason
(`ITMS-91053: Missing API declaration`). Kotlin code and its dependencies can call these APIs, for
example `stat`/`fstat` through `platform.posix`
([KMP privacy manifest](https://kotlinlang.org/docs/multiplatform/multiplatform-privacy-manifest.html)).

1. Find usages. JetBrains publishes a `required_reason_finder.py` script, linked from that page.
   Download it, read it, then run it with `python3` in the module that declares the framework. Do
   not pipe it from `curl` into Python.
2. Write `PrivacyInfo.xcprivacy` from Apple's
   [required-reason API list](https://developer.apple.com/documentation/bundleresources/describing-use-of-required-reason-api).
   Known Kotlin cases: Compose Multiplatform uses `stat`/`fstat` (reason `0A2A.1`) and
   `mach_absolute_time` (reason `35F9.1`).
3. Embed it with the `apple-privacy-manifests` Gradle plugin:

```toml
# gradle/libs.versions.toml — use the plugin version shown on the KMP privacy-manifest page
[versions]
apple-privacy-manifests = "…"

[plugins]
kotlin-apple-privacy-manifests = { id = "org.jetbrains.kotlin.apple-privacy-manifests", version.ref = "apple-privacy-manifests" }
```

```kotlin
// shared/build.gradle.kts
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.kotlin.apple.privacy.manifests)
}

kotlin {
    privacyManifest {
        embed(privacyManifest = layout.projectDirectory.file("PrivacyInfo.xcprivacy").asFile)
    }
}
```

4. Rebuild and confirm the file is in the output:
   `find shared/build/XCFrameworks/release/SharedKit.xcframework -name PrivacyInfo.xcprivacy`.

The app still needs its own manifest for its own code. A third-party SDK's manifest must come from
that SDK; the app's manifest cannot declare for it.

## 7. `.kar` publication format (library authors)

Kotlin 2.5.0 adds an **Experimental** publication format for KMP libraries published to Maven: all
platform artifacts except JVM and Android go into one `.kar` archive (ZIP plus XZ). It exists to
stay under Maven Central's publication size limits. Consuming `.kar` artifacts already works in all
projects. It does not change XCFrameworks or Swift packages. Enable per module with
`kotlin { publishing { publicationFormat.set(KotlinPublicationFormat.KOTLIN_ARCHIVE) } }` or for all
modules with `kotlin.publicationFormat=KOTLIN_ARCHIVE` in `gradle.properties`
([What's new in 2.5.0](https://kotlinlang.org/docs/whatsnew25.html)). Ask before switching a
published library: publishing in this format is still Experimental.

## 8. Toolchain pairing and Swift Build

- Kotlin 2.5.0 pairs with Xcode 27.0; Kotlin 2.4.0–2.4.21 with Xcode 26.4
  ([compatibility guide](https://kotlinlang.org/docs/multiplatform/multiplatform-compatibility-guide.html)).
  Kotlin 2.5.0 errors on `macosX64`, `tvosX64`, `watchosX64` and `watchosArm32`. `iosX64` is still a
  supported Kotlin/Native target, but Compose Multiplatform 1.11+ removed it, so a Compose
  Multiplatform framework has no Intel simulator slice.
- Swift 6.4 (Xcode 27) makes **Swift Build** the default build system of SwiftPM
  ([Swift 6.4 release](https://www.swift.org/blog/swift-6.4-released/)). No change to
  `binaryTarget` is announced. If a wrapper package or `swift build` behaves differently after the
  toolchain bump, read the SwiftPM 6.4 release notes before you change the package.
- SwiftPM 6.4 can also generate an SBOM (SE-0509) for the package.
