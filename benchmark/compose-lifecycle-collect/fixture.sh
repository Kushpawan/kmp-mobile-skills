#!/usr/bin/env bash
# Broken starting point: a commonMain screen collects ViewModel state with collectAsState().
set -euo pipefail
D=shared/src/commonMain/kotlin/com/example/app/ui/notes
mkdir -p gradle $D
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
compose-multiplatform = "1.13.0"
androidx-lifecycle = "2.11.0"
koin = "4.2.2"

[libraries]
compose-runtime = { module = "org.jetbrains.compose.runtime:runtime", version.ref = "compose-multiplatform" }
compose-material3 = { module = "org.jetbrains.compose.material3:material3", version.ref = "compose-multiplatform" }
androidx-lifecycle-viewmodel = { module = "org.jetbrains.androidx.lifecycle:lifecycle-viewmodel", version.ref = "androidx-lifecycle" }
koin-compose-viewmodel = { module = "io.insert-koin:koin-compose-viewmodel", version.ref = "koin" }
TOML
cat > shared/build.gradle.kts <<'KTS'
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.android.kotlin.multiplatform.library)
}

kotlin {
    android { namespace = "com.example.app.shared"; compileSdk = 37; minSdk = 24 }
    iosArm64()
    iosSimulatorArm64()

    sourceSets {
        commonMain.dependencies {
            implementation(libs.compose.runtime)
            implementation(libs.compose.material3)
            implementation(libs.androidx.lifecycle.viewmodel)
            implementation(libs.koin.compose.viewmodel)
        }
    }
}
KTS
cat > $D/NotesScreen.kt <<'KT'
package com.example.app.ui.notes

import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import org.koin.compose.viewmodel.koinViewModel

@Composable
fun NotesScreen(viewModel: NotesViewModel = koinViewModel()) {
    val state by viewModel.state.collectAsState()
    LazyColumn {
        items(state.titles) { title -> Text(title) }
    }
}
KT
cat > $D/NotesViewModel.kt <<'KT'
package com.example.app.ui.notes

import androidx.lifecycle.ViewModel
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow

data class NotesUiState(val titles: List<String> = emptyList())

class NotesViewModel : ViewModel() {
    private val _state = MutableStateFlow(NotesUiState())
    val state: StateFlow<NotesUiState> = _state
}
KT
