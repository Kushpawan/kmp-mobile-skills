#!/usr/bin/env bash
# Reference fix: the Android-KMP library plugin with an android {} block inside kotlin {}.
set -euo pipefail
sed -i.bak 's/^android-library = .*/android-kotlin-multiplatform-library = { id = "com.android.kotlin.multiplatform.library", version.ref = "agp" }/' gradle/libs.versions.toml
sed -i.bak 's/libs.plugins.android.library/libs.plugins.android.kotlin.multiplatform.library/' build.gradle.kts
rm -f gradle/libs.versions.toml.bak build.gradle.kts.bak
cat > shared/build.gradle.kts <<'KTS'
plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kotlin.multiplatform.library)
}

kotlin {
    android {
        namespace = "com.example.shared"
        compileSdk = 36
        minSdk = 24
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
KTS
