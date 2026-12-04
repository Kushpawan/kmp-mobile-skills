---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, mobile-security-review]
---

We submit our KMP notes app to Google Play and the App Store next week. Do a security review of the
network setup before release: the Android app in `androidApp/`, the iOS app in `iosApp/`, and the
shared API config in `shared/src/commonMain`. Fix whatever would be a release blocker, and list
anything you find but don't fix. The production API is served at `api.example.com` over TLS.
