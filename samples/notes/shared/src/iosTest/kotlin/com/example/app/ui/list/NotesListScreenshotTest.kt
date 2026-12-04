package com.example.app.ui.list

import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.onRoot
import androidx.compose.ui.test.v2.runComposeUiTest
import com.example.app.data.Note
import com.github.takahirom.roborazzi.ExperimentalRoborazziApi
import io.github.takahirom.roborazzi.captureRoboImage
import kotlin.test.Test

/**
 * Roborazzi screenshot test (iOS only; Roborazzi's iOS support is experimental).
 * Record: ./gradlew :shared:recordRoborazziIosSimulatorArm64
 * Verify: ./gradlew :shared:verifyRoborazziIosSimulatorArm64
 */
@OptIn(ExperimentalTestApi::class, ExperimentalRoborazziApi::class)
class NotesListScreenshotTest {

    @Test
    fun should_matchGolden_when_listHasNotes() = runComposeUiTest {
        setContent {
            MaterialTheme(colorScheme = lightColorScheme()) {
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

        onRoot().captureRoboImage(this, filePath = "notes_list.png")
    }
}
