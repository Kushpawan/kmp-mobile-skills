package com.example.app.data

import com.example.app.data.local.NoteDao
import com.example.app.data.local.NoteEntity
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.flow.map
import kotlin.time.Clock

interface NoteRepository {
    /** All notes, newest first. Re-emits whenever the notes table changes. */
    fun observeNotes(): Flow<List<Note>>

    suspend fun getNote(id: Long): Note?

    /** Inserts a note when [id] is 0, otherwise updates it. Returns the stored id. */
    suspend fun saveNote(id: Long, title: String, body: String): Long
}

class RoomNoteRepository(
    private val dao: NoteDao,
    private val nowEpochMillis: () -> Long = { Clock.System.now().toEpochMilliseconds() },
) : NoteRepository {

    override fun observeNotes(): Flow<List<Note>> =
        dao.observeAll().map { entities -> entities.map { it.toNote() } }

    override suspend fun getNote(id: Long): Note? = dao.getById(id)?.toNote()

    override suspend fun saveNote(id: Long, title: String, body: String): Long {
        val entity = NoteEntity(id = id, title = title, body = body, updatedAtEpochMillis = nowEpochMillis())
        return if (id == 0L) dao.insert(entity) else id.also { dao.update(entity) }
    }
}

private fun NoteEntity.toNote() = Note(
    id = id,
    title = title,
    body = body,
    updatedAtEpochMillis = updatedAtEpochMillis,
)
