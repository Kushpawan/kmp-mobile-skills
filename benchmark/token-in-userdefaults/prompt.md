---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-secure-storage]
---

A pentest report says our iOS app stores the refresh token in plain text: they found it in the app's
preferences plist from an unencrypted backup. Android already uses encrypted storage. The token store
is an `expect class TokenStore` in `shared/src/commonMain`, with the iOS `actual` in
`shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt`. Fix the iOS side so the token is
stored securely and never leaves the device; keep the common API the same. Background refresh must
still be able to read it while the phone is locked.
