---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our notes app shares its Compose Multiplatform UI in the :shared module (AGP 9 with the Android KMP library plugin). Last release a theme change broke the dark-mode notes list and the editor at large font sizes, and nobody noticed until users complained. I want golden-image tests for the notes list, the empty state and the note editor, in light and dark and at 1.5x font scale, on Android and ideally on iOS too. Our CI runs on Linux but most of us develop on Macs. How should I set this up, and where should the reference images live?
