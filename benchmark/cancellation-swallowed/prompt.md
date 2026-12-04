---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-data-layer]
---

In our KMP app, when I open the notes screen and press back before the list has loaded, a "Something
went wrong" snackbar flashes on the previous screen, and the logs show the request finishing and the
result being mapped after the screen is gone. It happens on Android and iOS. The network calls all go
through `safeApiCall` in `shared/src/commonMain`. Please fix the root cause there, without dropping
the error mapping we have for real failures.
