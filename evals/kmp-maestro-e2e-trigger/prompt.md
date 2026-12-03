---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our Compose Multiplatform app has no end-to-end tests yet and QA wants a smoke test for "create a note" that runs on both the Android emulator and the iOS simulator from the same YAML file. The screens already have testTags like add_note_button and save_note_button. Problem: the Android package is com.example.app but the iOS bundle id is com.example.app.ios, and on Android the tool can't find any of the tags. Can you set up the .maestro folder and the flow, and tell me how to run it in GitHub Actions?
