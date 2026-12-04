---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-maestro-e2e]
---

`maestro test .maestro/` passes on the Android emulator but on the iOS simulator every flow fails at
`launchApp` with "Unable to launch app com.example.app". The iOS bundle id is `com.example.app.ios`
(see `iosApp/Configuration/Config.xcconfig`). I want one set of flows for both platforms, not a copy
per platform. Fix the flows and tell me the exact commands to run them on each platform.
