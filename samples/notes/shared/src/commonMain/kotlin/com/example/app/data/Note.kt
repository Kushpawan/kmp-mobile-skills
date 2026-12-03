package com.example.app.data

/** Domain model shown by the UI. Storage details stay in [com.example.app.data.local.NoteEntity]. */
data class Note(
    val id: Long,
    val title: String,
    val body: String,
    val updatedAtEpochMillis: Long,
)
