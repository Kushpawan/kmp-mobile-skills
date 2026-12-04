#!/usr/bin/env bash
# Reference fix: collectAsStateWithLifecycle from the multiplatform lifecycle-runtime-compose artifact.
set -euo pipefail
F=shared/src/commonMain/kotlin/com/example/app/ui/notes/NotesScreen.kt
sed -i.bak 's/^import androidx.compose.runtime.collectAsState$//' $F
sed -i.bak 's/^import androidx.compose.runtime.getValue$/import androidx.compose.runtime.getValue\
import androidx.lifecycle.compose.collectAsStateWithLifecycle/' $F
sed -i.bak 's/collectAsState()/collectAsStateWithLifecycle()/' $F
sed -i.bak 's/^koin-compose-viewmodel = /androidx-lifecycle-runtime-compose = { module = "org.jetbrains.androidx.lifecycle:lifecycle-runtime-compose", version.ref = "androidx-lifecycle" }\
koin-compose-viewmodel = /' gradle/libs.versions.toml
sed -i.bak 's/^            implementation(libs.koin.compose.viewmodel)$/            implementation(libs.koin.compose.viewmodel)\
            implementation(libs.androidx.lifecycle.runtime.compose)/' shared/build.gradle.kts
rm -f $F.bak gradle/libs.versions.toml.bak shared/build.gradle.kts.bak
