#!/usr/bin/env bash
# Starting point: a counter screen with tags, and an older UI test that still uses the v1 entry point.
set -euo pipefail
M=shared/src/commonMain/kotlin/com/example/app/ui
T=shared/src/commonTest/kotlin/com/example/app/ui
mkdir -p gradle $M/counter $M/greeting $T/greeting
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
compose-multiplatform = "1.13.0"

[libraries]
compose-ui-test = { module = "org.jetbrains.compose.ui:ui-test", version.ref = "compose-multiplatform" }
kotlin-test = { module = "org.jetbrains.kotlin:kotlin-test", version.ref = "kotlin" }
TOML
cat > $M/counter/CounterScreen.kt <<'KT'
package com.example.app.ui.counter

import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.material3.Button
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag

object CounterTags {
    const val COUNT = "counter_value"
    const val INCREMENT = "counter_increment"
    const val RESET = "counter_reset"
}

@Composable
fun CounterScreen() {
    var count by remember { mutableIntStateOf(0) }
    Column {
        Text("$count", Modifier.testTag(CounterTags.COUNT))
        Row {
            Button(onClick = { count++ }, Modifier.testTag(CounterTags.INCREMENT)) { Text("+1") }
            Button(onClick = { count = 0 }, Modifier.testTag(CounterTags.RESET)) { Text("Reset") }
        }
    }
}
KT
cat > $M/greeting/Greeting.kt <<'KT'
package com.example.app.ui.greeting

import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag

@Composable
fun Greeting(name: String) {
    Text("Hello, $name", Modifier.testTag("greeting_text"))
}
KT
cat > $T/greeting/GreetingUiTest.kt <<'KT'
package com.example.app.ui.greeting

import androidx.compose.ui.test.ExperimentalTestApi
import androidx.compose.ui.test.assertTextEquals
import androidx.compose.ui.test.onNodeWithTag
import androidx.compose.ui.test.runComposeUiTest
import kotlin.test.Test

@OptIn(ExperimentalTestApi::class)
class GreetingUiTest {
    @Test
    fun should_greetByName_when_shown() = runComposeUiTest {
        setContent { Greeting("Ada") }
        onNodeWithTag("greeting_text").assertTextEquals("Hello, Ada")
    }
}
KT
