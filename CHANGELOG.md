# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/): a new skill is a minor release, a fix to an existing
skill is a patch release, and renaming or removing a skill is a major release.

## [Unreleased]

## [0.3.1] - 2026-12-29

Fixes for what the December benchmark showed: three skills that never loaded, two cases that failed with
and without the pack, and long skills that gave no measurable lift.

### Fixed

- `kmp-data-layer`, `kmp-gradle-version-catalog` and `kmp-toolchain-upgrade`: rewrote the descriptions around
  what a developer reports (an error after leaving the screen, versions hardcoded in `build.gradle.kts`,
  an `androidTarget()` deprecation warning), so the skills load for those requests.
- `compose-multiplatform-ui-testing`: on Compose Multiplatform 1.11 and later, every new test file uses the v2
  `runComposeUiTest`, even when older tests in the module still use v1. The old advice was to follow the
  project, which kept new tests on the deprecated API.
- `kmp-gradle-version-catalog`: added steps to move hardcoded versions into the catalog without changing them.
- `kmp-toolchain-upgrade`: added short steps to move one library module off `androidTarget()` for projects
  without the JetBrains migration skill.

### Changed

- Shortened 14 benchmarked skills that showed no lift, by 13% (36,137 to 31,413 words). Removed ordinary Kotlin,
  Compose and Koin code, and rows that repeated a rule stated earlier in the same skill. Version facts, project
  checks and safety rules stay.
- Benchmark: two graders rejected correct fixes and were corrected. `token-in-userdefaults` failed any mention of
  `NSUserDefaults`, including reading and deleting the old token; `cancellation-swallowed` failed a comment
  before `throw`. `agp9-android-kmp-plugin` is now assigned to `kmp-toolchain-upgrade`. Scores for these cases
  cannot be compared directly with December.

### Benchmark results

19 cases, 3 runs per arm, Claude Code 2.1.304, 29 December 2026. December figures are from 12 December.

| | 12 December | 29 December |
|---|---|---|
| Mean score with the pack | 0.94 | 0.97 |
| Mean score without it | 0.88 | 0.91 |
| Runs where the expected skill loaded | 44 of 57 | 54 of 57 |
| Cost of the runs with / without the pack | $15.05 / $6.66 | $15.90 / $6.50 |

- The pack beats no pack in 3 of 19 cases, up from 2: `swift-export-dsl` (1.00 against 0.20),
  `compose-ui-test-v2` (1.00 against 0.33) and `ci-xcode27-runner` (1.00 against 0.75).
- The gap between the arms did not grow (0.06 both times). Part of the rise in both arms comes from the
  corrected graders. The three skills that now load did not raise a score: the model already solves those cases.
- Shorter skills did not make runs cheaper.
- `ios-x64-room3` fell from 1.00 to 0.89: `iosX64` was still in the build file in one of three runs. It did not
  happen again in two more runs, and the cause is not known.
- `token-in-userdefaults` scored 0.56 with a shortened `kmp-secure-storage`: two of three runs had no Keychain
  code in the expected file. Three more runs with the same text passed, so the cause is not proven. The
  shortening was undone, and this release ships the full text, which passed 3 of 3. The 0.97 mean includes the 0.56.

## [0.3.0] - 2026-12-29

One new skill, and fixes found when a downstream project reviewed 0.2.1.

### Added

- `compose-multiplatform-calf`: native-looking iOS controls, bars and dialogs from shared Compose code
  with Calf, plus its file, camera, share, WebView and permission APIs. Includes a table that matches
  the Calf version to the project's Compose version, and marks the APIs that exist only in 1.0.0.

### Fixed

- `kmp-toolchain-upgrade`: `toolchain_report.py --fail-on` passed when it found no version catalog, so
  nothing had been checked. It now exits 2 when no Kotlin version is found and names `--catalog`. It also
  finds targets declared with a block (`iosX64 { }`), knows the Kotlin limit of SKIE 0.10.11 to 0.10.14,
  and reports `androidTarget` under AGP 9 as a warning, not a blocker, when `gradle.properties` sets both
  `android.builtInKotlin=false` and `android.newDsl=false`.
- `mobile-security-review`: restored 48 search words that 0.2.0 dropped from the lens table, such as
  `navDeepLink`, `WKNavigationDelegate` and `FileProtectionType.none`. The WKWebView allowlist advice now
  covers `about:blank`, subframes and new windows.
- `kmp-secure-storage`: the restore-credential cleaner clears both credential states even when one call fails.
- `kmp-dependency-security`: the dependency submission example no longer runs pull request code with
  `contents: write`. Adds advice to pin actions by commit SHA and images by digest.
- `kmp-koin-di`: installing the Koin team's skills now needs the user's OK and a pinned release.
- `kmp-maestro-e2e`: ask before uploading an app to Maestro Cloud, and use test data because CI artifacts
  hold screenshots and logs.

