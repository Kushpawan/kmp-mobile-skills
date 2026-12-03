package com.example.app.ui.list

import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.ExperimentalMaterial3Api
import androidx.compose.material3.ExtendedFloatingActionButton
import androidx.compose.material3.HorizontalDivider
import androidx.compose.material3.ListItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Scaffold
import androidx.compose.material3.Text
import androidx.compose.material3.TopAppBar
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.tooling.preview.Preview
import androidx.lifecycle.compose.collectAsStateWithLifecycle
import com.example.app.data.Note
import com.example.app.ui.TestTags
import org.koin.compose.viewmodel.koinViewModel

@Composable
fun NotesListScreen(
    onAddNote: () -> Unit,
    onOpenNote: (Long) -> Unit,
    viewModel: NotesListViewModel = koinViewModel(),
) {
    val state by viewModel.state.collectAsStateWithLifecycle()
    NotesListContent(state = state, onAddNote = onAddNote, onOpenNote = onOpenNote)
}

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun NotesListContent(
    state: NotesListUiState,
    onAddNote: () -> Unit,
    onOpenNote: (Long) -> Unit,
    modifier: Modifier = Modifier,
) {
    Scaffold(
        modifier = modifier,
        topBar = { TopAppBar(title = { Text("Notes") }) },
        floatingActionButton = {
            ExtendedFloatingActionButton(
                onClick = onAddNote,
                modifier = Modifier.testTag(TestTags.ADD_NOTE_BUTTON),
            ) {
                Text("New note")
            }
        },
    ) { padding ->
        Box(modifier = Modifier.fillMaxSize().padding(padding)) {
            when {
                state.isLoading -> CircularProgressIndicator(Modifier.align(Alignment.Center))
                state.errorMessage != null -> Text(
                    text = state.errorMessage,
                    color = MaterialTheme.colorScheme.error,
                    modifier = Modifier.align(Alignment.Center),
                )
                state.notes.isEmpty() -> Text(
                    text = "No notes yet",
                    style = MaterialTheme.typography.bodyLarge,
                    modifier = Modifier.align(Alignment.Center).testTag(TestTags.EMPTY_STATE),
                )
                else -> LazyColumn(modifier = Modifier.fillMaxSize().testTag(TestTags.NOTES_LIST)) {
                    items(state.notes, key = { it.id }) { note ->
                        NoteRow(note = note, onClick = { onOpenNote(note.id) })
                        HorizontalDivider()
                    }
                }
            }
        }
    }
}

@Composable
private fun NoteRow(note: Note, onClick: () -> Unit) {
    ListItem(
        onClick = onClick,
        modifier = Modifier.testTag(TestTags.noteRow(note.id)),
        supportingContent = if (note.body.isBlank()) null else {
            { Text(note.body, maxLines = 2, overflow = TextOverflow.Ellipsis) }
        },
    ) {
        Text(note.title.ifBlank { "Untitled" }, maxLines = 1, overflow = TextOverflow.Ellipsis)
    }
}

@Preview
@Composable
private fun NotesListContentPreview() {
    MaterialTheme {
        NotesListContent(
            state = NotesListUiState(
                isLoading = false,
                notes = listOf(
                    Note(id = 1, title = "Groceries", body = "Milk, eggs", updatedAtEpochMillis = 0),
                    Note(id = 2, title = "Ideas", body = "", updatedAtEpochMillis = 0),
                ),
            ),
            onAddNote = {},
            onOpenNote = {},
        )
    }
}
