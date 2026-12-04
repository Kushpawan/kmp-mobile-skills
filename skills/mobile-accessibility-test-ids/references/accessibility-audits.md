# Accessibility audits and Nutrition Label readiness

- [XCUITest `performAccessibilityAudit()`](#xcuitest-performaccessibilityaudit)
- [Accessibility Nutrition Labels: readiness checklist](#accessibility-nutrition-labels-readiness-checklist)
- [What the audit does not prove](#what-the-audit-does-not-prove)

State as of December 2026. Test ids and audits are separate concerns: ids make a screen drivable,
audits check that it is usable with assistive technology. A screen needs both.

## XCUITest `performAccessibilityAudit()`

`XCUIApplication.performAccessibilityAudit(for:_:)` runs the same checks as Accessibility Inspector's
audit inside a UI test. It needs iOS 17 or later (macOS 14 for Mac apps). Apple's documentation now
lists it under the XCUIAutomation framework. The test fails on any issue it finds; no assertion is
needed.

JetBrains documents the same call for Compose Multiplatform iOS screens
([Compose Multiplatform iOS accessibility](https://kotlinlang.org/docs/multiplatform/compose-ios-accessibility.html)),
because the Compose semantics tree is mapped to the native accessibility tree.

```swift
final class NotesAccessibilityUITests: XCTestCase {
    func test_notesList_passesAccessibilityAudit() throws {
        let app = XCUIApplication()
        app.launch()
        XCTAssertTrue(app.descendants(matching: .any)
            .matching(identifier: "notes_list_screen").firstMatch
            .waitForExistence(timeout: 5))

        // Default: every audit type (.all).
        try app.performAccessibilityAudit()
    }

    func test_noteEditor_passesTextAndContrastAudit() throws {
        let app = XCUIApplication()
        app.launch()
        app.descendants(matching: .any).matching(identifier: "notes_list_add_button").firstMatch.tap()

        try app.performAccessibilityAudit(for: [.dynamicType, .contrast, .textClipped]) { issue in
            // Return true to IGNORE an issue, false to report it. Ignore only a reviewed false
            // positive, matched by identifier, with a comment saying why.
            issue.auditType == .contrast && issue.element?.identifier == "note_editor_brand_logo"
        }
    }
}
```

- Audit types in Apple's documentation: `.action`, `.all`, `.contrast`, `.dynamicType`,
  `.elementDetection`, `.hitRegion`, `.parentChild`, `.sufficientElementDescription`,
  `.textClipped`, `.trait`.
- An issue exposes `auditType`, `compactDescription`, `detailedDescription` and `element`.
- An audit covers only what is on screen. Navigate to each screen and state (empty, error, dialog
  open) and audit each one.
- One way to cover many screens is to run the audit in `tearDown` of a UI-test base class, with an
  opt-out flag per test.
- A `sufficientElementDescription` failure on a Compose Multiplatform element usually means a
  missing `contentDescription` on an icon-only control. A test id never fixes it.

## Accessibility Nutrition Labels: readiness checklist

Accessibility Nutrition Labels appear on the App Store product page and tell users which features an
app supports ([Apple overview](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels)).

- They are **voluntary for now**. Apple says that over time, accessibility support details will be
  required to submit new apps and app updates, with ample time and evaluation resources before that.
- The labels appear on devices running iOS 26, iPadOS 26, macOS 26, tvOS 26, visionOS 26 and
  watchOS 26 or later. Answers are given per device type in App Store Connect.
- You may indicate support for a feature only if users can complete **all common tasks** with it.
  Common tasks are the app's primary functions plus first launch, login, purchase and settings.

Apple recommends evaluating the features in this order. Check each one on a device or simulator,
across every common task, before anyone answers in App Store Connect:

| Feature | What to check in a KMP / Compose Multiplatform app |
|---|---|
| VoiceOver | Every control reachable and spoken with a localised label (`contentDescription` / `accessibilityLabel`), never an id; sensible reading order; `performAccessibilityAudit()` passes |
| Voice Control | Controls have visible text or a label the user can say; icon-only buttons have labels |
| Larger Text | Text scales to 200% or more without clipping or overlap (`.dynamicType`, `.textClipped` audits; largest accessibility text size on the simulator) |
| Dark Interface | Every screen has a dark theme, including dialogs, sheets and web content |
| Differentiate Without Color Alone | Errors, status and selection also use text, icons or shapes |
| Sufficient Contrast | Text and icons meet contrast against their background (`.contrast` audit) |
| Reduced Motion | Large or looping animations are reduced when the system setting is on |
| Captions | Only if the app plays video or audio: time-synchronised captions |
| Audio Descriptions | Only if the app plays video: narrated descriptions |

Apple publishes evaluation criteria for each feature, linked from the overview page. Read them before
answering. A label that overstates support breaks App Review Guideline 2.3 (accurate metadata).

Report the result per feature as **supported**, **not supported** or **not evaluated**, with the
common tasks checked. Never mark a feature supported because an automated audit passed.

## What the audit does not prove

- An automated audit does not replace testing with VoiceOver, Voice Control and large text turned on.
  Apple says the same in its audit guidance.
- A passing audit says nothing about test ids, and a stable id says nothing about accessibility.
- Android has no Nutrition Label. Check TalkBack, font scaling and contrast on Android separately,
  with the project's existing Android accessibility checks.
