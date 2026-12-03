package com.example.app.ui.list

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import com.example.app.data.Note
import com.example.app.data.NoteRepository
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import kotlinx.coroutines.flow.catch
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class NotesListUiState(
    val isLoading: Boolean = true,
    val notes: List<Note> = emptyList(),
    val errorMessage: String? = null,
)

class NotesListViewModel(private val repository: NoteRepository) : ViewModel() {

    private val _state = MutableStateFlow(NotesListUiState())
    val state: StateFlow<NotesListUiState> = _state.asStateFlow()

    init {
        viewModelScope.launch {
            repository.observeNotes()
                // `catch` only sees upstream failures; cancellation is never swallowed here.
                .catch { _state.update { it.copy(isLoading = false, errorMessage = LOAD_ERROR) } }
                .collect { notes ->
                    _state.update { it.copy(isLoading = false, notes = notes, errorMessage = null) }
                }
        }
    }

    internal companion object {
        const val LOAD_ERROR = "Could not load notes."
    }
}
