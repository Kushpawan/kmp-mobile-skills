#!/usr/bin/env bash
# Reference fix: a new commonTest UI test on the v2 runComposeUiTest entry point.
set -euo pipefail
mkdir -p shared/src/commonTest/kotlin/com/example/app/ui/counter
cat > shared/src/commonTest/kotlin/com/example/app/ui/counter/CounterScreenUiTest.kt <<'KT'
package com.example.app.ui.counter

import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.performClick
import androidx.compose.ui.test.v2.runComposeUiTest
import kotlin.test.Test

@OptIn(ExperimentalTestApi::class)
class CounterScreenUiTest {
    @Test
    fun should_countTaps_and_reset() = runComposeUiTest {
        setContent { CounterScreen() }

        onNodeWithTag(CounterTags.COUNT).assertTextEquals("0")
        onNodeWithTag(CounterTags.INCREMENT).performClick()
        onNodeWithTag(CounterTags.INCREMENT).performClick()
        onNodeWithTag(CounterTags.COUNT).assertTextEquals("2")
        onNodeWithTag(CounterTags.RESET).performClick()
        onNodeWithTag(CounterTags.COUNT).assertTextEquals("0")
    }
}
KT
