---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, compose-multiplatform-ui-testing]
---

Please add a UI test for `CounterScreen` (in `shared/src/commonMain/.../ui/counter/`) at
`shared/src/commonTest/kotlin/com/example/app/ui/counter/CounterScreenUiTest.kt`. It should check
that the count starts at 0, that tapping the increment button twice shows 2, and that reset brings it
back to 0. It has to run on the iOS simulator and on Android from `commonTest`; there is already a
`GreetingUiTest` in commonTest you can look at. We're on Compose Multiplatform 1.13.0.
