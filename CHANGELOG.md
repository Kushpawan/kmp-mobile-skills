# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/): a new skill is a minor release, a fix to an existing
skill is a patch release, and renaming or removing a skill is a major release.

## [Unreleased]

### Changed

- `kmp-swiftui-interop`: rewritten for Kotlin 2.5.0, where Swift export is Beta under the new
  `export { swift { } }` DSL (iOS 18+, never linked with an Objective-C framework in one target).
  Adds Xcode 27 default MainActor isolation, the iOS 27 SDK UIScene requirement, and Compose
  Multiplatform 1.13 `ComposeUIViewConfiguration`. The bridging comparison moved to
  `references/bridging-options.md`.
- `kmp-koin-di`: rewritten for Koin 4.2 with the Koin Compiler Plugin, which checks the graph at
  compile time. `verify()` tests are kept only for projects without the plugin. Koin API detail now
  links to the official Koin skills.
- `kmp-room-database`: Room 3 (`androidx.room3`) is the default for new code, with a migration guide
  from Room 2.8 in `references/migrating-from-room2.md`. Room 3 publishes no `iosX64` artifacts.

## [0.1.0] - 2026-10-22

### Added

- First public set of Kotlin Multiplatform skills for Android and iOS, covering project and module
  setup, Compose Multiplatform UI, data layer, SwiftUI interop and XCFramework distribution, testing,
  crash / flaky-test / build-failure / performance triage, code, parity and security review, feature
  planning, CI, release, and Android-to-KMP migration.
- `kotlin-reviewer` and `swift-reviewer` subagents for Claude Code.
- Install manifests for Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and VS Code.
- Trigger evals for every skill, plus validation, manifest-sync and test scripts with CI.
