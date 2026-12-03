# Fix patterns: coroutines, dispatchers and flows

- [1. Inject dispatchers; share one test scheduler](#1-inject-dispatchers-share-one-test-scheduler)
- [2. `Dispatchers.Main` in tests](#2-dispatchersmain-in-tests)
- [3. One-shot events: collect before you act](#3-one-shot-events-collect-before-you-act)
- [4. `StateFlow`: control intermediate states instead of racing them](#4-stateflow-control-intermediate-states-instead-of-racing-them)

Examples use the notes domain and `kotlin.test` + `kotlinx-coroutines-test` + Turbine. Adapt names
and helpers to the project — if it already has a `DispatcherProvider` or a main-dispatcher helper,
use that.

## 1. Inject dispatchers; share one test scheduler

Production code that hard-codes `Dispatchers.IO` or `Dispatchers.Default` runs on real threads in
tests: `runTest` cannot skip its delays or wait for it, so assertions race it.

```kotlin
// commonMain
interface DispatcherProvider {
    val main: CoroutineDispatcher
    val io: CoroutineDispatcher
    val default: CoroutineDispatcher
}

class DefaultDispatcherProvider : DispatcherProvider {
    override val main: CoroutineDispatcher = Dispatchers.Main
    // In commonMain, Dispatchers.IO needs `import kotlinx.coroutines.IO` and resolves only when
    // every target is JVM/Android or Native.
    override val io: CoroutineDispatcher = Dispatchers.IO
    override val default: CoroutineDispatcher = Dispatchers.Default
}

class NotesRepositoryImpl(
    private val api: NotesApi,
    private val dao: NotesDao,
    private val dispatchers: DispatcherProvider,
) : NotesRepository {
    override suspend fun refresh() = withContext(dispatchers.io) {
        dao.replaceAll(api.fetchNotes().map { it.toEntity() })
    }
}
```

```kotlin
// commonTest — every dispatcher comes from the test's scheduler, so runTest controls all of them.
class TestDispatcherProvider(scheduler: TestCoroutineScheduler) : DispatcherProvider {
    private val dispatcher = StandardTestDispatcher(scheduler)
    override val main: CoroutineDispatcher = dispatcher
    override val io: CoroutineDispatcher = dispatcher
    override val default: CoroutineDispatcher = dispatcher
}
```

Rules:

- Build every test dispatcher from `testScheduler`. A `StandardTestDispatcher()` without an
  argument, created inside the test body, may start its own scheduler — two virtual clocks, and
  delays on one are not skipped by the other.
- `StandardTestDispatcher` queues work until the test advances it: call `runCurrent()` to run what
  is due now, `advanceUntilIdle()` to run everything, `advanceTimeBy(…)` for time-based logic.
- `UnconfinedTestDispatcher` runs launched coroutines eagerly. Use it where eager is the intent
  (simple collectors), not to make ordering problems disappear.

## 2. `Dispatchers.Main` in tests

`viewModelScope` and most UI-facing code use `Dispatchers.Main`. Without a replacement:

- On the JVM / Android host the test fails with *"Module with the Main dispatcher had failed to
  initialize. For tests Dispatchers.setMain from kotlinx-coroutines-test module can be used"* or
  *"Module with the Main dispatcher is missing"*.
- On iOS the main queue is real; work posted to it can wait indefinitely while the test runs, so
  the test hangs or hits the `runTest` timeout.

```kotlin
@OptIn(ExperimentalCoroutinesApi::class)
class NotesViewModelTest {

    @BeforeTest
    fun setUp() {
        // Set before runTest: runTest then adopts this dispatcher's scheduler as its own.
        Dispatchers.setMain(StandardTestDispatcher())
    }

    @AfterTest
    fun tearDown() {
        Dispatchers.resetMain()   // otherwise the next test inherits this dispatcher
    }

    @Test
    fun should_showNotes_when_loadSucceeds() = runTest {
        val repository = FakeNotesRepository(notes = listOf(Note(id = "n1", title = "Groceries")))
        val viewModel = NotesViewModel(repository, TestDispatcherProvider(testScheduler))

        viewModel.onAction(NotesAction.Load)
        advanceUntilIdle()

        assertEquals(listOf("Groceries"), viewModel.state.value.notes.map { it.title })
    }
}
```

On the Android host you can wrap this in a JUnit rule; in `commonTest` there are no rules, so use
`@BeforeTest` / `@AfterTest` in each class or the project's existing helper.

## 3. One-shot events: collect before you act

A `MutableSharedFlow` with `replay = 0` drops emissions that happen while nobody is collecting. If
the test starts collecting after calling the action, it passes only when the collector happens to
start first.

With Turbine — `test {}` starts collecting (up to the first suspension) before running the block:

```kotlin
@Test
fun should_navigateBack_when_saveSucceeds() = runTest {
    val viewModel = EditNoteViewModel(FakeNotesRepository(), TestDispatcherProvider(testScheduler))

    viewModel.effects.test {
        viewModel.onAction(EditNoteAction.Save)              // act inside the collector
        assertEquals(EditNoteEffect.NavigateBack, awaitItem())
        cancelAndIgnoreRemainingEvents()
    }
}
```

Without Turbine — an eager collector in `backgroundScope`, which `runTest` cancels at the end:

```kotlin
@Test
fun should_navigateBack_when_saveSucceeds() = runTest {
    val viewModel = EditNoteViewModel(FakeNotesRepository(), TestDispatcherProvider(testScheduler))
    val effects = mutableListOf<EditNoteEffect>()
    backgroundScope.launch(UnconfinedTestDispatcher(testScheduler)) { viewModel.effects.toList(effects) }

    viewModel.onAction(EditNoteAction.Save)
    advanceUntilIdle()

    assertEquals(listOf(EditNoteEffect.NavigateBack), effects)
}
```

Turbine's waits use a **wall-clock** timeout (default 3 seconds) that ignores virtual time. A
`No value produced in …` failure on CI means the emission did not happen in time — usually a
dispatcher outside the test scheduler — not that the timeout is too short.

Long-running collectors launched directly in the test body keep `runTest` from finishing until its
own timeout (60 seconds by default). Put them in `backgroundScope`.

## 4. `StateFlow`: control intermediate states instead of racing them

`StateFlow` keeps only the latest value and skips equal ones. A test that expects to observe
`Loading` before `Loaded` passes only when the collector runs between the two updates. Make the
intermediate state observable on purpose by holding the dependency:

```kotlin
class FakeNotesRepository(
    private val notes: List<Note> = emptyList(),
    val gate: CompletableDeferred<Unit>? = null,
) : NotesRepository {
    override suspend fun load(): List<Note> {
        gate?.await()          // the test decides when loading finishes
        return notes
    }
}

@Test
fun should_showLoading_when_loadIsInProgress() = runTest {
    val repository = FakeNotesRepository(gate = CompletableDeferred())
    val viewModel = NotesViewModel(repository, TestDispatcherProvider(testScheduler))

    viewModel.onAction(NotesAction.Load)
    runCurrent()
    assertTrue(viewModel.state.value.isLoading)

    repository.gate!!.complete(Unit)
    advanceUntilIdle()
    assertFalse(viewModel.state.value.isLoading)
}
```

If the screen only needs the settled state, assert only that.
