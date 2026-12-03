# iOS host tests: XCTest and Swift Testing over the Kotlin framework

- [What belongs in Swift tests](#what-belongs-in-swift-tests)
- [Read the target first](#read-the-target-first)
- [Swift 6.4: XCTest and Swift Testing in one target (ST-0021)](#swift-64-xctest-and-swift-testing-in-one-target-st-0021)
- [Running them](#running-them)
- [Swift-side skills to link](#swift-side-skills-to-link)

As of Swift 6.4 (September 2026, shipped with Xcode 27).

## What belongs in Swift tests

Shared logic is tested once, in `commonTest`, and runs on the iOS simulator through
`iosSimulatorArm64Test`. Do not port those tests to Swift. The iOS host app's test target covers only
the code that exists on the Swift side:

- Swift wrappers and adapters around the Kotlin framework (a SwiftUI `ObservableObject` or
  `@Observable` model that collects a Kotlin flow, a Swift facade over a Kotlin repository);
- startup glue, such as the Swift call that starts Koin or another DI container;
- mapping between Kotlin types and Swift types that the app owns.

## Read the target first

1. Find the test target: `iosApp/iosAppTests` or a target named `*Tests` in the Xcode project, or a
   `.testTarget` in a `Package.swift`.
2. Find the framework the tests use: `import XCTest` with `XCTestCase` subclasses, or `import Testing`
   with `@Test` functions and `#expect`. Many targets now mix both.
3. Write new tests in the framework the target already uses. Do not migrate a target as a side effect
   of adding one test.

## Swift 6.4: XCTest and Swift Testing in one target (ST-0021)

Swift 6.4 implements [ST-0021](https://github.com/swiftlang/swift-evolution/blob/main/proposals/testing/0021-targeted-interoperability-swift-testing-and-xctest.md),
targeted interoperability between the two frameworks:

- `#expect`, `#require` and `Issue.record()` inside an `XCTestCase` now fail the XCTest test. Before
  6.4 a failing `#expect` there was silently ignored.
- `XCTAssert…` / `XCTFail` inside a Swift Testing `@Test` now reports the failure, plus a runtime
  warning that suggests the Swift Testing primitive. Before 6.4 such a failure was a silent false
  negative.
- Traits have no XCTest equivalent, so they do not interoperate.

The behaviour depends on the interop mode, set with the `SWIFT_TESTING_XCTEST_INTEROP_MODE`
environment variable:

| Mode | Value | XCTest assertion failing inside `@Test` |
|---|---|---|
| None | `none` | ignored (the pre-6.4 behaviour) |
| Limited | `limited` | runtime warning only |
| Complete | `complete` (also an empty or invalid value) | test failure plus a warning |
| Strict | `strict` | `fatalError`: no XCTest API allowed in Swift Testing |

The proposal makes `complete` the default for new projects and `limited` for existing ones. For a
Swift package, `swift-tools-version` decides; other projects follow the installed toolchain. Check the
proposal before you rely on a default in an Xcode project.

What this means for a KMP host app:

- After moving to Xcode 27, old tests that "passed" may start failing. Those failures were real and
  were hidden before. Fix them; use `limited` only as a short-term bridge.
- A target can migrate one test at a time: replace `XCTAssertEqual` with `#expect` inside existing
  `XCTestCase` classes first, then move classes to `@Test` functions.
- Once a target is fully migrated, `strict` in CI stops XCTest calls from creeping back.

## Running them

The host app's tests run through Xcode, not Gradle. The Xcode build phase builds the Kotlin framework
first, so a stale framework is a common cause of "test sees old Kotlin behaviour".

```bash
xcrun simctl list devices available                     # pick an installed simulator
xcodebuild test -project iosApp/iosApp.xcodeproj -scheme iosApp \
  -destination 'platform=iOS Simulator,name=<an installed iPhone simulator>'
```

Use the scheme and project (or `-workspace`) that the repo already uses. A Swift package target runs
with `swift test`.

## Swift-side skills to link

These are MIT-licensed Swift skills. Link them for pure-Swift testing questions; do not copy them.

- [AvdLee/Swift-Testing-Agent-Skill](https://github.com/AvdLee/Swift-Testing-Agent-Skill): Swift
  Testing, and migrating from XCTest.
- [twostraws/Swift-Testing-Agent-Skill](https://github.com/twostraws/Swift-Testing-Agent-Skill): Swift
  Testing.
- Apple ships a `test-modernizer` skill with Xcode 27, exported with Xcode's agent-skills export
  command. It is for pure-Swift test targets; check Xcode's documentation for the current export
  command.
