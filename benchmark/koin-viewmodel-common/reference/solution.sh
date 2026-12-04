#!/usr/bin/env bash
# Reference fix: the multiplatform koin-compose-viewmodel artifact in commonMain.
set -euo pipefail
sed -i.bak 's#^koin-androidx-compose = .*#koin-compose-viewmodel = { module = "io.insert-koin:koin-compose-viewmodel", version.ref = "koin" }#' gradle/libs.versions.toml
sed -i.bak -e '/implementation(libs.koin.androidx.compose)/d' \
    -e 's#implementation(libs.koin.core)#implementation(libs.koin.core)\n            implementation(libs.koin.compose.viewmodel)#' shared/build.gradle.kts
sed -i.bak 's/import org.koin.androidx.compose.koinViewModel/import org.koin.compose.viewmodel.koinViewModel/' \
    shared/src/commonMain/kotlin/com/example/shared/profile/ProfileScreen.kt
find . -name '*.bak' -delete
