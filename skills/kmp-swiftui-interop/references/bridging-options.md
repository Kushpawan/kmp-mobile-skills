# Bridging options — Objective-C export, SKIE, KMP-NativeCoroutines, Swift export

Contents

1. Status snapshot (checked 3 Dec 2026)
2. Comparison table
3. Decision rules
4. Swift export — requirements
5. Swift export — Gradle setup
6. Swift export — Xcode setup
7. Migrating an existing Objective-C/SKIE project
8. Swift export troubleshooting

Versions move fast here. Re-check every row of section 1 before you recommend a library or a Kotlin
upgrade; the dates say when this file was last checked.

## 1. Status snapshot (checked 27 Dec 2026)

| Item | State | Source |
|---|---|---|
| Kotlin | 2.5.0 stable (2 Dec 2026); pairs with **Xcode 27.0**. 2.4.x pairs with Xcode 26.4 | [Compatibility guide](https://kotlinlang.org/docs/multiplatform/multiplatform-compatibility-guide.html) |
| Swift export | **Beta** in 2.5.0, new `export { swift { } }` DSL; old `swiftExport { }` is deprecated | [What's new in 2.5.0](https://kotlinlang.org/docs/whatsnew25.html) |
| SKIE | 0.10.17 (15 Dec 2026) adds Kotlin **2.5.0** support; 0.10.16 stops at 2.4.21. It is on Maven Central without a GitHub release or changelog page | [Maven Central](https://repo1.maven.org/maven2/co/touchlab/skie/gradle-plugin/maven-metadata.xml), [pull request 215](https://github.com/touchlab/SKIE/pull/215) |
| KMP-NativeCoroutines | 1.0.8 is built for Kotlin 2.5.0; 1.0.7 for 2.4.21. Has a Swift export compatibility mode | [Releases](https://github.com/rickclephas/KMP-NativeCoroutines/releases), [SWIFT_EXPORT.md](https://github.com/rickclephas/KMP-NativeCoroutines/blob/master/SWIFT_EXPORT.md) |
| KMP-ObservableViewModel | README lists Kotlin 2.4.20 for the latest version | [README](https://github.com/rickclephas/KMP-ObservableViewModel) |
| Kotlin default minimum iOS (Objective-C framework) | Raised from 14.0 to 15.0 in Kotlin 2.4.0 | [What's new in 2.4.0](https://kotlinlang.org/docs/whatsnew24.html) |

Consequence: a project on SKIE can move to Kotlin 2.5.0 if SKIE moves to 0.10.17 in the same commit.
The pull request lists test suites its author did not run, so build and test the iOS app after the
bump. For any later Kotlin version, look for a matching SKIE release on Maven Central first; if there is
none, stay on the current Kotlin.

## 2. Comparison table

| Option | What Swift gets | Costs and limits | Choose when |
|---|---|---|---|
| Plain Objective-C export | `suspend` → completion handler (+ experimental `async`); `Flow` untyped; sealed → class hierarchy; enums need `default:`; `KotlinInt` boxing; `FileKt` facades | Every Kotlin type is reshaped through Objective-C; generics only on classes | Tiny surface with hand-written `iosMain` wrappers, or no plugins allowed |
| [SKIE](https://skie.touchlab.co) (on Objective-C export) | `Flow`/`StateFlow` → typed `AsyncSequence`; `suspend` → `async` callable from any thread, cancellation both ways; sealed → `onEnum(of:)`; Kotlin enums → Swift enums | Compiler plugin tied to exact Kotlin versions — lags new Kotlin releases; source-breaking when added to existing Swift; default-argument overloads off by default and deprecated | Existing SKIE projects; new projects that must support iOS below 18 or keep CocoaPods |
| [KMP-NativeCoroutines](https://github.com/rickclephas/KMP-NativeCoroutines) | `@NativeCoroutines` / `@NativeCoroutinesState` per declaration; Swift `asyncSequence(for:)`, `asyncFunction(for:)`, Combine and RxSwift adapters | Annotate each declaration; Swift package must match the Kotlin library version; Kotlin version-specific builds | You need Combine/RxSwift, or explicit per-declaration opt-in |
| [KMP-ObservableViewModel](https://github.com/rickclephas/KMP-ObservableViewModel) | Kotlin ViewModel observable from SwiftUI via `@StateViewModel` / `@ObservedViewModel` | ViewModels extend its base class; pairs with `@NativeCoroutinesState` | You want Kotlin ViewModels to drive SwiftUI directly |
| [Swift export](https://kotlinlang.org/docs/native-swift-export.html) | Native Swift module per Gradle module; `suspend` → `async throws`; `Flow` → `AsyncSequence` via `asAsyncSequence()`; `StateFlow` typed `.value`; sealed → `sealedType()` enum; Kotlin enums → Swift enums; `Int?` → `Int32?`; Swift can subclass open Kotlin classes and implement Kotlin interfaces | Beta; Kotlin 2.5.0+, iOS 18.0+ deployment target, Xcode 16+ with `ENABLE_USER_SCRIPT_SANDBOXING = NO`; no CocoaPods; Swift-only (Objective-C cannot call it); generics erased; default arguments not exported; mutable collections unsupported | New iOS-18+ apps on Kotlin 2.5, or a planned migration off SKIE |
| Hand-written wrappers | Callbacks + an `AutoCloseable` from `iosMain` | Boilerplate; easy to leak or call back off-main | Tiny surface, or plugins are not allowed |

**One bridge per Xcode target.** Swift export and the Objective-C framework may coexist in one
Gradle module, but never link both into the same Xcode target: that embeds two Kotlin runtimes.
Migrate several Apple targets one at a time.

## 3. Decision rules

1. Follow what the project already uses (Step 0). Changing bridges is a migration, not a detail.
2. Deployment target below iOS 18, CocoaPods integration, or Objective-C callers of Kotlin →
   Objective-C export (with SKIE or KMP-NativeCoroutines). Swift export is not an option yet.
3. Already on SKIE and moving to Kotlin 2.5.0 → SKIE 0.10.17 or later, in the same commit (section 1).
4. Greenfield, iOS 18+, Swift package or direct integration, team accepts a Beta → Swift export.
5. Greenfield that cannot accept a Beta → Objective-C export + SKIE on a Kotlin version SKIE
   supports.
6. Never add a second coroutine bridge to a project that already has one.

## 4. Swift export — requirements

From the [migration guide](https://kotlinlang.org/docs/native-swift-export-migration-guide.html):

| Requirement | Value |
|---|---|
| Kotlin | 2.5.0 or later; compiler plugins and KSP processors must support that version |
| Build tools | Gradle 8.14+; AGP 8.8.2+ if the project has an Android target |
| Deployment target | iOS 18.0, macOS 15.0, tvOS 18.0, watchOS 11.0 or later — the build fails below that |
| Xcode | 16 or later (Kotlin 2.5.0 itself pairs with Xcode 27.0), `ENABLE_USER_SCRIPT_SANDBOXING = NO` |
| Integration | Direct integration or Swift package generation. CocoaPods is not supported |

If one requirement cannot be met, postpone the migration rather than applying it partially.

## 5. Swift export — Gradle setup

The shape below is taken from the [setup page](https://kotlinlang.org/docs/native-swift-export-setup.html).
The DSL needs `@OptIn(ExperimentalSwiftExportDsl::class)`.

```kotlin
// shared/build.gradle.kts
import org.jetbrains.kotlin.gradle.swiftexport.ExperimentalSwiftExportDsl

kotlin {
    iosArm64()
    iosSimulatorArm64()

    export {
        @OptIn(ExperimentalSwiftExportDsl::class)
        swift {
            moduleName = "Shared"                 // Swift `import Shared`
            rootPackage = "com.example.app"       // was flattenPackage; strips the package prefix
            xcodeIntegration {                    // registers embedSwiftExportForXcode
                // Optional per-dependency overrides
                configure(project(":feature:notes")) {
                    moduleName = "NotesFeature"
                    rootPackage = "com.example.app.notes"
                }
            }
            // Alternative: swiftPackageIntegration { } registers export<BuildType>SwiftPackage tasks
        }
    }

    sourceSets {
        commonMain.dependencies {
            api(project(":feature:notes"))        // direct api dependencies are exported in full
        }
    }
}
```

Rules from the docs:

- There is no `export(...)` list. Direct `api` dependencies are exported fully; `implementation` and
  transitive dependencies only as far as they leak into the public API.
- Do not make kotlinx.coroutines, Koin, SQLDelight or kotlinx.serialization direct `api`
  dependencies of the Swift-facing module — a full export of those often fails or is very slow.
  Keep a thin umbrella module that exposes only app-facing types.
- Hide a dependency whose types leak but should not be exported with
  `configure(<dependency>, SwiftExportVisibility.HIDDEN)` inside `xcodeIntegration { }`.
- Compiler arguments go in the module's `compilerOptions { }`; the Swift export DSL has no
  compiler-argument API (`freeCompilerArgs` inside it was removed in 2.5.0).
- Declarations that need opt-in: add `compilerOptions { optIn.add("…") }` at module level.
- Never combine `export { swift { } }` with the old `swiftExport { }` block — that is a build error.
- `binaries.framework { }` (`baseName`, `isStatic`, `export()`, `transitiveExport`, `linkerOpts`)
  has no effect on Swift export. Remove it unless another consumer still needs the Objective-C
  framework.
- Coroutine support is enabled automatically when kotlinx.coroutines is in the dependency graph.
- Library authors can publish their `export { swift { } }` configuration; consumers apply it
  automatically.

Packaging the generated Swift package (`swiftPackageIntegration`, `exportReleaseSwiftPackage`) is
covered by `kmp-xcframework-distribution`. Kotlin 2.5.0 cannot yet generate a package from a
project that also imports Swift packages through `swiftPMDependencies`; that is planned for 2.5.20
(KT-90005).

## 6. Swift export — Xcode setup

Direct integration, for every app or extension target that linked the framework:

1. Build Phases → Run Script: replace `embedAndSignAppleFrameworkForXcode` with
   `./gradlew :shared:embedSwiftExportForXcode`. The phase must run before Compile Sources.
2. Build settings (Debug and Release): `IPHONEOS_DEPLOYMENT_TARGET` ≥ 18.0;
   `ENABLE_USER_SCRIPT_SANDBOXING = NO`; remove `-framework <baseName>` from `OTHER_LDFLAGS` (the
   library is autolinked; add system libraries such as `-lsqlite3` only if linking fails); remove
   the Kotlin `build/xcode-frameworks` entry from `FRAMEWORK_SEARCH_PATHS`.
3. Remove the SKIE Swift package once nothing uses it.
4. Build through Xcode or `xcodebuild`. With direct integration the Swift export tasks exist only
   when Xcode's environment variables are set, so `./gradlew :shared:embedSwiftExportForXcode` on
   its own does not work.

Output in `BUILT_PRODUCTS_DIR`: `lib<Module>.a`, one `.swiftmodule` per exported module, and the
`KotlinRuntime`, `KotlinRuntimeSupport` and `KotlinCoroutineSupport` modules.

## 7. Migrating an existing Objective-C/SKIE project

For a whole-project migration, use JetBrains'
[`kotlin-native-swift-export-migration`](https://github.com/Kotlin/kotlin-agent-skills/tree/main/skills/kotlin-native-swift-export-migration)
skill: it has preflight, scan and verify scripts and a known-issues list. Without it, follow this
outline. Order matters; each step changes a different part of the project.

1. Inventory: umbrella module and `baseName`, `export(...)` list, Xcode targets and their
   integration, SKIE / KMP-NativeCoroutines, `@ObjCName` / `@HiddenFromObjC` /
   `@ShouldRefineInSwift` / `@Throws`, and Swift idioms (`FooKt.`, `KotlinInt`, `.companion`,
   `doCopy()`, completion handlers, `onEnum(of:)`). Build once so later failures are attributable.
2. CocoaPods first: move to a local Swift package or direct integration as a separate step.
3. Gradle: replace `binaries.framework { }` with `export { swift { } }` (section 5).
4. Tools: remove the SKIE plugin, its `skie { }` block and SKIE Gradle properties. Keep
   KMP-NativeCoroutines in compatibility mode during the migration:

   ```kotlin
   nativeCoroutines {
       swiftExport = true
   }
   ```

   Existing `asyncFunction(for:)` / `asyncSequence(for:)` call sites keep compiling; they become
   no-ops you can remove later.
5. Kotlin API: make what Swift never calls `internal` (DI modules, HTTP clients, repository
   implementations, mappers); consider `explicitApi()`; keep library types out of public signatures;
   replace `Mutable*` collection parameters, generic-class parameters such as `Box<String>`, default
   arguments (add overloads), reified inline functions (add a `KClass` variant) and `protected`
   members Swift needs. Rename declarations named `description` / `hash` or like SwiftUI types
   (`Color`, `Shape`, `Result`).
6. Swift: fix compiler errors file by file — mechanical first (imports, facades, boxed types), then
   coroutines and sealed hierarchies. Swift files that name `KotlinBase` need `import KotlinRuntime`.
7. Verify at runtime: every screen that touches Kotlin, every Swift subclass of a Kotlin class
   (missing overrides of abstract members compile but fail at runtime), failing `as!` casts, and
   undeclared Kotlin exceptions. Rebuild Android/JVM targets too — visibility changes affect them.

Swift call-site changes:

| Objective-C export / SKIE | Swift export |
|---|---|
| `import SharedKit` | `import Shared` (the `moduleName`); each exported Gradle module has its own module |
| `UtilKt.x()` | `x()` in the root package, `pkg.x()` otherwise |
| `NotesUiStateContent` | `NotesUiState.Content` — nested types stay nested |
| `doInitKoin()`, `doCopy()` | `initKoin()`, `copy()` |
| `Foo.companion.bar` | `Foo.Companion.shared.bar` |
| `KotlinInt(value: 1)`, `[KotlinInt]` | `Int32(1)`, `[Int32]`; optionals pass as `Int32?` |
| `Priority.high`, `.ordinal`, `values()` | `Priority.HIGH` (exact Kotlin name), `.rawValue`, `allCases` |
| `for await v in vm.state` (SKIE) | `for try await v in vm.state.asAsyncSequence()` |
| `try await asyncFunction(for: repo.load())` (NativeCoroutines) | `try await repo.load()` |
| `switch onEnum(of: state)` (SKIE) | `switch state.sealedType()`; each case wraps the instance in `.value` |
| `catch let error as NSError` | `catch let error as NotesException` (Kotlin `Throwable` conforms to `Swift.Error`) |

Generic sealed interfaces have no `sealedType()`; expose a non-generic hierarchy instead.

## 8. Swift export troubleshooting

| Problem | Fix |
|---|---|
| Task `embedSwiftExportForXcode` not found | Add `xcodeIntegration { }` to `export { swift { } }`; build through Xcode |
| `swiftExport {}` and `export { swift {} }` conflict | Delete the old `swiftExport {}` block |
| Deployment target error | Raise `IPHONEOS_DEPLOYMENT_TARGET` to 18.0+ |
| Two exported modules with the same Swift name | `configure(dependency) { moduleName = "…" }` |
| Bridge compilation fails in your module | Unsupported construct — adjust the signature or hide the declaration |
| Build fails inside a dependency's generated code | `configure(dependency, SwiftExportVisibility.HIDDEN)`; expose your own wrappers |
| Runtime fatal error in one of your functions | It mentions a type from a hidden dependency — wrap it |
| Swift export worker out of memory | Shrink the exported API, or set `kotlin.native.swiftExportWorkerJvmArgs=-Xmx4g` |
| SwiftUI previews crash with the generated package | Editor → Canvas → Use Legacy Previews Execution, or make the package product dynamic (KT-91412) |
