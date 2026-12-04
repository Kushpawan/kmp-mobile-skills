package com.example.app.ui

import androidx.compose.foundation.isSystemInDarkTheme
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.darkColorScheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.runtime.Composable
import androidx.lifecycle.viewmodel.navigation3.rememberViewModelStoreNavEntryDecorator
import androidx.navigation3.runtime.NavKey
import androidx.navigation3.runtime.entryProvider
import androidx.navigation3.runtime.rememberNavBackStack
import androidx.navigation3.runtime.rememberSaveableStateHolderNavEntryDecorator
import androidx.navigation3.ui.NavDisplay
import androidx.savedstate.serialization.SavedStateConfiguration
import com.example.app.ui.editor.NoteEditorScreen
import com.example.app.ui.list.NotesListScreen
import kotlinx.serialization.ExperimentalSerializationApi
import kotlinx.serialization.Serializable
import kotlinx.serialization.modules.SerializersModule
import kotlinx.serialization.modules.polymorphic
import kotlinx.serialization.modules.subclassesOfSealed

@Serializable
sealed interface Route : NavKey {
    @Serializable
    data object NotesList : Route

    /** `noteId == 0` opens an empty editor for a new note. */
    @Serializable
    data class Editor(val noteId: Long = 0L) : Route
}

// iOS has no reflection-based serializer, so every NavKey subtype is registered explicitly.
@OptIn(ExperimentalSerializationApi::class)
private val navConfig = SavedStateConfiguration {
    serializersModule = SerializersModule {
        polymorphic(NavKey::class) {
            subclassesOfSealed<Route>()
        }
    }
}

@Composable
fun App() {
    MaterialTheme(colorScheme = if (isSystemInDarkTheme()) darkColorScheme() else lightColorScheme()) {
        val backStack = rememberNavBackStack(navConfig, Route.NotesList)
        NavDisplay(
            backStack = backStack,
            onBack = { backStack.removeLastOrNull() },
            entryDecorators = listOf(
                rememberSaveableStateHolderNavEntryDecorator(),
                rememberViewModelStoreNavEntryDecorator(),
            ),
            entryProvider = entryProvider {
                entry<Route.NotesList> {
                    NotesListScreen(
                        onAddNote = { backStack.add(Route.Editor()) },
                        onOpenNote = { id -> backStack.add(Route.Editor(id)) },
                    )
                }
                entry<Route.Editor> { route ->
                    NoteEditorScreen(
                        noteId = route.noteId,
                        onDone = { backStack.removeLastOrNull() },
                    )
                }
            },
        )
    }
}
