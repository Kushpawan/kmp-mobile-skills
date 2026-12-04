#!/usr/bin/env bash
# Broken starting point: testTags exist, but no ancestor sets testTagsAsResourceId on Android.
set -euo pipefail
A=androidApp/src/main/kotlin/com/example/app
S=shared/src/commonMain/kotlin/com/example/app
mkdir -p $A $S
cat > $A/MainActivity.kt <<'KT'
package com.example.app

import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        enableEdgeToEdge()
        super.onCreate(savedInstanceState)
        setContent {
            App()
        }
    }
}
KT
cat > $S/App.kt <<'KT'
package com.example.app

import androidx.compose.foundation.layout.Column
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.material3.TextField
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.testTag

@Composable
fun App() {
    MaterialTheme {
        var title by remember { mutableStateOf("") }
        Column {
            TextField(title, { title = it }, Modifier.testTag("note_title_field"))
            Button(onClick = {}, modifier = Modifier.testTag("add_note_button")) { Text("Add") }
        }
    }
}
KT
