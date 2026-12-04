plugins {
    alias(libs.plugins.kotlin.multiplatform)
    alias(libs.plugins.android.kotlin.multiplatform.library)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
    alias(libs.plugins.androidx.room3)
    alias(libs.plugins.roborazzi)
}

kotlin {
    android {
        namespace = "com.example.app.shared"
        compileSdk {
            version = release(37) { minorApiLevel = 1 }
        }
        minSdk = 24
        withHostTest {
            // Requested by the Roborazzi plugin; harmless without Android screenshot tests.
            isIncludeAndroidResources = true
        }
        // commonTest also runs as instrumented tests (./gradlew :shared:connectedAndroidDeviceTest).
        withDeviceTestBuilder {
            sourceSetTreeName = "test"
        }.configure {
            instrumentationRunner = "androidx.test.runner.AndroidJUnitRunner"
        }
    }

    compilerOptions {
        // Room's generated `actual object AppDatabaseConstructor` is an expect/actual class.
        freeCompilerArgs.add("-Xexpect-actual-classes")
    }

    listOf(iosArm64(), iosSimulatorArm64()).forEach { target ->
        target.binaries.framework {
            baseName = "SharedKit"
            isStatic = true
        }
    }

    sourceSets {
        commonMain.dependencies {
            implementation(libs.compose.runtime)
            implementation(libs.compose.foundation)
            implementation(libs.compose.ui)
            implementation(libs.compose.material3)
            implementation(libs.compose.ui.tooling.preview)
            implementation(libs.androidx.lifecycle.viewmodel)
            implementation(libs.androidx.lifecycle.runtime.compose)
            implementation(libs.androidx.lifecycle.viewmodel.navigation3)
            implementation(libs.androidx.navigation3.ui)
            implementation(libs.androidx.room3.runtime)
            implementation(libs.androidx.sqlite.bundled)
            implementation(libs.koin.core)
            implementation(libs.koin.compose.viewmodel)
            implementation(libs.kotlinx.coroutines.core)
            implementation(libs.kotlinx.serialization.core)
        }
        androidMain.dependencies {
            implementation(libs.koin.android)
        }
        commonTest.dependencies {
            implementation(libs.kotlin.test)
            implementation(libs.kotlinx.coroutines.test)
            implementation(libs.compose.ui.test)
        }
        iosTest.dependencies {
            implementation(libs.roborazzi.compose.ios)
        }
        getByName("androidDeviceTest").dependencies {
            implementation(libs.androidx.compose.ui.test.junit4.android)
            implementation(libs.androidx.compose.ui.test.manifest)
            implementation(libs.androidx.test.runner)
        }
    }
}

// Common Compose UI tests (*UiTest) cannot run as Android host (local) tests
// (kotlinlang.org/docs/multiplatform/compose-test.html). They still compile here and run on
// iOS (:shared:iosSimulatorArm64Test) and on a device (:shared:connectedAndroidDeviceTest).
tasks.withType<Test>().configureEach {
    filter.excludeTestsMatching("*UiTest")
}

// Room 3: one KSP configuration per declared target, never kspCommonMainMetadata.
dependencies {
    add("kspAndroid", libs.androidx.room3.compiler)
    add("kspIosArm64", libs.androidx.room3.compiler)
    add("kspIosSimulatorArm64", libs.androidx.room3.compiler)
}

room3 {
    schemaDirectory("$projectDir/schemas")
}

// iOS screenshot goldens (Roborazzi, experimental on iOS) are committed under shared/screenshots.
roborazzi {
    outputDir.set(layout.projectDirectory.dir("screenshots"))
}
