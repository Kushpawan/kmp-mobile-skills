---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-crash-triage]
---

Our Compose Multiplatform iOS app crashes a second or two after the first screen shows, but only on
some iPhones (the 17 Pro crashes, an older iPhone SE doesn't). It looks random: sometimes while
typing, sometimes while tapping. I saved the crash report to `crash.txt`. We already set the frame
rate key in the Xcode build settings, so I don't think it's that. Find the cause and fix it in the
iOS project.
