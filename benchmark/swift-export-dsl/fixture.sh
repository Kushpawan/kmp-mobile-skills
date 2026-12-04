#!/usr/bin/env bash
# Broken starting point: the pre-2.5 swiftExport {} block.
set -euo pipefail
mkdir -p gradle shared
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"

[plugins]
kotlin-multiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
TOML
cat > shared/build.gradle.kts <<'KTS'
import org.jetbrains.kotlin.gradle.swiftexport.ExperimentalSwiftExportDsl

plugins {
    alias(libs.plugins.kotlin.multiplatform)
}

kotlin {
    iosArm64()
    iosSimulatorArm64()

    @OptIn(ExperimentalSwiftExportDsl::class)
    swiftExport {
        moduleName = "Shared"
        flattenPackage = "com.example.app"
    }

    sourceSets {
        commonMain.dependencies { }
    }
}
KTS
