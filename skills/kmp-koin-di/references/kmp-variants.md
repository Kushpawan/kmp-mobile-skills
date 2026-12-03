# KMP wiring variants

As of Koin 4.2.2 and Koin Compiler Plugin 1.2.3 (Dec 2026). SKILL.md shows the DSL path; this file
covers the variants a project may already use. Syntax beyond these KMP points: the official `koin`
skill (<https://github.com/InsertKoinIO/koin-skills>).

## Contents

1. [Annotations style](#1-annotations-style)
2. [Starting Koin from Compose](#2-starting-koin-from-compose)
3. [Multi-module builds and the plugin](#3-multi-module-builds-and-the-plugin)
4. [Swift-implemented bindings](#4-swift-implemented-bindings)
5. [Scopes that work on every platform](#5-scopes-that-work-on-every-platform)

## 1. Annotations style

Only when the project already uses Koin Annotations with the Compiler Plugin (not KSP):

```kotlin
// commonMain — di/Koin.kt
@Module(includes = [PlatformModule::class])
@ComponentScan("com.example.app")
@Configuration
class AppModule

@KoinApplication
object KoinApp

fun initKoin(config: KoinAppDeclaration? = null) {
    startKoin<KoinApp> {                       // org.koin.plugin.module.dsl.startKoin
        includes(config)
    }
}

// commonMain — di/PlatformModule.kt
@Module
expect class PlatformModule

// androidMain and iosMain — each scans only its own source set
@Module
@ComponentScan
actual class PlatformModule
```

- A root module missing `@Module`, `@Configuration` or `@ComponentScan` fails at run time with
  `NoDefinitionFoundException`, not at compile time.
- Annotated platform classes (`@Singleton class KeychainSecureStore : SecureStore`) bind to their
  supertypes automatically.
- A project on Koin Annotations with KSP (`koin-ksp-compiler`) keeps KSP until it migrates
  (`di-migration`); do not add the Compiler Plugin beside it unasked.

## 2. Starting Koin from Compose

`KoinApplication(configuration = koinConfiguration { modules(appModule) })` in the root composable
starts Koin from Compose, and sets the Android context on Android. Use it only when nothing else
starts Koin. Keep `initKoin` when code outside Compose needs Koin first — a SwiftUI host, a
background service, a Swift helper.

Deprecated, do not emit: `KoinContext { }`, `KoinAndroidContext { }`,
`KoinApplication(application = { … })`, `KoinMultiplatformApplication(config)`.

## 3. Multi-module builds and the plugin

- Apply `alias(libs.plugins.koin.compiler)` in every Gradle module that declares definitions. A
  module compiled without it carries no metadata, so the app's check cannot see its definitions.
- The full graph is checked when the module containing `startKoin` compiles. A feature module
  without an entry point prints `compile-safety validation skipped — no Koin entry point`; that is
  expected.
- A definition reached only through an `implementation` dependency of another module can raise a
  false `[KOIN-D001]`. Expose it as `api` or add a direct dependency to the module that starts Koin.
- Below plugin 1.2.3, `@InjectedParam` across Gradle modules can raise a false `[KOIN-D001]`;
  upgrade the plugin.
- After refactors, stale incremental results are possible: `./gradlew clean` and rebuild before
  chasing a `[KOIN-…]` error that makes no sense.
- `single<T>()` in a module where the plugin is not applied compiles and throws
  `NotImplementedError` when the module loads.

## 4. Swift-implemented bindings

When a Swift class implements a Kotlin interface that shared code injects, register the instance at
run time from Swift through a small `iosMain` helper around `Koin.declare(...)`. The Koin docs show
one: [KMP Platform Integration](https://insert-koin.io/docs/reference/koin-mp/kmp). The plugin cannot
see such instances, so mark the consuming constructor parameter `@Provided`, and make sure Swift
declares the instance before anything resolves its consumer.

## 5. Scopes that work on every platform

Prefer no scope: `single`, `factory`, `viewModel`. When a scope is needed:

- **ViewModel scope** (works in KMP) — dependencies that live exactly as long as one ViewModel:

  ```kotlin
  val profileModule = module {
      viewModelScope {
          scoped<ProfileDraftCache>()
          viewModel<ProfileViewModel>()
      }
  }
  // startKoin { options(viewModelScopeFactory()) ... } — without it the ViewModel fails to resolve
  ```

- **Custom session scope** — one owner opens and closes it:

  ```kotlin
  val sessionModule = module { scope<SessionScope> { scoped<ProfileCache>() } }

  val scope = getKoin().createScope<SessionScope>("session-$userId")   // on sign-in
  scope.close()                                                         // on sign-out
  ```

  `createScope` throws if the id exists; `getOrCreateScope<T>(id)` reuses it. An unclosed scope
  leaks, and nothing that outlives it may hold a scoped instance.

`activityScope` and `fragmentScope` are Android-only and do not belong in `commonMain`.
