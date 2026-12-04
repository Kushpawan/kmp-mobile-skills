---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-koin-di]
---

I moved our profile screen from the Android app into the shared Compose Multiplatform code. Android
still builds, but the iOS compile fails:

```
e: file:///shared/src/commonMain/kotlin/com/example/shared/profile/ProfileScreen.kt:8:17 Unresolved reference 'androidx'.
```

Fix the shared module so the screen still gets its ViewModel from Koin on both platforms. Use the
dependencies we already have or add the right one to the catalog.
