---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-swiftui-interop]
---

We use Swift export for our iOS app (no Objective-C framework). After upgrading to Kotlin 2.5.0,
Gradle says the `swiftExport { }` block in `shared/build.gradle.kts` is deprecated and points to a
new DSL. Move us to the Kotlin 2.5 way of configuring it. Swift code must keep doing
`import Shared` and keep seeing our `com.example.app` declarations at the top level.
