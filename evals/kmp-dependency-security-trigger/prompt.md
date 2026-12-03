---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our enterprise customer wants an SBOM and proof that we scan our dependencies before they sign. The repo is a KMP app: Gradle with libs.versions.toml for Android and the shared module, and the iOS app pulls a few Swift packages through the Xcode project. We have no lockfiles, Dependabot only ever opens version bumps for the Gradle side and never shows security alerts, and someone thinks an old Firebase server key was committed last year. Can you work out what we're missing and set it up properly?
