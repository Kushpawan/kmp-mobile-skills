---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-testing-patterns]
---

`SearchViewModelTest` in `shared/src/commonTest` fails on `:shared:testAndroidHostTest` and
`:shared:iosSimulatorArm64Test` with "Module with the Main dispatcher is missing", and when it does
get further it hangs on the debounce. Fix the test so it runs the same on the JVM and on iOS, fast and
deterministic. Don't change the ViewModel.
