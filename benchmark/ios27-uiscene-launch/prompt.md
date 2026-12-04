---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-crash-triage]
---

Since we switched our CI and laptops to Xcode 27, the iOS app no longer launches: it shows a black
screen and gets killed, no Kotlin exception, nothing useful in the console. The same commit built
with Xcode 26 runs fine on the same iOS 27 device, and we didn't change any code. The iOS host is
the UIKit app in `iosApp/` that shows our shared Compose UI. Fix the host so it launches when built
with Xcode 27.
