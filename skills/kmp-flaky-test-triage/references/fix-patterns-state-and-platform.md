# Fix patterns: shared state, time and Kotlin/Native

- [1. Time, time zones and locales](#1-time-time-zones-and-locales)
- [2. Koin and other global state](#2-koin-and-other-global-state)
- [3. Randomness and generated IDs](#3-randomness-and-generated-ids)
- [4. iOS / Kotlin/Native specifics](#4-ios--kotlinnative-specifics)
- [5. Finding the test that pollutes another](#5-finding-the-test-that-pollutes-another)

Examples use the notes domain and `kotlin.test` + `kotlinx-coroutines-test` + Turbine. Adapt names
and helpers to the project — if it already has a `DispatcherProvider` or a main-dispatcher helper,
use that.

## 1. Time, time zones and locales

Code that reads the system clock or time zone gives different answers on CI (often UTC), near
midnight, at month or year boundaries, and across daylight-saving changes. Inject them:

```kotlin
// commonMain — Clock is kotlin.time.Clock (Kotlin 2.1.20+, @ExperimentalTime) or, with
// kotlinx-datetime before 0.7, kotlinx.datetime.Clock. Use whichever the project already uses.
class NoteFactory(
    private val clock: Clock,
    private val timeZone: TimeZone,
) {
    fun create(title: String): Note =
        Note(title = title, createdOn = clock.now().toLocalDateTime(timeZone).date)
}

// commonTest
private class FixedClock(private val instant: Instant) : Clock {
    override fun now(): Instant = instant
}

@Test
fun should_useLocalDate_when_utcIsAlreadyTomorrow() {
    val factory = NoteFactory(
        clock = FixedClock(Instant.parse("2025-03-01T02:30:00Z")),
        timeZone = TimeZone.of("America/New_York"),
    )

    assertEquals(LocalDate(2025, 2, 28), factory.create("Groceries").createdOn)
}
```

- For durations inside coroutines, `runTest` provides virtual time; `TestScope.testTimeSource`
  measures it.
- Format and parse with an explicit locale or a fixed pattern in production code, so a device or
  CI machine in another language cannot change the result.

## 2. Koin and other global state

`startKoin` registers a global instance. A test that starts it without stopping it breaks the next
test with *"A Koin Application has already been started"*, or leaks definitions into it.

```kotlin
class NotesModuleTest {
    @AfterTest
    fun tearDown() = stopKoin()

    @Test
    fun should_resolveRepository_when_notesModuleLoaded() {
        val koin = startKoin { modules(notesModule, testOverridesModule) }.koin
        assertNotNull(koin.get<NotesRepository>())
    }
}

// Or avoid the global context entirely:
val koin = koinApplication { modules(notesModule, testOverridesModule) }.koin
```

Unit tests of a ViewModel or repository rarely need DI at all — construct the object with fakes.

The same applies to anything global: `object` caches, top-level `var`s, a fake stored in a
companion object, a database file with a fixed name. Create fresh instances per test, or reset
them in `@AfterTest`. As a quick diagnostic on the JVM, running each test class in its own JVM
(`tasks.withType<Test>().configureEach { forkEvery = 1 }`, temporarily) makes a shared-state
flake disappear — which confirms the class of bug, not the fix.

## 3. Randomness and generated IDs

```kotlin
class NoteIdGenerator(private val random: Random) {
    fun next(): String = "note-" + random.nextLong().toULong().toString(16)
}

// test: deterministic
val ids = NoteIdGenerator(Random(seed = 42))
```

Assert on behaviour (uniqueness, format) or on values produced by the seeded generator — never on
`Random.Default` output.

## 4. iOS / Kotlin/Native specifics

- **Same tests, different runtime.** `commonTest` runs on Kotlin/Native for iOS targets: real
  threads, a different GC, and a real main queue. A test that is stable on the JVM can still flake
  there — always loop the iOS task too.
- **In-process repetition.** The test binary accepts `--ktest_repeat=N` and `--ktest_filter=…`
  (see `--help`), which repeats tests in one process. Use it to expose state that leaks between
  runs; Gradle loops start a fresh process each time and hide that.
- **Release timing of Swift/ObjC objects.** Objects that crossed into Kotlin are freed only after a
  Kotlin GC, and their `deinit` runs after that cycle. Do not assert that something was released
  "by now"; assert that the cleanup method was called.
- **Simulator state persists.** Files and `NSUserDefaults` written by one run can still be there in
  the next run on the same simulator. Use a unique directory or defaults suite per test and delete
  it in `@AfterTest`.
- **Environment.** Variables prefixed `SIMCTL_CHILD_` are passed to the process started by
  `xcrun simctl spawn`, e.g. `SIMCTL_CHILD_TZ=Asia/Tokyo` to try another time zone.

## 5. Finding the test that pollutes another

1. Get the order tests ran in from the failing CI run (JUnit XML timestamps or the log).
2. Run the flaky test together with the first half of the tests that ran before it. Fails → the
   polluter is in that half; passes → the other half.
3. Repeat until one test remains. Look at what it leaves behind: `Dispatchers.Main`, Koin, an
   `object`, a file, a static fake.

```bash
./gradlew :shared:testDebugUnitTest \
  --tests 'com.example.app.orders.OrdersRepositoryTest' \
  --tests 'com.example.app.notes.NotesViewModelTest' --rerun
```

Fix the polluter (it should clean up) **and** make the victim independent of it.
