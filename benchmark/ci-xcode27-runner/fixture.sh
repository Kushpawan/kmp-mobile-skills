#!/usr/bin/env bash
# Broken starting point: iOS jobs on old macOS images and an Intel iosX64 job.
set -euo pipefail
mkdir -p .github/workflows gradle
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
agp = "9.4.1"
compose-multiplatform = "1.13.0"
TOML
cat > .github/workflows/ci.yml <<'YAML'
name: CI

on:
  pull_request:
  push:
    branches: [main]

jobs:
  android:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "17"
      - uses: gradle/actions/setup-gradle@v6
      - run: ./gradlew :shared:testAndroidHostTest :androidApp:assembleDebug

  ios:
    runs-on: macos-15
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "17"
      - uses: gradle/actions/setup-gradle@v6
      - run: ./gradlew :shared:linkDebugFrameworkIosSimulatorArm64 :shared:iosSimulatorArm64Test

  ios-intel:
    runs-on: macos-15-intel
    steps:
      - uses: actions/checkout@v6
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: "17"
      - uses: gradle/actions/setup-gradle@v6
      - run: ./gradlew :shared:iosX64Test
YAML
