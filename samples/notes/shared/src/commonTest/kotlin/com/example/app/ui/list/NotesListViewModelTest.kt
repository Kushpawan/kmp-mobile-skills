package com.example.app.ui.list

import com.example.app.data.Note
import com.example.app.data.NoteRepository
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.flow
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceUntilIdle
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import kotlin.test.AfterTest
import kotlin.test.BeforeTest
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertNull
import kotlin.test.assertTrue

@OptIn(ExperimentalCoroutinesApi::class)
class NotesListViewModelTest {

    private val dispatcher = StandardTestDispatcher()

    @BeforeTest
    fun setUp() = Dispatchers.setMain(dispatcher)

    @AfterTest
    fun tearDown() = Dispatchers.resetMain()

    @Test
    fun should_beLoading_when_created() = runTest(dispatcher) {
        val viewModel = NotesListViewModel(FakeNoteRepository())

        assertTrue(viewModel.state.value.isLoading)
    }

    @Test
    fun should_showEmptyList_when_repositoryHasNoNotes() = runTest(dispatcher) {
        val viewModel = NotesListViewModel(FakeNoteRepository())

        advanceUntilIdle()

        val state = viewModel.state.value
        assertEquals(false, state.isLoading)
        assertTrue(state.notes.isEmpty())
        assertNull(state.errorMessage)
    }

    @Test
    fun should_showNewNote_when_repositoryEmitsAfterSave() = runTest(dispatcher) {
        val repository = FakeNoteRepository()
        val viewModel = NotesListViewModel(repository)
        advanceUntilIdle()

        repository.saveNote(id = 0, title = "Groceries", body = "Milk")
        advanceUntilIdle()

        assertEquals(listOf("Groceries"), viewModel.state.value.notes.map { it.title })
    }

    @Test
    fun should_showError_when_repositoryFails() = runTest(dispatcher) {
        val viewModel = NotesListViewModel(FailingNoteRepository())

        advanceUntilIdle()

        val state = viewModel.state.value
        assertEquals(false, state.isLoading)
        assertEquals(NotesListViewModel.LOAD_ERROR, state.errorMessage)
    }
}

private class FakeNoteRepository : NoteRepository {
    private val notes = MutableStateFlow<List<Note>>(emptyList())
    private var nextId = 1L

    override fun observeNotes(): Flow<List<Note>> = notes

    override suspend fun getNote(id: Long): Note? = notes.value.firstOrNull { it.id == id }

    override suspend fun saveNote(id: Long, title: String, body: String): Long {
        val storedId = if (id == 0L) nextId++ else id
        val note = Note(id = storedId, title = title, body = body, updatedAtEpochMillis = storedId)
        notes.update { current -> listOf(note) + current.filterNot { it.id == storedId } }
        return storedId
    }
}

private class FailingNoteRepository : NoteRepository {
    override fun observeNotes(): Flow<List<Note>> = flow { throw IllegalStateException("disk error") }

    override suspend fun getNote(id: Long): Note? = null

    override suspend fun saveNote(id: Long, title: String, body: String): Long = error("unused")
}
