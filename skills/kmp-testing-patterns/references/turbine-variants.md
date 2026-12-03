# Worked example, part 3: the same assertions with Turbine

[Turbine](https://github.com/cashapp/turbine) collects a flow and lets you await each item. It times
out (3 s of wall-clock time by default) instead of hanging. Use it only when the project already
depends on it; 1.2.1 is the current release (Maven Central, December 2026). These tests reuse the
setup of the worked-example test class: `createViewModel()`, `notesRepository`, and `setMain` /
`resetMain`.

```kotlin
// version catalog: turbine = { module = "app.cash.turbine:turbine", version.ref = "turbine" }
// commonTest.dependencies { implementation(libs.turbine) }
import app.cash.turbine.test
import app.cash.turbine.turbineScope

@Test
fun should_emitLoadingThenNotes_when_refreshed() = runTest {
    notesRepository.notes = listOf(note("1"))
    val viewModel = createViewModel()

    viewModel.state.test {
        assertEquals(NotesUiState(), awaitItem())
        viewModel.onAction(NotesAction.Refresh)
        assertEquals(NotesUiState(isLoading = true), awaitItem())
        assertEquals(NotesUiState(notes = listOf(note("1"))), awaitItem())
    }
}

@Test
fun should_emitMessage_when_deleteFails_turbine() = runTest {
    notesRepository.deleteSucceeds = false
    val viewModel = createViewModel()

    turbineScope {
        val effects = viewModel.effects.testIn(backgroundScope)   // subscribed before the action
        viewModel.onAction(NotesAction.Delete(id = "1"))
        assertEquals(NotesEffect.ShowMessage("Could not delete the note"), effects.awaitItem())
        effects.cancelAndIgnoreRemainingEvents()
    }
    assertEquals(NotesUiState(), viewModel.state.value)
}
```

`test {}` fails the test if events are left unconsumed at the end. Call
`cancelAndIgnoreRemainingEvents()` only when the leftovers really do not matter.
