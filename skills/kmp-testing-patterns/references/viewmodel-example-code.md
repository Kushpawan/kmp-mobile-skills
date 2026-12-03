# Worked example, part 1: the ViewModel and its test doubles

- [The production code](#the-production-code)
- [Test doubles](#test-doubles)

One complete feature: a notes list that loads, deletes and opens notes. The ViewModel exposes
durable **state** (`StateFlow`) and one-shot **effects** (navigation, messages). The tests that
exercise this code are in the worked example's second part, `viewmodel-example-tests.md`. If the
project has its own base class (an `MviViewModel<State, Effect>` with `updateState {}` /
`postEffect()`), keep the same structure and call its API instead.

## The production code

```kotlin
// commonMain - com/example/app/core/DispatcherProvider.kt
package com.example.app.core

import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.IO

/** Injected instead of calling Dispatchers.IO directly, so tests can swap in a TestDispatcher. */
interface DispatcherProvider {
    val main: CoroutineDispatcher
    val io: CoroutineDispatcher
    val default: CoroutineDispatcher
}

object DefaultDispatcherProvider : DispatcherProvider {
    override val main: CoroutineDispatcher = Dispatchers.Main
    override val io: CoroutineDispatcher = Dispatchers.IO       // kotlinx.coroutines.IO import is needed in commonMain
    override val default: CoroutineDispatcher = Dispatchers.Default
}
```

```kotlin
// commonMain - com/example/app/notes/Notes.kt
package com.example.app.notes

data class Note(val id: String, val title: String)

sealed interface NotesResult {
    data class Success(val notes: List<Note>) : NotesResult
    data class Failure(val message: String) : NotesResult
}

interface NotesRepository {
    suspend fun loadNotes(): NotesResult
    suspend fun deleteNote(id: String): Boolean
}

data class NotesUiState(
    val isLoading: Boolean = false,
    val notes: List<Note> = emptyList(),
    val errorMessage: String? = null,
) {
    // Derived in the state, not in the Composable, so it is unit-testable.
    val isEmpty: Boolean get() = !isLoading && errorMessage == null && notes.isEmpty()
}

sealed interface NotesAction {
    data object Refresh : NotesAction
    data class Delete(val id: String) : NotesAction
    data class Open(val id: String) : NotesAction
}

sealed interface NotesEffect {
    data class NavigateToEditor(val noteId: String) : NotesEffect
    data class ShowMessage(val text: String) : NotesEffect
}
```

```kotlin
// commonMain - com/example/app/notes/NotesViewModel.kt
package com.example.app.notes

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.core.DispatcherProvider
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.receiveAsFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

class NotesViewModel(
    private val notesRepository: NotesRepository,
    private val dispatchers: DispatcherProvider,
) : ViewModel() {

    private val _state = MutableStateFlow(NotesUiState())
    val state: StateFlow<NotesUiState> = _state.asStateFlow()

    private val _effects = Channel<NotesEffect>(Channel.BUFFERED)
    val effects: Flow<NotesEffect> = _effects.receiveAsFlow()

    fun onAction(action: NotesAction) {
        when (action) {
            NotesAction.Refresh -> refresh()
            is NotesAction.Delete -> delete(action.id)
            is NotesAction.Open -> viewModelScope.launch { _effects.send(NotesEffect.NavigateToEditor(action.id)) }
        }
    }

    private fun refresh() {
        viewModelScope.launch {
            _state.update { it.copy(isLoading = true, errorMessage = null) }
            val result = withContext(dispatchers.io) { notesRepository.loadNotes() }
            _state.update {
                when (result) {
                    is NotesResult.Success -> it.copy(isLoading = false, notes = result.notes)
                    is NotesResult.Failure -> it.copy(isLoading = false, errorMessage = result.message)
                }
            }
        }
    }

    private fun delete(id: String) {
        viewModelScope.launch {
            val deleted = withContext(dispatchers.io) { notesRepository.deleteNote(id) }
            if (deleted) {
                _state.update { s -> s.copy(notes = s.notes.filterNot { it.id == id }) }
            } else {
                _effects.send(NotesEffect.ShowMessage("Could not delete the note"))
            }
        }
    }
}
```

## Test doubles

```kotlin
// commonTest - com/example/app/core/TestDispatcherProvider.kt
package com.example.app.core

import kotlinx.coroutines.test.TestDispatcher

class TestDispatcherProvider(dispatcher: TestDispatcher) : DispatcherProvider {
    override val main = dispatcher
    override val io = dispatcher
    override val default = dispatcher
}
```

```kotlin
// commonTest - com/example/app/notes/FakeNotesRepository.kt
package com.example.app.notes

import kotlinx.coroutines.CompletableDeferred

/** Hand-written fake: settable results, call counters, recorded arguments. Runs on every target. */
class FakeNotesRepository : NotesRepository {
    var notes: List<Note> = emptyList()
    var loadResult: NotesResult? = null              // null -> Success(notes)
    var deleteSucceeds: Boolean = true
    var loadGate: CompletableDeferred<Unit>? = null  // set it to hold a load "in flight"

    var loadCalls = 0
        private set
    val deletedIds = mutableListOf<String>()

    override suspend fun loadNotes(): NotesResult {
        loadCalls++
        loadGate?.await()
        return loadResult ?: NotesResult.Success(notes)
    }

    override suspend fun deleteNote(id: String): Boolean {
        deletedIds += id
        return deleteSucceeds
    }
}

fun note(id: String) = Note(id = id, title = "Note $id")
```
