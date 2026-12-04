package com.example.app.ui.editor

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.NoteRepository
import kotlinx.coroutines.channels.Channel
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.receiveAsFlow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch
import kotlin.coroutines.cancellation.CancellationException

data class NoteEditorUiState(
    val noteId: Long = 0L,
    val title: String = "",
    val body: String = "",
    val isLoading: Boolean = false,
    val isSaving: Boolean = false,
    val errorMessage: String? = null,
) {
    val isNew: Boolean get() = noteId == 0L
    val canSave: Boolean get() = !isLoading && !isSaving && (title.isNotBlank() || body.isNotBlank())
}

sealed interface NoteEditorEvent {
    data object Saved : NoteEditorEvent
}

/** Edits note [noteId]; `0` creates a new note. */
class NoteEditorViewModel(
    private val noteId: Long,
    private val repository: NoteRepository,
) : ViewModel() {

    private val _state = MutableStateFlow(NoteEditorUiState(noteId = noteId, isLoading = noteId != 0L))
    val state: StateFlow<NoteEditorUiState> = _state.asStateFlow()

    private val _events = Channel<NoteEditorEvent>(Channel.BUFFERED)
    val events: Flow<NoteEditorEvent> = _events.receiveAsFlow()

    init {
        if (noteId != 0L) load()
    }

    fun onTitleChange(title: String) = _state.update { it.copy(title = title) }

    fun onBodyChange(body: String) = _state.update { it.copy(body = body) }

    fun save() {
        val current = _state.value
        if (!current.canSave) return
        _state.update { it.copy(isSaving = true, errorMessage = null) }
        viewModelScope.launch {
            try {
                repository.saveNote(current.noteId, current.title.trim(), current.body.trim())
                _events.send(NoteEditorEvent.Saved)
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.update { it.copy(errorMessage = "Could not save the note.") }
            } finally {
                _state.update { it.copy(isSaving = false) }
            }
        }
    }

    private fun load() {
        viewModelScope.launch {
            try {
                val note = repository.getNote(noteId)
                _state.update {
                    if (note == null) {
                        it.copy(isLoading = false, errorMessage = "Note not found.")
                    } else {
                        it.copy(isLoading = false, title = note.title, body = note.body)
                    }
                }
            } catch (e: CancellationException) {
                throw e
            } catch (e: Exception) {
                _state.update { it.copy(isLoading = false, errorMessage = "Could not open the note.") }
            }
        }
    }
}
