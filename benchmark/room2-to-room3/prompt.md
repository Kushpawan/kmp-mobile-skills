---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-room-database]
---

Our shared module still uses Room 2.8.4 and we want to move it to Room 3 (3.0.3) now that it's
stable. It's already a KMP setup with the bundled SQLite driver and suspend/Flow DAOs, running on
Android, iosArm64 and iosSimulatorArm64. Do the whole upgrade: catalog, plugin, KSP, Gradle config
and the Kotlin sources. Keep the database name, schema version and the schemas folder as they are.
