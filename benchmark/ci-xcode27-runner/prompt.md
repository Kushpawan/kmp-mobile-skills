---
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Edit, Write, Skill]
tags: [benchmark, kmp-ci-github-actions]
---

Our GitHub Actions iOS jobs went red right after we bumped Kotlin to 2.5.0 (see
`gradle/libs.versions.toml`). The framework link step on the macOS job fails with an Xcode version
error (the log says the runner selected Xcode 16.4), and the Intel simulator job fails to even
configure. Android is fine. Fix `.github/workflows/ci.yml` so the iOS side builds and tests again.
Keep the `android` and `ios` job names.
