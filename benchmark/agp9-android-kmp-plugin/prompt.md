---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-toolchain-upgrade]
---

We just bumped this Kotlin Multiplatform project to Kotlin 2.5.0 and AGP 9.4.1. The build now warns
that `androidTarget()` with `com.android.library` is deprecated and that AGP 9 will stop supporting
it. Move the `:shared` module to the supported Android setup for KMP libraries. Keep the namespace,
compileSdk and minSdk, keep versions in the version catalog, and don't touch the iOS targets.
