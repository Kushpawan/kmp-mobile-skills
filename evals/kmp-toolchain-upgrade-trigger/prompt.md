---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Kotlin 2.5.0 and Compose Multiplatform 1.13 both came out this week and I'd like to get our app onto them. We're on Kotlin 2.4.10, CMP 1.10, AGP 9.1 and compileSdk 36, the shared module still has iosX64() and uses SKIE for the Swift side, and our GitHub Actions iOS job runs on macos-latest. I tried bumping everything at once in libs.versions.toml and got a wall of errors. What should I upgrade first, and what's blocking what?
