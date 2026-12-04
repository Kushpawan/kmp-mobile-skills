# Worked example, part 2: the ViewModel test class

- [The test class](#the-test-class)
- [Why each choice](#why-each-choice)

Seven tests for the `NotesViewModel`, `FakeNotesRepository`, `TestDispatcherProvider` and `note()`
helper from `viewmodel-example-code.md`. Every test asserts state **and** effects.

## The test class

```kotlin
// commonTest - com/example/app/notes/NotesViewModelTest.kt
package com.example.app.notes

import com.example.app.core.TestDispatcherProvider
import kotlinx.coroutines.CompletableDeferred
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.toList
import kotlinx.coroutines.launch
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.TestScope
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import kotlin.test.AfterTest
import kotlin.test.BeforeTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

@OptIn(ExperimentalCoroutinesApi::class)
class NotesViewModelTest {

    // One scheduler for everything: Main, the injected dispatchers, and runTest.
    private val testDispatcher = StandardTestDispatcher()
    private val notesRepository = FakeNotesRepository()

    @BeforeTest
    fun setUp() {
        // viewModelScope runs on Dispatchers.Main. JVM tests have no Main, and an iOS test
        // binary does not drain the main queue, so replace it in every test.
        Dispatchers.setMain(testDispatcher)
    }

    @AfterTest
    fun tearDown() {
        Dispatchers.resetMain()
    }

    private fun createViewModel() = NotesViewModel(
        notesRepository = notesRepository,
        dispatchers = TestDispatcherProvider(testDispatcher),
    )

    /** Collects effects eagerly, BEFORE the action under test, and stops when the test ends. */
    private fun TestScope.collectEffects(viewModel: NotesViewModel): List<NotesEffect> {
        val effects = mutableListOf<NotesEffect>()
        backgroundScope.launch(UnconfinedTestDispatcher(testScheduler)) { viewModel.effects.toList(effects) }
        return effects
    }

    @Test
    fun should_showNotes_when_refreshSucceeds() = runTest {
        // Arrange
        notesRepository.notes = listOf(note("1"), note("2"))
        val viewModel = createViewModel()
        val effects = collectEffects(viewModel)

        // Act
        viewModel.onAction(NotesAction.Refresh)
        advanceUntilIdle()

        // Assert - state AND effects
        assertEquals(NotesUiState(notes = listOf(note("1"), note("2"))), viewModel.state.value)
        assertEquals(emptyList(), effects)
        assertEquals(1, notesRepository.loadCalls)
    }

    @Test
    fun should_showLoading_when_refreshIsInFlight() = runTest {
        notesRepository.loadGate = CompletableDeferred()
        val viewModel = createViewModel()

        viewModel.onAction(NotesAction.Refresh)
        runCurrent()                                   // run what is ready; the load is parked on the gate

        assertTrue(viewModel.state.value.isLoading)

        notesRepository.loadGate?.complete(Unit)
        advanceUntilIdle()

        assertFalse(viewModel.state.value.isLoading)
    }

    @Test
    fun should_showErrorAndNoEffect_when_refreshFails() = runTest {
        notesRepository.loadResult = NotesResult.Failure(message = "offline")
        val viewModel = createViewModel()
        val effects = collectEffects(viewModel)

        viewModel.onAction(NotesAction.Refresh)
        advanceUntilIdle()

        assertEquals(NotesUiState(errorMessage = "offline"), viewModel.state.value)
        assertFalse(viewModel.state.value.isEmpty)
        assertEquals(emptyList(), effects)
    }

    @Test
    fun should_removeNote_when_deleteSucceeds() = runTest {
        notesRepository.notes = listOf(note("1"), note("2"))
        val viewModel = createViewModel()
        viewModel.onAction(NotesAction.Refresh)
        advanceUntilIdle()
        val effects = collectEffects(viewModel)

        viewModel.onAction(NotesAction.Delete(id = "1"))
        advanceUntilIdle()

        assertEquals(listOf(note("2")), viewModel.state.value.notes)
        assertEquals(listOf("1"), notesRepository.deletedIds)
        assertEquals(emptyList(), effects)
    }

    @Test
    fun should_keepNoteAndShowMessage_when_deleteFails() = runTest {
        notesRepository.notes = listOf(note("1"))
        notesRepository.deleteSucceeds = false
        val viewModel = createViewModel()
        viewModel.onAction(NotesAction.Refresh)
        advanceUntilIdle()
        val effects = collectEffects(viewModel)

        viewModel.onAction(NotesAction.Delete(id = "1"))
        advanceUntilIdle()

        assertEquals(listOf(note("1")), viewModel.state.value.notes)
        assertEquals(listOf<NotesEffect>(NotesEffect.ShowMessage("Could not delete the note")), effects)
    }

    @Test
    fun should_navigateToEditor_when_noteOpened() = runTest {
        val viewModel = createViewModel()
        val effects = collectEffects(viewModel)

        viewModel.onAction(NotesAction.Open(id = "42"))
        advanceUntilIdle()

        assertEquals(listOf<NotesEffect>(NotesEffect.NavigateToEditor(noteId = "42")), effects)
        assertEquals(NotesUiState(), viewModel.state.value)   // opening must not touch state
    }

    @Test
    fun should_reportEmpty_when_loadedListIsEmpty() = runTest {
        val viewModel = createViewModel()

        viewModel.onAction(NotesAction.Refresh)
        advanceUntilIdle()

        assertTrue(viewModel.state.value.isEmpty)
    }
}
```

## Why each choice

| Choice | Reason |
|---|---|
| `Dispatchers.setMain` in `@BeforeTest`, `resetMain` in `@AfterTest` | `viewModelScope` uses `Dispatchers.Main`. JVM host tests fail with "Module with the Main dispatcher is missing" (or, on Android unit tests, "Method getMainLooper in android.os.Looper not mocked"). |
| One `StandardTestDispatcher` shared by Main, the injected provider and `runTest` | `runTest` picks up the scheduler of a `TestDispatcher` installed as Main. One scheduler means `advanceUntilIdle()` drives every coroutine, and `delay` uses virtual time. |
| `runCurrent()` versus `advanceUntilIdle()` | `runCurrent()` runs only the tasks that are due now, which is how you observe an in-flight state. `advanceUntilIdle()` runs everything, including virtual delays. |
| Effects collected in `backgroundScope` with `UnconfinedTestDispatcher(testScheduler)` | The collector is subscribed before the action and receives each effect immediately. `backgroundScope` is cancelled when the test ends, so the endless collection does not hang `runTest`. With a `MutableSharedFlow(replay = 0)`, an effect emitted before anyone collects is lost for good. |
| A `CompletableDeferred` gate in the fake | The only reliable way to assert a loading state. `StateFlow` conflates, so a fast fake can move from loading to loaded before anyone reads it. |
| Hand-written fake | Runs unchanged on JVM, Android and Kotlin/Native. JVM mocking libraries do not. |
| Equality on the whole `UiState` | One assertion catches unexpected changes to fields you did not think about. |
