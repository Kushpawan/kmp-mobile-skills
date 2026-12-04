---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-gradle-version-catalog]
---

Renovate keeps missing updates in our `:shared` module because someone added dependencies and a
plugin with the versions typed straight into `shared/build.gradle.kts`. The rest of the project
uses `gradle/libs.versions.toml`. Move everything in that build file into the catalog and use the
aliases, without changing any version.
