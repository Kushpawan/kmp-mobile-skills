---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-room-database]
---

Gradle sync broke after I moved our database to Room 3. The error is:

```
Could not resolve androidx.room3:room3-runtime:3.0.3.
  No matching variant of androidx.room3:room3-runtime:3.0.3 was found. The consumer was configured
  to find a library for use during 'kotlin-api', with attribute 'org.jetbrains.kotlin.native.target'
  with value 'ios_x64'
```

Please fix `:shared` so it syncs and builds for Android and our iPhones again. We still ship to real
iPhones and run the simulator on Apple silicon Macs.
