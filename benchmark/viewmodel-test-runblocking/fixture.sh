#!/usr/bin/env bash
# Broken starting point: a commonTest ViewModel test with runBlocking and no test Main dispatcher.
set -euo pipefail
mkdir -p shared/src/commonMain/kotlin/com/example/app/ui/search shared/src/commonTest/kotlin/com/example/app/ui/search
cat > shared/src/commonMain/kotlin/com/example/app/ui/search/SearchViewModel.kt <<'KT'
package com.example.app.ui.search

import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import kotlinx.coroutines.FlowPreview
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.debounce
import kotlinx.coroutines.flow.update
import kotlinx.coroutines.launch

data class SearchUiState(val query: String = "", val results: List<String> = emptyList())

fun interface NotesSearch { suspend fun search(query: String): List<String> }

@OptIn(FlowPreview::class)
class SearchViewModel(private val notes: NotesSearch) : ViewModel() {
    private val _state = MutableStateFlow(SearchUiState())
    val state: StateFlow<SearchUiState> = _state
    private val queries = MutableStateFlow("")

    init {
        viewModelScope.launch {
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
cat > shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt <<'KT'
package com.example.app.ui.search

import kotlinx.coroutines.delay
import kotlinx.coroutines.runBlocking
import kotlin.test.Test
import kotlin.test.assertEquals

class SearchViewModelTest {

    @Test
    fun should_showResults_when_queryEntered() = runBlocking {
        val viewModel = SearchViewModel { q -> listOf("$q 1", "$q 2") }

        viewModel.onQueryChange("milk")
        delay(400)

        assertEquals(listOf("milk 1", "milk 2"), viewModel.state.value.results)
    }
}
KT
