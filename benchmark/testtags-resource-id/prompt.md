---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, mobile-accessibility-test-ids]
---

Our Compose Multiplatform screens set `Modifier.testTag("add_note_button")` and friends. QA's Maestro
flow `tapOn: { id: "add_note_button" }` works on the iOS simulator but on the Android emulator it says
the element is not found, and UiAutomator can't see the tags either. Please make the existing tags
findable on Android without changing what iOS sees. The Android entry point is in `androidApp/`.
