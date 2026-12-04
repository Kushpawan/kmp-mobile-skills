---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, compose-multiplatform-screen]
---

Battery stats on Android show our app doing work after it goes to the background, and on iOS the
notes screen keeps reacting to state changes while the app is backgrounded. The screen is in
`shared/src/commonMain/kotlin/com/example/app/ui/notes/NotesScreen.kt` and observes its ViewModel's
StateFlow. Make the screen stop collecting when it is not visible, on both platforms. Versions live in
`gradle/libs.versions.toml`.
