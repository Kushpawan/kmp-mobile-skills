#!/usr/bin/env bash
# Broken starting point: :shared declares iosX64(), which Room 3 does not publish.
set -euo pipefail
mkdir -p gradle shared/src/commonMain/kotlin/com/example/shared shared/src/iosX64Main/kotlin/com/example/shared
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
agp = "9.4.1"
ksp = "2.3.15"
room3 = "3.0.3"
sqlite = "2.7.1"

[libraries]
androidx-room3-runtime = { module = "androidx.room3:room3-runtime", version.ref = "room3" }
androidx-room3-compiler = { module = "androidx.room3:room3-compiler", version.ref = "room3" }
androidx-sqlite-bundled = { module = "androidx.sqlite:sqlite-bundled", version.ref = "sqlite" }

[plugins]
kotlin-multiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
android-kotlin-multiplatform-library = { id = "com.android.kotlin.multiplatform.library", version.ref = "agp" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
androidx-room3 = { id = "androidx.room3", version.ref = "room3" }
TOML
cat > shared/build.gradle.kts <<'KTS'
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kotlin.multiplatform.library)
    alias(libs.plugins.ksp)
    alias(libs.plugins.androidx.room3)
}

kotlin {
    android {
        namespace = "com.example.shared"
        compileSdk = 36
        minSdk = 24
    }
    iosX64()
    iosArm64()
    iosSimulatorArm64()

    sourceSets {
        commonMain.dependencies {
            implementation(libs.androidx.room3.runtime)
            implementation(libs.androidx.sqlite.bundled)
        }
        val iosX64Main by getting
    }
}

dependencies {
    add("kspAndroid", libs.androidx.room3.compiler)
    add("kspIosX64", libs.androidx.room3.compiler)
    add("kspIosArm64", libs.androidx.room3.compiler)
    add("kspIosSimulatorArm64", libs.androidx.room3.compiler)
}

room3 {
    schemaDirectory("$projectDir/schemas")
}
KTS
cat > shared/src/iosX64Main/kotlin/com/example/shared/Arch.kt <<'KT'
package com.example.shared

internal val archName: String = "x86_64"
KT
