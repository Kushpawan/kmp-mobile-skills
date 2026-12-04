#!/usr/bin/env bash
# Broken starting point: the test waits real time for a debounce that runs on Dispatchers.Default.
set -euo pipefail
M=shared/src/commonMain/kotlin/com/example/app/ui/search
T=shared/src/commonTest/kotlin/com/example/app/ui/search
mkdir -p $M $T
cat > $M/SearchViewModel.kt <<'KT'
package com.example.app.ui.search

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.CoroutineDispatcher
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.debounce
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class SearchUiState(val query: String = "", val results: List<String> = emptyList())

fun interface NotesSearch { suspend fun search(query: String): List<String> }

@OptIn(FlowPreview::class)
class SearchViewModel(
    private val notes: NotesSearch,
    private val searchDispatcher: CoroutineDispatcher = Dispatchers.Default,
) : ViewModel() {
    private val _state = MutableStateFlow(SearchUiState())
    val state: StateFlow<SearchUiState> = _state
    private val queries = MutableStateFlow("")

    init {
        viewModelScope.launch(searchDispatcher) {
            queries.debounce(300).collect { q ->
                val results = notes.search(q)
                _state.update { it.copy(results = results) }
            }
        }
    }

    fun onQueryChange(query: String) {
        _state.update { it.copy(query = query) }
        queries.value = query
    }
}
KT
cat > $T/SearchViewModelTest.kt <<'KT'
package com.example.app.ui.search

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.delay
import kotlinx.coroutines.test.UnconfinedTestDispatcher
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import kotlinx.coroutines.withContext
import kotlin.test.AfterTest
import kotlin.test.BeforeTest
import kotlin.test.Test
import kotlin.test.assertEquals

@OptIn(ExperimentalCoroutinesApi::class)
class SearchViewModelTest {
    @BeforeTest fun setUp() = Dispatchers.setMain(UnconfinedTestDispatcher())
    @AfterTest fun tearDown() = Dispatchers.resetMain()

    @Test
    fun should_showResults_when_queryEntered() = runTest {
        val viewModel = SearchViewModel({ q -> listOf("$q 1", "$q 2") })

        viewModel.onQueryChange("milk")
        // wait for the 300 ms debounce (was 350, flaky on CI)
        withContext(Dispatchers.Default) { delay(500) }

        assertEquals(listOf("milk 1", "milk 2"), viewModel.state.value.results)
    }
}
KT
