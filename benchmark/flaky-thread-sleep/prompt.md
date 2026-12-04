---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-flaky-test-triage]
---

`SearchViewModelTest.should_showResults_when_queryEntered` in `shared/src/commonTest` passes on my
Mac but fails on CI about one run in five with `expected:<[milk 1, milk 2]> but was:<[]>`, more often
on the iOS simulator job. Someone already bumped the wait from 350 to 500 ms. Fix it properly so it
can't flake, and don't just raise the wait or add a retry.
