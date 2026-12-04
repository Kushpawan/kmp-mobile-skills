#!/usr/bin/env bash
# Broken starting point: :shared still uses com.android.library + androidTarget().
set -euo pipefail
mkdir -p gradle shared/src/commonMain/kotlin/com/example/shared
cat > settings.gradle.kts <<'KTS'
pluginManagement { repositories { google(); mavenCentral(); gradlePluginPortal() } }
dependencyResolutionManagement { repositories { google(); mavenCentral() } }
rootProject.name = "demo"
include(":shared")
KTS
cat > build.gradle.kts <<'KTS'
plugins {
    alias(libs.plugins.kotlin.multiplatform) apply false
    alias(libs.plugins.android.library) apply false
}
KTS
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
agp = "9.4.1"
coroutines = "1.11.0"

[libraries]
kotlinx-coroutines-core = { module = "org.jetbrains.kotlinx:kotlinx-coroutines-core", version.ref = "coroutines" }

[plugins]
kotlin-multiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
android-library = { id = "com.android.library", version.ref = "agp" }
TOML
cat > shared/build.gradle.kts <<'KTS'
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.library)
}

kotlin {
    androidTarget {
        compilerOptions { jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17) }
    }
    iosArm64()
    iosSimulatorArm64()

    sourceSets {
        commonMain.dependencies {
            implementation(libs.kotlinx.coroutines.core)
        }
    }
}

android {
    namespace = "com.example.shared"
    compileSdk = 36
    defaultConfig { minSdk = 24 }
}
KTS
cat > shared/src/commonMain/kotlin/com/example/shared/Greeting.kt <<'KT'
package com.example.shared

class Greeting { fun greet(): String = "Hello" }
KT
