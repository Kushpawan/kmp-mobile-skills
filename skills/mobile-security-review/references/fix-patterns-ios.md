# Fix patterns — iOS (`iosMain`, Swift and the iOS host app)

iOS halves of the fixes the lens asks for. Adapt names to the project. Bundle and service names use
`com.example.app`.

## Contents

1. [Token storage in the Keychain](#1-token-storage-in-the-keychain)
2. [App Transport Security and pinning](#2-app-transport-security-and-pinning)
3. [Backups and file protection](#3-backups-and-file-protection)
4. [App-switcher snapshot](#4-app-switcher-snapshot)
5. [Pasteboard](#5-pasteboard)
6. [Universal links and URL schemes](#6-universal-links-and-url-schemes)
7. [WKWebView bridges](#7-wkwebview-bridges)
8. [App extensions, keyboards and sharing](#8-app-extensions-keyboards-and-sharing)

## 1. Token storage in the Keychain

The Kotlin `SecureStore` interface is exported as an Objective-C protocol; a Swift class can implement
it (or implement it in `iosMain` through `platform.Security` — the `kmp-secure-storage` skill shows
that version). The properties that matter:

```swift
import Foundation
import Security

final class KeychainItem {
    private let service = "com.example.app.session"

    private func query(_ key: String) -> [String: Any] {
        [kSecClass as String: kSecClassGenericPassword,
         kSecAttrService as String: service,
         kSecAttrAccount as String: key]
    }

    func write(key: String, value: String) -> OSStatus {
        let attributes: [String: Any] = [
            kSecValueData as String: Data(value.utf8),
            // Readable after first unlock (background refresh works); never restored to another device.
            kSecAttrAccessible as String: kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly,
        ]
        let status = SecItemUpdate(query(key) as CFDictionary, attributes as CFDictionary)
        guard status == errSecItemNotFound else { return status }
        return SecItemAdd(query(key).merging(attributes) { $1 } as CFDictionary, nil)
    }

    func clear() {
        SecItemDelete([kSecClass as String: kSecClassGenericPassword,
                       kSecAttrService as String: service] as CFDictionary)
    }
}
```

Keychain items can outlive an uninstall. If the app must start signed out after a reinstall, keep a
"has launched" flag in `UserDefaults` (deleted with the app) and call `clear()` when it is missing.

## 2. App Transport Security and pinning

Ship no ATS exceptions in the release `Info.plist`. If local development needs one, put it in a
debug-only plist selected per build configuration (`INFOPLIST_FILE`), not in the shared one.

Optional identity pinning, enforced by the URL Loading System. Ktor's Darwin engine uses
`NSURLSession`, so it is covered; Network.framework and raw sockets are not.

```xml
<key>NSAppTransportSecurity</key>
<dict>
    <key>NSPinnedDomains</key>
    <dict>
        <key>api.example.com</key>
        <dict>
            <key>NSIncludesSubdomains</key>
            <true/>
            <key>NSPinnedCAIdentities</key>
            <array>
                <dict>
                    <key>SPKI-SHA256-BASE64</key>
                    <string>primaryCaSpkiHashBase64=</string>
                </dict>
                <dict>
                    <key>SPKI-SHA256-BASE64</key>
                    <string>backupCaSpkiHashBase64=</string>
                </dict>
            </array>
        </dict>
    </dict>
</dict>
```

Pin on both platforms or neither — a pin on one side only is a parity gap an attacker picks. A custom
`URLSessionDelegate` or Ktor Darwin `handleChallenge` must call `SecTrustEvaluateWithError` before
answering `.useCredential`; returning a credential without evaluation disables validation.

## 3. Backups and file protection

Keychain items with a `ThisDeviceOnly` accessibility are not restored to another device.
`Library/Caches` and `tmp` are not backed up; files in `Documents` and `Library/Application Support`
are, unless excluded (the flag is a hint to the system, not a guarantee — keep secrets in the
Keychain):

```swift
let support = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask,
                                          appropriateFor: nil, create: true)
var url = support.appendingPathComponent("session.json")
var values = URLResourceValues()
values.isExcludedFromBackup = true
try url.setResourceValues(values)   // set it again after any rewrite that replaces the file
```

Write user-data files with `.completeFileProtection` (or `.completeUnlessOpen` when background work
must write them); never `.noFileProtection`.

## 4. App-switcher snapshot

iOS cannot block screenshots, but it can cover the app-switcher snapshot:

```swift
@main
struct ExampleApp: App {
    @Environment(\.scenePhase) private var scenePhase

    var body: some Scene {
        WindowGroup {
            RootView()
                .overlay {
                    if scenePhase != .active { PrivacyCoverView() }   // shown before the snapshot is taken
                }
        }
    }
}
```

## 5. Pasteboard

```swift
// Expires after 60 s and does not sync to the user's other devices.
// UTType needs `import UniformTypeIdentifiers`.
UIPasteboard.general.setItems(
    [[UTType.plainText.identifier: code]],
    options: [.expirationDate: Date().addingTimeInterval(60), .localOnly: true]
)
```

## 6. Universal links and URL schemes

Pass the URL straight to the shared parser (`fix-patterns-shared.md` section 4) and drop anything it
rejects. Do not branch on query parameters in Swift.

```swift
RootView()
    .onOpenURL { url in                       // custom scheme and universal link both arrive here
        guard let route = DeepLinkParserKt.parseDeepLink(raw: url.absoluteString) else { return }
        router.open(route)
    }
```

Prefer universal links (associated domains) over custom schemes for anything sensitive; any app can
register the same custom scheme.

## 7. WKWebView bridges

- Expose the fewest message handlers, and check the sender in each: `message.frameInfo.isMainFrame`
  and `message.frameInfo.securityOrigin.host` against an allowlist before acting.
- Return data with `WKScriptMessageHandlerWithReply` instead of building JavaScript strings for
  `evaluateJavaScript`, and run inspection scripts in a separate `WKContentWorld`.
- Restrict navigation in `webView(_:decidePolicyFor:decisionHandler:)` to your own HTTPS origins;
  open everything else in Safari. Allow `about:blank`, which WebKit can load by itself at
  start-up. Check `navigationAction.targetFrame`: a subframe (`isMainFrame == false`) gets its own
  allowlist and must never open Safari, and `nil` is a new window, so treat it like the main frame. After
  a cancelled navigation, stop the loading indicator.
- `isInspectable = true` only under `#if DEBUG`.

## 8. App extensions, keyboards and sharing

- **Custom keyboards.** For high-assurance apps, refuse third-party keyboards app-wide:

  ```swift
  func application(_ application: UIApplication,
                   shouldAllowExtensionPointIdentifier extensionPointIdentifier: UIApplication.ExtensionPointIdentifier) -> Bool {
      extensionPointIdentifier != .keyboard
  }
  ```

- **App Group containers** are shared with every extension in the group. Keep tokens in the Keychain
  (a shared access group if an extension needs them), not in the group container or a shared
  `UserDefaults(suiteName:)`; give an extension only the data it needs.
- **Share sheets** (`UIActivityViewController`) hand data to other apps. Share the minimum, and set
  `excludedActivityTypes` (for example `.copyToPasteboard`) for sensitive content.
