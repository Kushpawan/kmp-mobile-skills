# Testing a Koin graph in Kotlin Multiplatform

As of Koin 4.2.2 and Koin Compiler Plugin 1.2.3 (Dec 2026). Two questions, two kinds of check:

- **Does the class behave?** Construct it with fakes. No Koin.
- **Is the graph complete?** With the Compiler Plugin, the build answers it. Without the plugin, a
  JVM `verify()` test does.

## Contents

1. [Unit tests without Koin](#1-unit-tests-without-koin)
2. [Graph check with the Compiler Plugin](#2-graph-check-with-the-compiler-plugin)
3. [Graph check without the plugin: verify()](#3-graph-check-without-the-plugin-verify)
4. [Overriding platform bindings in commonTest](#4-overriding-platform-bindings-in-commontest)
5. [Tests that need the global Koin](#5-tests-that-need-the-global-koin)

## 1. Unit tests without Koin

```kotlin
// commonTest — profile/ProfileViewModelTest.kt
class ProfileViewModelTest {
    private val dispatcher = StandardTestDispatcher()

    @BeforeTest fun setUp() = Dispatchers.setMain(dispatcher)
    @AfterTest fun tearDown() = Dispatchers.resetMain()

    @Test
    fun should_showProfile_when_repositorySucceeds() = runTest(dispatcher) {
        val viewModel = ProfileViewModel(
            profileId = "p-1",
            getProfile = GetProfileUseCase(FakeProfileRepository(profile = sampleProfile)),
        )
        advanceUntilIdle()
        assertEquals(sampleProfile, viewModel.state.value.profile)
    }
}
```

Most tests look like this. A class that is hard to build without Koin has too many dependencies or
reaches into Koin itself (`KoinComponent` in business code) — fix the class, not the test.

## 2. Graph check with the Compiler Plugin

The plugin checks the full graph at each entry point (`startKoin`, `koinApplication`,
`koinConfiguration`, `@KoinApplication`) and every call site (`get()`, `inject()`,
`koinViewModel()`) while the code compiles. Errors carry stable codes such as `[KOIN-D001]`
(missing dependency) and `[KOIN-D002]` (missing definition at a call site). The official Koin skills
no longer emit `verify()` or `checkModules()` tests, and the Koin docs say a `verify()` test adds
nothing where the plugin covers the graph.

Keep or add a `verify()` test only where the plugin cannot check:

- the module list is built at run time (`modules(*list)`, `if`/`when`) — the build warns `KOIN-W003`;
- a library module that has no `startKoin` of its own and is assembled elsewhere;
- lazy modules or modules loaded later with `loadKoinModules`.

Prove the build check is live once ("check that the check runs"): remove one definition a class
needs, build, expect `[KOIN-D001]`, restore it. Any `[KOIN-…]` code you cannot fix from the report
goes to the official `koin-diagnose` skill.

Test code is compile-checked too: a `get<T>()` in a test for a value only `declare`d at run time
can fail the build with `[KOIN-D002]`. Assert on what the value drives instead.

## 3. Graph check without the plugin: verify()

`verify()` is a `Module` extension in `koin-test`, available on the JVM only. It reads each
definition's constructor and checks every parameter type has a definition; it runs nothing. Put the
test in a JVM test source set (`androidHostTest` with the KMP Android library plugin,
`androidUnitTest`, or `jvmTest`).

```kotlin
// androidHostTest — di/AppModuleCheck.kt
class AppModuleCheck {
    @Test
    fun should_resolveAllDefinitions_when_appModuleVerified() {
        appModule.verify(                                     // org.koin.test.verify.verify
            extraTypes = listOf(Context::class),             // supplied by androidContext(...) at start
            injections = injectedParameters(
                definition<ProfileViewModel>(String::class), // profileId comes from parametersOf(...)
            ),
        )
    }
}
```

- `appModule` must `includes(...)` every feature module; unlinked modules go through
  `listOf(a, b).verifyAll()`.
- `androidVerify()` from `koin-android-test` adds `Context`, `SavedStateHandle` and other Android
  types for you.
- Because the test runs on the JVM, it sees the Android `actual` platform module. The iOS bindings
  are covered by section 4.
- `verify()` reads constructors only: a `get(named("x"))` inside a lambda passes and can still fail
  at run time. `checkModules()` is deprecated; migrate it to `verify()` or the plugin.

## 4. Overriding platform bindings in commonTest

`koinApplication { }` builds an isolated Koin that never touches the global one. It runs in
`commonTest`, so it exercises the iOS `actual` module on iOS targets. The module loaded last wins,
so put fakes after the real modules:

```kotlin
// commonTest — di/KoinGraphTest.kt
val testOverrides = module {
    single<SecureStore> { InMemorySecureStore() }          // replaces Keychain / Android keystore
    single<ProfileApi> { FakeProfileApi(profile = sampleProfile) }
}

class KoinGraphTest {
    @Test
    fun should_resolveRootDependencies_when_graphStarts() {
        val koin = koinApplication { modules(appModule, testOverrides) }.koin
        try {
            assertNotNull(koin.get<GetProfileUseCase>())   // builds the transitive graph below it
        } finally {
            koin.close()
        }
    }
}
```

- A lambda definition (`single<T> { Fake() }`) works as an override in every style, including
  Compiler Plugin DSL and Annotations projects.
- If the app starts Koin with `allowOverride(false)`, mark each test definition with `.override()`.
- Use hand-written fakes: MockK does not run on iOS, and `declareMock` needs a mock provider such
  as MockK.

## 5. Tests that need the global Koin

Code that calls `KoinComponent.get()` (an `iosMain` helper, for example) needs the global context.
Start and stop it around every test, never once per class:

```kotlin
// commonTest — di/ProfileDependenciesTest.kt
class ProfileDependenciesTest : KoinTest {
    @BeforeTest fun setUp() { startKoin { modules(appModule, testOverrides) } }
    @AfterTest fun tearDown() { stopKoin() }   // otherwise the next test throws KoinApplicationAlreadyStartedException

    @Test
    fun should_returnUseCase_when_helperAsked() {
        assertNotNull(get<GetProfileUseCase>())
    }
}
```

Tests that use the global context cannot run in parallel in one process. JVM-only projects can use
`KoinTestRule` (`koin-test-junit4`) or `KoinTestExtension` (`koin-test-junit5`), which start and stop
Koin per test; they do not exist in `commonTest`.

Official reference: <https://insert-koin.io/docs/reference/koin-test/testing/> and
<https://insert-koin.io/docs/reference/koin-test/verify/>.