## [0.2.1] - 2026-12-27

Corrections only: advice that was wrong or out of date by 27 December 2026. No new skills.

### Fixed

- `kmp-toolchain-upgrade`: `toolchain_report.py` no longer reports SKIE as a blocker on Kotlin 2.5.0
  when the project uses SKIE 0.10.17, and knows KMP-NativeCoroutines 1.0.8. A version that is missing
  from its table is reported as unknown, never as blocked. The Koin Compiler Plugin 1.2.4 and older is
  now a blocker on Kotlin 2.5.0. Adds AGP 9.6 (Gradle 9.9.3) and removes the "late 2026" date for AGP 10,
  which has no date.
- `kmp-koin-di`: said a newer Kotlin "only warns". On Kotlin 2.5.0 the Koin Compiler Plugin needs
  1.3.0-Beta1 or later; older versions crash the compiler on a `@Module` class.
- `kmp-swiftui-interop`: said no SKIE release supports Kotlin 2.5.0. SKIE 0.10.17 and
  KMP-NativeCoroutines 1.0.8 do. Full migrations to Swift export now go to the JetBrains skill.
- `mobile-release`: said Apple's next SDK minimum was not announced. From April 2027, uploads need the
  iOS 27 SDK and an iOS 15 deployment target, and apps built with the iOS 27.1 SDK or later need iPhone
  Duo screenshots. Adds the Google Play memory, bitmap and DEX thresholds (15 February 2027) and the
  Zero-Tap Sign-In rule (April 2027).
- `kmp-secure-storage`: covers sign-in restore on a new Android device, and clearing the restore
  credential on logout.
- `mobile-performance-fix`: `android profiler leakcanary` exists now. Adds the Google Play memory and
  bitmap limits.
- `mobile-performance-fix` and `kmp-crash-triage`: memory-limiter kills report `REASON_MEMORY_LIMITER`
  from API 37.2, and `REASON_OTHER` before it.
- `kmp-build-failure-triage`: adds the Koin Compiler Plugin crash on Kotlin 2.5.0; corrects the SKIE and
  AGP 10 entries. `kmp-module-health`: corrects the AGP 10 entry.
- `compose-multiplatform-screen` and `figma-to-mobile-ui`: no longer suggest the deprecated
  `android studio render-compose-preview`.
- `kmp-crash-triage`: Axiom's `xcsym` tool is now `axsym`; fixes the name and the dead link.
- `kmp-ci-github-actions`: `kmp-dependency-security` is no longer described as planned; Xcode 27.3 is on
  the `xcode-27` image.
- `docs/companions.json` and `docs/using-with-other-skill-packs.md`: updated for the new Google and
  JetBrains skills.

## [0.2.0] - 2026-12-04

### Added

- `kmp-toolchain-upgrade`: plans Kotlin, Compose Multiplatform, AGP, Gradle, JDK, KSP and Xcode
  upgrades in a safe order, with a dated compatibility matrix and a read-only
  `toolchain_report.py` that lists current pins and blockers.
- `kmp-dependency-security`: Gradle dependency verification and locking, OSV-Scanner, CycloneDX and
  SwiftPM SBOMs, Dependabot with dependency submission, and gitleaks for Kotlin Multiplatform apps.
- `compose-multiplatform-ui-testing`: Compose Multiplatform UI tests from `commonTest` with the v2
  `runComposeUiTest`, run on the iOS simulator and as Android device tests.
- `kmp-screenshot-testing`: Roborazzi screenshot tests for Android and iOS, golden management and
  CI, with Compose Preview Screenshot Testing, Paparazzi and swift-snapshot-testing as alternatives.
- `kmp-maestro-e2e`: one Maestro flow for Android and iOS through shared `testTag` ids, the Maestro
  MCP server, and CI jobs.
- `samples/notes`: a small Kotlin 2.5 / Compose Multiplatform 1.13 / AGP 9.4 notes app (Room 3,
  Navigation 3, Koin) with unit, UI, screenshot and Maestro tests, used to check the skills.
- `benchmark/`: KMP fix-it cases for `claude plugin eval` that compare the agent with and without
  the plugin. `scripts/check_benchmark.py` proves each case fails on its broken fixture and passes
  on a reference fix (run in CI), and `scripts/benchmark_report.py` adds per-case and per-skill
  standard deviation to the results. A manual **Benchmark** workflow runs the suite under a cost cap.
- `scripts/check_links.py` and a weekly **Links** workflow: fail when a companion pack is archived,
  renamed or deleted, or a linked page returns 404.
- `docs/companions.json`: the packs this repo links to, rendered into the README "Works well with"
  table by `sync_manifests.py`. Adds the official Koin skills.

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
- `kmp-feature-module` and `android-to-kmp-migration`: default to the AGP 9 layout, with shared
  code on `com.android.kotlin.multiplatform.library` and an `androidApp` entry module.
  `androidTarget()` with `com.android.library` is legacy (deprecated in Kotlin 2.5).
