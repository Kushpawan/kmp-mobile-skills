# Notes UI test examples

Complete `commonTest` code for the notes example: a list screen (`NotesListContent`,
`NotesListViewModel`) and an editor (`NoteEditorContent`, `NoteEditorScreen`, `NoteEditorViewModel`)
over a `NoteRepository`. Use the project's own names; the tag strings are the notes contract.

- [Tags](#tags)
- [Fake repository](#fake-repository)
- [Content tests for the editor](#content-tests-for-the-editor)
- [Screen test that sees the in-flight state](#screen-test-that-sees-the-in-flight-state)
- [Screen test with Koin](#screen-test-with-koin)
- [Time, animations and delays](#time-animations-and-delays)
- [Font scale and right-to-left without DeviceConfigurationOverride](#font-scale-and-right-to-left-without-deviceconfigurationoverride)
- [Compose resources on web](#compose-resources-on-web)

## Tags

Production code and tests read the same constants. If the project already has a tags object, use
it; do not create a second one.

```kotlin
// commonMain
object TestTags {
    const val NOTES_LIST = "notes_list"
    const val EMPTY_STATE = "empty_state"
    const val ADD_NOTE_BUTTON = "add_note_button"
    const val EDITOR_TITLE_FIELD = "editor_title_field"
    const val EDITOR_BODY_FIELD = "editor_body_field"
    const val SAVE_NOTE_BUTTON = "save_note_button"
    const val EDITOR_BACK_BUTTON = "editor_back_button"

    fun noteRow(id: Long): String = "note_row_$id"   // stable id, never a list index
}
```

## Fake repository

```kotlin
// commonTest
class FakeNoteRepository(initial: List<Note> = emptyList()) : NoteRepository {
    private val notes = MutableStateFlow(initial)
    val saved = mutableListOf<Note>()

    /** Set to hold `saveNote` until the test completes it, to observe the in-flight UI. */
    var saveGate: CompletableDeferred<Unit>? = null
    var saveFails = false

    override fun observeNotes(): Flow<List<Note>> = notes

    override suspend fun getNote(id: Long): Note? = notes.value.firstOrNull { it.id == id }

    override suspend fun saveNote(id: Long, title: String, body: String): Long {
        saveGate?.await()
        if (saveFails) throw IllegalStateException("disk full")
        val newId = if (id == 0L) (notes.value.maxOfOrNull { it.id } ?: 0L) + 1 else id
        val note = Note(id = newId, title = title, body = body, updatedAtEpochMillis = 0)
        saved += note
        notes.update { current -> current.filterNot { it.id == newId } + note }
        return newId
    }
}
```

## Content tests for the editor

```kotlin
@OptIn(ExperimentalTestApi::class)
class NoteEditorContentTest {

    private fun ComposeUiTest.showEditor(
        state: NoteEditorUiState,
        onTitleChange: (String) -> Unit = {},
        onSave: () -> Unit = {},
        onBack: () -> Unit = {},
    ) = setContent {
        AppTheme {
            NoteEditorContent(state = state, onTitleChange = onTitleChange, onBodyChange = {}, onSave = onSave, onBack = onBack)
        }
    }

    @Test
    fun should_disableSave_when_titleAndBodyAreBlank() = runComposeUiTest {
        showEditor(NoteEditorUiState())

        onNodeWithTag(TestTags.SAVE_NOTE_BUTTON).assertIsNotEnabled()
    }

    @Test
    fun should_disableSave_when_saveIsInProgress() = runComposeUiTest {
        showEditor(NoteEditorUiState(title = "Groceries", isSaving = true))

        onNodeWithTag(TestTags.SAVE_NOTE_BUTTON).assertIsNotEnabled()
    }

    @Test
    fun should_reportTitle_when_userTypesTitle() = runComposeUiTest {
        val titles = mutableListOf<String>()
        showEditor(NoteEditorUiState(), onTitleChange = { titles += it })

        onNodeWithTag(TestTags.EDITOR_TITLE_FIELD).performTextInput("Groceries")
        waitForIdle()

        // A value-driven field may report once per edit; assert the last value, not the count.
        assertEquals("Groceries", titles.last())
    }

    @Test
    fun should_callBack_when_backButtonIsClicked() = runComposeUiTest {
        var backs = 0
        showEditor(NoteEditorUiState(), onBack = { backs++ })

        onNodeWithTag(TestTags.EDITOR_BACK_BUTTON).performClick()
        waitForIdle()

        assertEquals(1, backs)
    }
}
```

- With a pure `state` + callbacks view, typed text does not appear in the field unless the test
  feeds the state back. Assert the callback, not the field text.
- `performTextReplacement("new")` replaces the whole text; `performTextClearance()` empties it.

## Screen test that sees the in-flight state

Use a `StandardTestDispatcher` for `Dispatchers.Main` when the test must stop between "save started"
and "save finished". The ViewModel's coroutines then run only when the test advances that
dispatcher.

```kotlin
@OptIn(ExperimentalTestApi::class, ExperimentalCoroutinesApi::class)
class NoteEditorSaveTest {
    private val mainDispatcher = StandardTestDispatcher()
    private val repository = FakeNoteRepository()

    @BeforeTest fun setUp() = Dispatchers.setMain(mainDispatcher)
    @AfterTest fun tearDown() = Dispatchers.resetMain()

    @Test
    fun should_disableSaveUntilSaveCompletes_when_saveIsClicked() = runComposeUiTest {
        repository.saveGate = CompletableDeferred()
        var done = false
        val viewModel = NoteEditorViewModel(noteId = 0L, repository = repository)
        setContent { AppTheme { NoteEditorScreen(noteId = 0L, onDone = { done = true }, viewModel = viewModel) } }

        onNodeWithTag(TestTags.EDITOR_TITLE_FIELD).performTextInput("Groceries")
        onNodeWithTag(TestTags.SAVE_NOTE_BUTTON).performClick()
        mainDispatcher.scheduler.runCurrent()                // save starts and parks on the gate

        onNodeWithTag(TestTags.SAVE_NOTE_BUTTON).assertIsNotEnabled()   // finder syncs Compose
        assertFalse(done)

        repository.saveGate?.complete(Unit)
        mainDispatcher.scheduler.advanceUntilIdle()          // save finishes, the Saved event is sent
        waitForIdle()                                        // the screen's LaunchedEffect collects it

        assertEquals(listOf("Groceries"), repository.saved.map { it.title })
        assertTrue(done)
    }
}
```

- Two clocks, two calls: `mainDispatcher.scheduler.*` for `viewModelScope`, `waitForIdle()` or a
  finder for Compose. Forgetting the first leaves the ViewModel idle; forgetting the second leaves
  the UI stale.
- If the screen collects events inside `withContext(Dispatchers.Main.immediate)` or
  `repeatOnLifecycle`, the collector itself runs on `mainDispatcher`; advance it as well.

## Screen test with Koin

Prefer passing the ViewModel. When the screen must resolve it with `koinViewModel()`:

```kotlin
@OptIn(ExperimentalTestApi::class, ExperimentalCoroutinesApi::class)
class NotesListScreenKoinTest {
    private val now = 0L
    private val repository = FakeNoteRepository(
        initial = listOf(Note(1, "Groceries", "", now), Note(2, "Ideas", "", now)),
    )

    @BeforeTest fun setUp() {
        Dispatchers.setMain(UnconfinedTestDispatcher())
        startKoin {
            modules(module {
                single<NoteRepository> { repository }
                viewModelOf(::NotesListViewModel)
            })
        }
    }

    @AfterTest fun tearDown() {
        stopKoin()
        Dispatchers.resetMain()
    }

    @Test
    fun should_showOneRowPerNote_when_repositoryHasNotes() = runComposeUiTest {
        setContent { AppTheme { NotesListScreen(onAddNote = {}, onOpenNote = {}) } }

        onNodeWithTag(TestTags.noteRow(1)).assertIsDisplayed()
        onNodeWithTag(TestTags.noteRow(2)).assertIsDisplayed()
        onNodeWithTag(TestTags.EMPTY_STATE).assertDoesNotExist()
    }
}
```

Register only what the screen needs. A test that starts the production Koin graph also opens the
real database.

## Time, animations and delays

Idling does not wait for `delay` in an effect. Suppose the list shows the empty state only after a
300 ms grace period, to avoid a flash while notes load:

```kotlin
@Test
fun should_showEmptyState_when_gracePeriodHasPassed() = runComposeUiTest {
    setContent { AppTheme { NotesListContent(state = NotesListUiState(isLoading = false), onAddNote = {}, onOpenNote = {}) } }

    onNodeWithTag(TestTags.EMPTY_STATE).assertDoesNotExist()
    mainClock.advanceTimeBy(300)
    onNodeWithTag(TestTags.EMPTY_STATE).assertIsDisplayed()
}
```

To check a frame in the middle of an animation, stop the clock:

```kotlin
mainClock.autoAdvance = false
onNodeWithTag(TestTags.ADD_NOTE_BUTTON).performClick()
mainClock.advanceTimeByFrame()     // first frame of the transition
// ... assertions on the intermediate state
mainClock.autoAdvance = true
waitForIdle()
```

An indeterminate progress indicator animates forever. With `autoAdvance = true` the test may wait
until the timeout; render a state without it, or stop the clock.

## Font scale and right-to-left without DeviceConfigurationOverride

`DeviceConfigurationOverride.FontScale` and `.LayoutDirection` throw on iOS, desktop and web.
CompositionLocals work everywhere:

```kotlin
@Test
fun should_keepSaveButtonVisible_when_fontScaleIsTwo() = runComposeUiTest {
    setContent {
        val density = LocalDensity.current
        CompositionLocalProvider(
            LocalDensity provides Density(density = density.density, fontScale = 2f),
            LocalLayoutDirection provides LayoutDirection.Rtl,
        ) {
            AppTheme {
                NoteEditorContent(
                    state = NoteEditorUiState(title = "Groceries"),
                    onTitleChange = {}, onBodyChange = {}, onSave = {}, onBack = {},
                )
            }
        }
    }

    onNodeWithTag(TestTags.SAVE_NOTE_BUTTON).assertIsDisplayed()
}
```

This checks layout under a larger font scale. It does not replace a manual check of iOS Dynamic
Type on a simulator.

## Compose resources on web

On web targets, string and image resources load asynchronously. CMP 1.13 adds
`awaitPendingResourceStateLoads()` (`org.jetbrains.compose.resources`, `@ExperimentalResourceApi`).
It waits until pending loads are written to their states, but not for recomposition, so call
`waitForIdle()` afterwards. On Android, iOS and desktop resources load synchronously and the
function returns at once, so the same common test can call it unconditionally.

```kotlin
@OptIn(ExperimentalTestApi::class, ExperimentalResourceApi::class)
@Test
fun should_showEmptyState_when_resourcesHaveLoaded() = runComposeUiTest {
    setContent { AppTheme { NotesListContent(state = NotesListUiState(isLoading = false), onAddNote = {}, onOpenNote = {}) } }

    awaitPendingResourceStateLoads()
    waitForIdle()

    onNodeWithTag(TestTags.EMPTY_STATE).assertIsDisplayed()
}
```
