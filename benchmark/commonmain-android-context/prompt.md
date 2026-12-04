---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-expect-actual]
---

`./gradlew :shared:compileKotlinIosSimulatorArm64` fails with:

```
e: file:///shared/src/commonMain/kotlin/com/example/shared/cache/CacheDir.kt:3:8 Unresolved reference 'android'.
```

A teammate added `CacheDir.kt` so the image cache knows where to write, and it works on Android.
Make it work on iOS too without breaking Android. On iOS the cache should live in the app's caches
directory. `ImageCache` should keep calling it the same way.