- `kmp-gradle-version-catalog`: catalog entries for Room 3, the Koin Compiler Plugin and the
  Android-KMP plugin, and an Xcode check whenever Kotlin is bumped. The version matrix moved to
  `kmp-toolchain-upgrade`.
- `kmp-build-failure-triage`: errors from AGP 9 and 10, Kotlin 2.5's removed targets and
  Kotlin/Xcode mismatches.
- `kmp-build-check`: Kotlin-to-Xcode pairs, JDK 17, a UIScene check and optional Android CLI and
  Xcode MCP smoke steps. `run_checks.py` no longer proposes `iosX64` tasks.
- `kmp-ci-github-actions`: the Intel `iosX64` job is gone; iOS jobs use the `xcode-27` runner with
  JDK 17.
- `kmp-xcframework-distribution`: SwiftPM import, Swift export packages and privacy manifests.
- `mobile-release`: a dated `references/store-requirements.md` for Google Play and the App Store.
- `mobile-security-review`: findings use MASVS 2.1, MASWE 1.0 and MASTG v2 IDs. Adds Android 16
  and 17 checks and an AI-features section, splits the fix patterns into Android, iOS and shared
  files, and moves dependency scanning to `kmp-dependency-security`.
- `kmp-secure-storage`: one master key instead of a key per record, because Android 17 caps
  Keystore keys per app.
- `mobile-performance-fix`: Android Performance Analyzer, recomposition tracing, the wake-lock
  vital, Kotlin/Native binary options and Instruments 26, with tooling split into Android and iOS
  references.
- `kmp-crash-triage`: Android 17 memory-limiter kills, target-37 crash signatures and the iOS 27
  launch failure without UIScene.
- Compose skills: Navigation 3 for new graphs, `TextFieldState` text fields, iOS Dynamic Type,
  edge-to-edge and resizable iPhone windows.
- `kmp-data-layer` and `kmp-api-endpoint`: Ktor 3.6, kotlinx.serialization 1.13 and coroutines 1.11
  notes, Room 3 as the offline cache, and Android 17 SMS one-time-code delays.
- `kmp-expect-actual`, `mobile-platform-parity`, `kmp-module-health`: SwiftPM import, context
  parameters, iOS 27 parity rows, and an AGP 10 and Kotlin 2.5 readiness scan (`module_scan.py`).
- `kmp-code-review`, `kotlin-reviewer`, `swift-reviewer`: flags for legacy Android targets, Koin
  `verify()` beside the compiler plugin, Material 2, screen-based iOS layout and missing UIScene;
  MASWE and MASTG fields in findings.
- Descriptions of skills next to an official Google skill now say which one to use for
  Android-only work.
- `mobile-accessibility-test-ids`: the `testTag` contract per tool (`testTagsAsResourceId` on
  Android, `accessibilityIdentifier` on iOS), checking ids with inspectors, iOS accessibility audits
  and an Accessibility Nutrition Labels checklist. Replaces the planned Appium locator skill.
- `kmp-testing-patterns`, `kmp-flaky-test-triage`, `kmp-test-coverage-backfill`: hand UI tests to
  the new testing skills, Mokkery matched to the Kotlin version, Swift Testing interop, and new
  flake classes for v2 UI tests, Maestro waits and screenshot noise.
- `figma-to-mobile-ui`, `kmp-dev-machine-cleanup`, `mobile-bug-fix`, `mobile-feature-implement`,
  `mobile-feature-plan`: small updates for the testing pack, Android CLI and iOS 27.
- `INSTALL.md`: checked against each vendor's documentation in December 2026. New sections for
  Android Studio (Quail folders and Bring Your Own Agent), Xcode 27 (agent config folders, plug-ins,
  `xcrun mcpbridge`, exporting Xcode's skills), JetBrains Junie and GitHub Copilot with `gh skill`.
  Fixes the Claude Code team setup and update commands.

### Fixed

- Links to the official Koin skills point at their current `plugin/skills/` paths.

## [0.1.0] - 2026-10-22

### Added

- First public set of Kotlin Multiplatform skills for Android and iOS, covering project and module
  setup, Compose Multiplatform UI, data layer, SwiftUI interop and XCFramework distribution, testing,
  crash / flaky-test / build-failure / performance triage, code, parity and security review, feature
  planning, CI, release, and Android-to-KMP migration.
- `kotlin-reviewer` and `swift-reviewer` subagents for Claude Code.
- Install manifests for Claude Code, Codex, Cursor, Gemini CLI, GitHub Copilot and VS Code.
- Trigger evals for every skill, plus validation, manifest-sync and test scripts with CI.
