---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our whole UI is shared Compose Multiplatform and iOS testers keep saying the app looks like an Android app: Material switches, Material alert dialogs, a Material date picker and bottom sheet. I don't want to write SwiftUI screens. Can we keep one composable in commonMain and get the real Cupertino / Liquid Glass controls on iPhone while Android stays Material 3? We also need to let people pick a photo or a PDF from shared code on both platforms.
