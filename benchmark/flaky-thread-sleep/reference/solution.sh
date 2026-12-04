#!/usr/bin/env bash
# Reference fix: inject the test dispatcher and advance virtual time past the debounce.
set -euo pipefail
cat > shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt <<'KT'
package com.example.app.ui.search

import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.ExperimentalCoroutinesApi
import kotlinx.coroutines.test.StandardTestDispatcher
import kotlinx.coroutines.test.advanceTimeBy
import kotlinx.coroutines.test.resetMain
import kotlinx.coroutines.test.runCurrent
import kotlinx.coroutines.test.runTest
import kotlinx.coroutines.test.setMain
import kotlin.test.AfterTest
import kotlin.test.BeforeTest
import kotlin.test.Test
import kotlin.test.assertEquals

@OptIn(ExperimentalCoroutinesApi::class)
class SearchViewModelTest {
    private val dispatcher = StandardTestDispatcher()

    @BeforeTest fun setUp() = Dispatchers.setMain(dispatcher)
    @AfterTest fun tearDown() = Dispatchers.resetMain()

    @Test
    fun should_showResults_when_queryEntered() = runTest(dispatcher) {
        val viewModel = SearchViewModel({ q -> listOf("$q 1", "$q 2") }, searchDispatcher = dispatcher)

        viewModel.onQueryChange("milk")
        advanceTimeBy(301)
        runCurrent()

        assertEquals(listOf("milk 1", "milk 2"), viewModel.state.value.results)
    }
}
KT
