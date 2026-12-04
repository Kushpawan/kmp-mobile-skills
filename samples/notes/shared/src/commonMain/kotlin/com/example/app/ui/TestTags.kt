package com.example.app.ui

/**
 * Test tag contract. Compose UI tests, screenshot tests and Maestro flows in this repository
 * depend on these exact strings; Android exposes them as resource ids (testTagsAsResourceId).
 */
object TestTags {
    const val NOTES_LIST = "notes_list"
    const val EMPTY_STATE = "empty_state"
    const val ADD_NOTE_BUTTON = "add_note_button"
    const val EDITOR_TITLE_FIELD = "editor_title_field"
    const val EDITOR_BODY_FIELD = "editor_body_field"
    const val SAVE_NOTE_BUTTON = "save_note_button"
    const val EDITOR_BACK_BUTTON = "editor_back_button"

    fun noteRow(id: Long): String = "note_row_$id"
}
