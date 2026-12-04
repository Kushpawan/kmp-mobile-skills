package com.example.app.ui.list

import androidx.compose.material3.MaterialTheme
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertIsDisplayed
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.v2.runComposeUiTest
import com.example.app.data.Note
import com.example.app.ui.TestTags
import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * Compose UI test on the common v2 API. Runs on iOS (`./gradlew :shared:iosSimulatorArm64Test`)
 * and as an Android device test; the Android host test task skips `*UiTest` classes because
 * common Compose UI tests cannot run as Android local tests.
 */
@OptIn(ExperimentalTestApi::class)
class NotesListContentUiTest {

    @Test
    fun should_showEmptyState_when_thereAreNoNotes() = runComposeUiTest {
        setContent {
            MaterialTheme {
                NotesListContent(state = NotesListUiState(isLoading = false), onAddNote = {}, onOpenNote = {})
            }
        }

        onNodeWithTag(TestTags.EMPTY_STATE).assertIsDisplayed()
        onNodeWithTag(TestTags.ADD_NOTE_BUTTON).assertIsDisplayed()
    }

    @Test
    fun should_openNote_when_rowIsClicked() = runComposeUiTest {
        var openedId: Long? = null
        val notes = listOf(Note(id = 7, title = "Groceries", body = "Milk", updatedAtEpochMillis = 0))
        setContent {
            MaterialTheme {
                NotesListContent(
                    state = NotesListUiState(isLoading = false, notes = notes),
                    onAddNote = {},
                    onOpenNote = { openedId = it },
                )
            }
        }

        onNodeWithTag(TestTags.NOTES_LIST).assertIsDisplayed()
        onNodeWithTag(TestTags.noteRow(7)).performClick()
        waitForIdle() // v2 runs on a StandardTestDispatcher

        assertEquals(7L, openedId)
    }
}
