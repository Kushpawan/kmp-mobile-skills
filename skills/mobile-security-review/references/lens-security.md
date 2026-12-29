# Lens — mobile security, keyed to OWASP MASVS 2.1, MASWE 1.0 and MASTG v2

Each row names a weakness, the MASVS control it fails, the MASWE weakness and MASTG v2 tests that
describe it, what to search for, and the minimum severity. A hit is a candidate: read it in context
and confirm it is reachable in a **release** build before reporting it.

**Columns.** *Lens* — stable name, becomes `security/<lensName>`. *MASVS* — control(s) without the
`MASVS-` prefix (write the full id in findings). *MASWE · MASTG* — `W` = MASWE v1.0 id
(`W0005` is `MASWE-0005`), `T` = MASTG v2 test id (`T0203` is `MASTG-TEST-0203`), `B` = MASTG best
practice, `K` = MASTG knowledge page; `—` means no matching page. *Search for* — literal tokens,
comma-separated, for `grep -rniE 'a|b|c'`. *Floor* — minimum severity. *Mech?* — `yes`: a scanner or
grep decides; `partial`: grep finds candidates, reading confirms; `no`: needs reading.

**ID rules.** MASWE ids are from MASWE v1.0.0, which renumbered the beta list; MASTG v2.0.0 test
pages tagged at release still show beta numbers, so take the MASWE id from this table or the current
page on mas.owasp.org. MASTG v2 test ids run from `MASTG-TEST-0200` up; never cite v1 tests
(`MASTG-TEST-0001`…`0099`, `MSTG-*`). A few test pages map to a broader MASWE than the one named
here — cite what the current test page shows. Pages: `https://mas.owasp.org/MASTG/tests/` and
`https://mas.owasp.org/MASWE/`. OWASP MAS text is CC-BY-SA: cite ids and link, never paste it.

## Contents

1. [Secrets and build artefacts](#1-secrets-and-build-artefacts)
2. [Storage and session lifetime](#2-storage-and-session-lifetime)
3. [Leakage: logs, telemetry, backups, clipboard, keyboard](#3-leakage-logs-telemetry-backups-clipboard-keyboard)
4. [Network](#4-network)
5. [Platform interaction: components, links, intents, extensions](#5-platform-interaction-components-links-intents-extensions)
6. [WebViews](#6-webviews)
7. [User interface](#7-user-interface)
8. [Authentication](#8-authentication)
9. [Code quality](#9-code-quality)
10. [Release hygiene and resilience](#10-release-hygiene-and-resilience)
11. [Privacy](#11-privacy)
12. [AI and LLM features](#12-ai-and-llm-features)

## 1. Secrets and build artefacts

Everything in an APK or IPA is readable by whoever holds the file. Build-time injection keeps a value
out of git; it does not keep it out of the binary.

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Secret in the tree | STORAGE-1 | W0004 | A credential, private key, client secret or connection string committed in source, `strings.xml`, `Info.plist`, an `.xcconfig`, `gradle.properties`, a committed `.env`, or a test fixture | `api_key`, `apikey`, `secret`, `client_secret`, `password`, `BEGIN PRIVATE KEY`, `AKIA`, `AIza`, `xox`, `ghp_`, `BEGIN RSA PRIVATE KEY` | Critical | yes — secret scanner |
| Privileged secret shipped in the binary | STORAGE-1, AUTH-1 | W0004 | A value that grants privilege (server API secret, admin token, third-party secret key, an LLM provider key) injected through `buildConfigField`, generated constants, `Info.plist` or `resValue`. *Keys designed to be public* (a restricted maps key) are Low; say which it is | `buildConfigField`, `resValue`, `BuildKonfig`, `INFOPLIST_KEY_`, `forInfoDictionaryKey` | High | partial |
| Signing material committed | STORAGE-1 | — | A keystore, `.p12`, `.p8`, provisioning profile, or `storePassword` / `keyPassword` literal in a build file | `.jks`, `.keystore`, `.p12`, `.p8`, `.mobileprovision`, `storePassword`, `keyPassword` | Critical | yes |
| Hardcoded crypto key | CRYPTO-2 | W0003 · T0212, T0213, T0214 | A symmetric key, IV or salt built from a literal (`SecretKeySpec("…".toByteArray(), …)`, a constant byte array) | `SecretKeySpec`, `IvParameterSpec`, `kCCAlgorithmAES`, `SymmetricKey(data:`, `"AES"` | Critical | partial |

## 2. Storage and session lifetime

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Token in plain storage | STORAGE-1 | W0001 · T0287, T0300, T0302 | A token, password or API key in `SharedPreferences`, an unencrypted DataStore, a settings library backed by them, `UserDefaults`, a plist or JSON file, or an unencrypted Room/SQLDelight table | `getSharedPreferences`, `DataStore`, `Settings(`, `UserDefaults`, `putString(`, `token`, `refresh`, `SharedPreferences` | Critical | partial |
| Key outside the platform keystore | STORAGE-1, CRYPTO-2 | W0003 | An encryption key generated in app code and kept in preferences or a file instead of the Android Keystore or the iOS Keychain / Secure Enclave | `KeyGenerator`, `SecureRandom`, `generateKey`, `SecKeyCreateRandomKey`, `KeyStore.getInstance` | High | partial |
| Keystore key per record | CRYPTO-2 | W0013 | A new Android Keystore alias per item, message or user record. Android 17 caps keys per app (50,000 at target 37; `ERROR_TOO_MANY_KEYS`) — creation fails once reached. Use one master key | `KeyGenParameterSpec.Builder(`, alias built from an id | Medium | partial |
| Deprecated encrypted-preferences library | STORAGE-1, CODE-3 | W0046 | New code on Jetpack Security's `EncryptedSharedPreferences` / `MasterKey` (deprecated). Existing use is acceptable short-term | `EncryptedSharedPreferences`, `MasterKey`, `security-crypto` | Low | yes |
| Keychain accessibility too wide | STORAGE-1 | W0001 | `kSecAttrAccessibleAlways…` (deprecated), or no `ThisDeviceOnly` for a token that must not migrate through a backup | `kSecAttrAccessible`, `kSecAttrSynchronizable` | Medium | yes |
| Keychain survives reinstall | STORAGE-1, AUTH-3 | W0024 | Keychain items persist after deletion; the first launch after reinstall resumes the previous user's session. *Applies when* tokens are read at startup with no first-run check | `SecItemCopyMatching`, first-launch flag | Medium | no |
| Session survives logout | AUTH-3, STORAGE-1 | W0024 | Logout clears tokens but not every store: tables, files, caches, WebView cookies, Keychain items, scheduled work, notifications, singletons, analytics user id, LLM chat history | logout function; `clearAllTables`, `removeAllCookies`, `WKWebsiteDataStore`, `cancelAllWork`, `setUserId`, `deleteDatabase`, `removeAllPendingNotificationRequests` | Critical | no |
| Sensitive file in shared storage | STORAGE-1, STORAGE-2 | W0002 · T0200, T0202, T0303 | User data in external/shared storage, `Downloads`, or an iOS `Documents` folder exposed by `UIFileSharingEnabled` / `LSSupportsOpeningDocumentsInPlace` | `getExternalStorage`, `Environment.DIRECTORY_`, `MediaStore`, `UIFileSharingEnabled`, `LSSupportsOpeningDocumentsInPlace` | High | partial |
| Sensitive data in an App Group container | STORAGE-1 | W0001 · T0388; B0068 | Tokens or user data written to a shared App Group container or `UserDefaults(suiteName:)` that every extension in the group can read | `containerURL(forSecurityApplicationGroupIdentifier`, `suiteName:`, `group.` | Medium | partial |
| iOS file protection disabled | STORAGE-1 | W0001 · T0299 | A user-data file written with `.noFileProtection` / `NSFileProtectionNone` | `noFileProtection`, `NSFileProtectionNone`, `FileProtectionType.none` | Medium | yes |

## 3. Leakage: logs, telemetry, backups, clipboard, keyboard

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Token in logs | STORAGE-2 | W0005 · T0203, T0231, T0296, T0297 | An HTTP logger at headers/body level without redaction (Ktor `LogLevel.ALL`/`HEADERS`/`BODY` with no `sanitizeHeader`; OkHttp with no `redactHeader`), or a token interpolated into any log call | `LogLevel.ALL`, `LogLevel.HEADERS`, `LogLevel.BODY`, `sanitizeHeader`, `HttpLoggingInterceptor`, `redactHeader` | Critical | partial |
| PII in logs | STORAGE-2 | W0005 · T0231, T0297 | Email, phone, name, precise location or user content in a log line; `os.Logger` interpolation with `privacy: .public` | `Log.`, `println(`, `NSLog(`, `os_log(`, `privacy: .public`, `Napier.`, `Logger.`, `print(` | High | partial |
| Logging active in release | STORAGE-2 | W0005, W0061 · T0358; B0022 | A log sink installed unconditionally so verbose output reaches release builds; `Log.*` not stripped when the project relies on stripping | `DebugAntilog`, `Napier.base(`, `setLogWriters`, `assumenosideeffects` | High | partial |
| PII in crash and analytics telemetry | STORAGE-2, PRIVACY-1 | W0073 · T0318 | User identifiers, emails, location or content in crash keys, breadcrumbs or analytics properties | `setCustomKey`, `setUserProperty`, `logEvent`, `breadcrumb`, `setUser`, `log(`, `setTag` | High | partial |
| Backup includes secrets | STORAGE-2 | W0006 · T0216, T0262, T0215 | `allowBackup` left `true` with no `dataExtractionRules` (API 31+) / `fullBackupContent` excluding token and database files; iOS user-data files not excluded. `allowBackup="false"` does not stop device-to-device transfer on some devices for apps targeting API 31+ | `allowBackup`, `dataExtractionRules`, `fullBackupContent`, `isExcludedFromBackup` | High | yes — manifest diff |
| Sensitive clipboard | PLATFORM-1, STORAGE-2 | W0030 · T0276, T0279, T0280 | A password, OTP or token copied without Android `ClipDescription.EXTRA_IS_SENSITIVE` (API 33+) or without iOS `.expirationDate` / `.localOnly` | `setPrimaryClip`, `ClipboardManager`, `LocalClipboard`, `UIPasteboard` | Medium | partial |
| Secret field not marked secret | STORAGE-2, PLATFORM-3 | W0036 · T0258, T0313, T0316, T0346 | A password or OTP input without password semantics — Compose without `KeyboardType.Password` / a password transformation, SwiftUI `TextField` instead of `SecureField` — the keyboard may learn it | `KeyboardType.Password`, `PasswordVisualTransformation`, `SecureField`, `isSecureTextEntry`, `textContentType` | Medium | partial |

## 4. Network

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Cleartext allowed | NETWORK-1 | W0026 · T0233, T0235, T0321 | `usesCleartextTraffic="true"`, `cleartextTrafficPermitted="true"` in `base-config` or for a production domain, or an `http://` base URL in release. Android 17 announces `usesCleartextTraffic` deprecation: with `minSdk` ≥ 24 use the network security config only | `usesCleartextTraffic`, `cleartextTrafficPermitted`, `http://` | Critical | yes |
| ATS exception reaching release | NETWORK-1 | W0026 · T0322, T0342 | `NSAllowsArbitraryLoads`, `NSAllowsArbitraryLoadsInWebContent`, `NSExceptionAllowsInsecureHTTPLoads` or `NSExceptionMinimumTLSVersion` below 1.2 in a release `Info.plist`. `NSAllowsLocalNetworking` for development is not a finding | `NSAllowsArbitraryLoads`, `NSExceptionDomains`, `NSExceptionAllowsInsecureHTTPLoads`, `NSExceptionMinimumTLSVersion`, `NSAppTransportSecurity` | High | yes |
| Certificate validation disabled | NETWORK-1 | W0027 · T0282, T0283, T0284, T0396, T0397 | An empty `checkServerTrusted`, a `HostnameVerifier` returning `true`, `onReceivedSslError` calling `proceed()`, a Darwin `handleChallenge` / `URLSession` delegate answering `.useCredential` without `SecTrustEvaluateWithError` — including in a debug branch compiled into release | `X509TrustManager`, `checkServerTrusted`, `HostnameVerifier`, `onReceivedSslError`, `handleChallenge`, `didReceive challenge`, `SecTrustEvaluateWithError`, `proceed()`, `serverTrust` | Critical | partial |
| User CAs trusted in release | NETWORK-1 | W0027 · T0286 | `<certificates src="user"/>` in `base-config` or a `domain-config` instead of `<debug-overrides>` | `certificates src="user"`, `trust-anchors`, `debug-overrides` | High | yes |
| Transparency or ECH turned off | NETWORK-1, PRIVACY-1 | W0027 | `<certificateTransparency enabled="false"/>` for a production domain (CT is default on at target 37, opt-in on 16), or `<domainEncryption mode="disabled"/>` (ECH, target 37) without a reason | `certificateTransparency`, `domainEncryption` | Medium | partial |
| Pinning misconfigured | NETWORK-2 | W0028 · T0242, T0243, T0385 | A single pin with no backup, no `expiration` on an Android `pin-set`, or pins on one platform only. Not pinning is a documented decision, not a defect | `pin-set`, `CertificatePinner`, `NSPinnedDomains`, `NSPinnedCAIdentities`, `NSPinnedLeafIdentities` | Medium | partial |
| Token in a URL | AUTH-1, STORAGE-2 | — | A token, session id or one-time code in a query string (API calls, WebView URLs, deep links) — it lands in logs, history and referrers | `?token=`, `access_token=`, `sessionId=`, `loadUrl(`, `URLQueryItem(name: "token"`, `&token=` | High | partial |
| Auth header sent to third parties | AUTH-1, NETWORK-1 | — | A client-wide default that attaches `Authorization` to CDN, analytics or presigned-storage hosts | `Authorization`, `bearerAuth`, `defaultRequest`, `addInterceptor` | High | partial |

## 5. Platform interaction: components, links, intents, extensions

Read the **merged** release manifest: libraries add components and permissions.

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Exported component | PLATFORM-1 | W0018 · T0364, T0365, T0366 | An activity, service or receiver newly `exported="true"` (or exported through an intent filter) with no permission and no stated reason | `exported="true"`, `<intent-filter`, `<receiver`, `<service`, `android:permission`, `<provider` | High | yes — manifest diff |
| Provider over-sharing | PLATFORM-1, STORAGE-2 | W0018 · T0355, T0357, T0339 | A `ContentProvider` with broad `grantUriPermissions`, SQL built from selection args, or a `FileProvider` paths file with `<root-path>` or `path="."` | `grantUriPermissions`, `FileProvider`, `root-path`, `path="."`, `external-path` | High | yes |
| Unvalidated deep link | PLATFORM-1, CODE-4 | W0029 · T0393, T0394, T0370, T0395 | An App Link, universal link or custom scheme whose parameters drive navigation, a WebView load, a file path or a state-changing action without validation or confirmation; App Links without `autoVerify` | `android:scheme`, `autoVerify`, `onNewIntent`, `getQueryParameter`, `onOpenURL`, `application(_:open:`, `continue userActivity`, `intent.data`, `navDeepLink`, `NSUserActivity` | High | partial |
| Custom scheme for auth redirects | PLATFORM-1, AUTH-1 | W0029 · T0371 | An OAuth or magic-link redirect through a custom scheme any app can register, without PKCE | `redirect_uri`, `code_verifier`, `CFBundleURLSchemes` | High | partial |
| Intent redirection | PLATFORM-1 | W0032; B0057 | An `Intent` read from extras and started without `IntentSanitizer` or a component check; any `removeLaunchSecurityProtection()` call (opts out of Android 16's default hardening) | `getParcelableExtra`, `startActivity(`, `IntentSanitizer`, `removeLaunchSecurityProtection`, `Intent.ACTION_SEND` | High | partial |
| Implicit intent for internal or sensitive data | PLATFORM-1, CODE-4 | W0032 · T0372, T0374, T0375 | Internal IPC through implicit intents, tokens or user data in implicit intent extras or unrestricted broadcasts, or data returned from an implicit intent used unvalidated | `sendBroadcast`, `setPackage`, `Intent(Intent.ACTION_`, `onActivityResult`, `registerForActivityResult` | High | partial |
| Mutable PendingIntent | PLATFORM-1 | W0032 · T0381; B0063 | A `PendingIntent` with `FLAG_MUTABLE` or wrapping an implicit intent | `PendingIntent.get`, `FLAG_MUTABLE`, `FLAG_IMMUTABLE` | High | partial |
| Implicit URI grant | PLATFORM-1 | W0032 | `ACTION_SEND`, `ACTION_SEND_MULTIPLE` or `ACTION_IMAGE_CAPTURE` with a content URI and no explicit `FLAG_GRANT_*_URI_PERMISSION` — Android 18 stops granting it implicitly | `ACTION_SEND`, `ACTION_IMAGE_CAPTURE`, `EXTRA_STREAM`, `FLAG_GRANT_READ_URI_PERMISSION` | Low | partial |
| Background launch allowed | PLATFORM-1 | W0032 | `MODE_BACKGROUND_ACTIVITY_START_ALLOWED` on a `PendingIntent` / `IntentSender` — Android 17 asks for `…ALLOW_IF_VISIBLE` | `MODE_BACKGROUND_ACTIVITY_START_ALLOWED`, `BackgroundActivityStartMode` | Medium | yes |
| Third-party keyboards on secret fields | PLATFORM-1, STORAGE-2 | W0031 · T0389, T0390 | *High-assurance apps:* custom keyboards allowed while the user types secrets (`application(_:shouldAllowExtensionPointIdentifier:)` missing), or an own keyboard extension requesting full access | `shouldAllowExtensionPointIdentifier`, `RequestsOpenAccess`, `keyboard` | Low | yes |
| Over-sharing through the share sheet | PLATFORM-1 | K0081 | `UIActivityViewController` or an Android chooser handed tokens, full records or internal file URLs | `UIActivityViewController`, `excludedActivityTypes`, `createChooser` | Medium | partial |

## 6. WebViews

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| JavaScript bridge exposed to any origin | PLATFORM-2 | W0033 · T0334, T0376, T0377, T0379; B0035 | `addJavascriptInterface` or a `WKScriptMessageHandler` exposing tokens or native capability while the WebView can load origins you do not control; a handler that never checks `frameInfo` | `addJavascriptInterface`, `@JavascriptInterface`, `addWebMessageListener`, `WKScriptMessageHandler`, `frameInfo`, `userContentController` | Critical | partial |
| JavaScript with file access | PLATFORM-2, CODE-4 | W0034 · T0250, T0252, T0333, T0335 | `javaScriptEnabled` with `allowFileAccess`, `allowFileAccessFromFileURLs`, `allowUniversalAccessFromFileURLs` or `allowContentAccess` on untrusted content; broad `loadFileURL(_:allowingReadAccessTo:)` | `allowFileAccess`, `allowUniversalAccessFromFileURLs`, `allowContentAccess`, `loadFileURL`, `javaScriptEnabled` | High | yes |
| Unrestricted navigation | PLATFORM-2, CODE-4 | W0035 · T0398, T0399, T0332 | No `shouldOverrideUrlLoading` / `decidePolicyFor` allowlist, `http://` loads, Safe Browsing disabled, or a URL taken straight from a link or push payload | `loadUrl(`, `shouldOverrideUrlLoading`, `decidePolicyFor`, `safeBrowsingEnabled`, `EnableSafeBrowsing`, `load(URLRequest`, `WKNavigationDelegate` | High | partial |
| WebView data left behind | STORAGE-1 | W0001 · T0320; B0028 | A WebView that showed user data with no cache, cookie and storage cleanup on logout or close | `clearCache`, `removeAllCookies`, `WebStorage`, `WKWebsiteDataStore` | Medium | partial |
| Debuggable WebView in release | PLATFORM-2, RESILIENCE-4 | W0063 · T0227 | `setWebContentsDebuggingEnabled(true)` not gated on debug, or `isInspectable = true` in release | `setWebContentsDebuggingEnabled`, `isInspectable` | Medium | yes |

## 7. User interface

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Sensitive screen captured | PLATFORM-3, STORAGE-2 | W0038 · T0289, T0290, T0291; B0018 | Credentials, OTPs, payment, identity or health data with no `FLAG_SECURE` (Compose dialogs need `SecureFlagPolicy.SecureOn`) and no iOS privacy cover; relying on `setContentCaptureEnabled(false)`, which stops working at target 37 | `FLAG_SECURE`, `SecureFlagPolicy`, `setContentCaptureEnabled`, `setRecentsScreenshotEnabled`, `scenePhase`, `sceneWillResignActive`, `willResignActiveNotification` | Medium | partial |
| Sensitive notification content | PLATFORM-3 | W0037 · T0315 | An OTP, message body or balance on the lock screen without a redacted public version | `setVisibility`, `setPublicVersion`, `UNMutableNotificationContent`, `NotificationCompat.Builder` | Medium | partial |
| Overlay / tapjacking on a sensitive action | PLATFORM-3 | W0039 · T0340; B0040 | *Applies when* `minSdk` < 31: a confirm, pay or permission button without `filterTouchesWhenObscured` or a `FLAG_WINDOW_IS_OBSCURED` check | `filterTouchesWhenObscured`, `FLAG_WINDOW_IS_OBSCURED`, `setHideOverlayWindows` | Low | partial |
| OTP read from SMS | AUTH-1 | — | `READ_SMS` / `SMS_RECEIVED` parsing for one-time codes — Android 17 withholds OTP SMS for three hours from non-recipient apps. Use SMS Retriever or User Consent | `READ_SMS`, `RECEIVE_SMS`, `SMS_RECEIVED`, `Telephony.Sms` | Low | yes |

## 8. Authentication

The server enforces authorisation. Client-side checks are UX; review them for bypasses that unlock
local data or skip a server round trip.

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Biometric fall-through | AUTH-2 | W0020 · T0266, T0327 | A biometric or PIN gate whose error, cancel, lockout or `catch` path continues into the authenticated branch | `BiometricPrompt`, `onAuthenticationError`, `LAContext`, `evaluatePolicy`, `onAuthenticationFailed` | Critical | no |
| Biometric result not bound to a key | AUTH-2, CRYPTO-2 | W0020 · T0266, T0327, T0330; B0036 | *High-value actions:* a boolean callback instead of a key unlock — no `CryptoObject`, or no Keychain item with `SecAccessControl` `.biometryCurrentSet`; long auth validity windows | `CryptoObject`, `setUserAuthenticationParameters`, `SecAccessControlCreateWithFlags`, `setUserAuthenticationRequired`, `biometryCurrentSet` | Medium | partial |
| Device-credential fallback on sensitive actions | AUTH-2 | W0021 · T0268, T0326 | `DEVICE_CREDENTIAL` or `.deviceOwnerAuthentication` where biometrics-only was intended | `DEVICE_CREDENTIAL`, `deviceOwnerAuthentication` | Low | yes |
| Keys survive new biometric enrolment | AUTH-2, CRYPTO-2 | W0022 · T0270, T0328 | `setInvalidatedByBiometricEnrollment(false)` or `.biometryAny` where a new enrolment should invalidate access | `setInvalidatedByBiometricEnrollment`, `biometryAny` | Medium | yes |
| Local unlock over an expired session | AUTH-1, AUTH-3 | — | A biometric or PIN unlock that reuses a stored token without checking the server session | unlock handler; `refresh`, `expiresAt` | High | no |
| Refresh failure leaves half-auth state | AUTH-1 | — | A failed refresh swallowed so authenticated UI stays up with no valid token, or retries forever | `refreshTokens`, `401`, `Unauthorized`, `refreshToken` | High | no |
| Client-only authorisation | AUTH-1 | — | A role or ownership check enforced only by hiding UI. Report as "confirm the server enforces this" | `isAdmin`, `role`, `canEdit`, `permission` | Medium | no |

## 9. Code quality

Known-vulnerable dependencies, lockfiles, dependency verification and SBOMs (W0044 · T0272–T0275)
belong to the `kmp-dependency-security` skill. Here, only flag a new security-path library
(crypto, auth, parsing) and hand off.

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Path traversal | CODE-4 | W0050 | A file name from the network, an intent, a link or an archive entry joined into a path without canonicalising (zip slip) | `ZipInputStream`, `ZipEntry`, `File(`, `appendingPathComponent`, `../` | High | partial |
| SQL built from input | CODE-4 | W0050 · T0339 | Raw SQL concatenated with user or server input | `rawQuery(`, `execSQL(`, `@RawQuery`, `SimpleSQLiteQuery(`, `sqlite3_exec` | High | partial |
| Dynamic code loading | CODE-4 | W0049 | Code loaded from a download or writable location (`DexClassLoader`, `System.load()` on a writable file — fails at target 37 — downloaded script in a JS engine) | `DexClassLoader`, `System.load(`, `evaluateJavascript(`, `JSContext`, `dlopen`, `PathClassLoader` | High | partial |
| Unsafe deserialization | CODE-4 | W0050 · T0337, T0386 | `ObjectInputStream`, `NSKeyedUnarchiver` without secure coding, or a class discriminator mapped to any class | `ObjectInputStream`, `readObject`, `NSKeyedUnarchiver`, `requiresSecureCoding`, `unarchiveObject` | High | partial |
| Forced-update path missing | CODE-2 | W0043 · T0392, T0383 | *Whole-app audits:* no way to block versions with a known vulnerability; decide whether the check fails open | `forceUpdate`, `AppUpdateManager`, `minimumVersion` | Low | no |

## 10. Release hygiene and resilience

Obfuscation, root/jailbreak detection and anti-tampering raise attacker cost. None of them protects
a secret that ships in the binary or replaces server-side checks.

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Debug bypass reachable in release | RESILIENCE-3 (+ what it bypasses) | W0063 | A developer toggle (skip login, mock server, environment switcher, feature unlock) gated by a runtime flag, hidden UI, remote config or stored setting instead of compiled out (`src/debug`, `debugImplementation`, `#if DEBUG`) | `BuildConfig.DEBUG`, `#if DEBUG`, `BYPASS`, `useMock`, `environmentPicker`, `staging`, `isDebugBinary`, `SKIP_`, `fakeRepository` | High (Critical for auth or payment) | partial |
| Debug tooling in release | RESILIENCE-3 | W0061 | A network inspector, database browser or log viewer added with `implementation` instead of `debugImplementation`, or linked into the iOS release configuration | `debugImplementation`, `releaseImplementation`, `no-op`, `chucker`, `inspector` | High | yes — dependency diff |
| Debuggable release | RESILIENCE-4 | W0063 · T0226, T0261 | `isDebuggable = true` / `android:debuggable="true"` on release; `get-task-allow` in release entitlements | `isDebuggable`, `debuggable`, `get-task-allow` | High | yes |
| Obfuscation disabled or neutered | RESILIENCE-3 | W0059 · T0368 | `isMinifyEnabled = false` on release, `-dontobfuscate`, or a keep rule retaining a whole package. Never accept obfuscation as another finding's fix | `isMinifyEnabled`, `-dontobfuscate`, `-keep class`, `{ *; }` | Low | yes |

## 11. Privacy

| Lens | MASVS | MASWE · MASTG | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|---|
| Permission not minimal | PRIVACY-1 | W0066 · T0254, T0360, T0362 | A new permission or usage key the feature does not need: background location, fine where coarse suffices, `QUERY_ALL_PACKAGES`, contacts, a library-merged permission not removed, a request at launch instead of in context; local-network access at target 37 without `ACCESS_LOCAL_NETWORK` or a system device picker | `uses-permission`, `UsageDescription`, `ACCESS_BACKGROUND_LOCATION`, `QUERY_ALL_PACKAGES`, `ACCESS_LOCAL_NETWORK`, `NsdManager`, `ACCESS_FINE_LOCATION`, `tools:node="remove"` | Medium (High for background location, contacts, SMS) | yes — merged manifest diff |
| SDK collects before consent | PRIVACY-1 | W0078 | An analytics, crash or ads SDK started before the user's choice is known, or ignoring a revoked choice | `initialize(`, `FirebaseApp`, `setAnalyticsCollectionEnabled`, `consent`, `start(` | Medium | partial |
| Cross-purpose identifiers | PRIVACY-2 | W0068 | `ANDROID_ID`, IMEI, MAC or `identifierForVendor` used for tracking; the advertising id read without App Tracking Transparency | `ANDROID_ID`, `identifierForVendor`, `advertisingIdentifier`, `ATTrackingManager`, `getDeviceId` | Medium | yes |
| Data declarations out of date | PRIVACY-3 | W0073, W0074 · T0281, T0318 | A new required-reason API or SDK with no matching `PrivacyInfo.xcprivacy` entry; undeclared tracking domains; new collection not in the store data-safety / privacy labels | `PrivacyInfo.xcprivacy`, `NSPrivacyAccessedAPITypes`, `NSPrivacyTrackingDomains`, `NSPrivacyCollectedDataTypes` | Medium | partial |
| No in-app account deletion | PRIVACY-4 | W0076 | *Whole-app audits:* accounts can be created but not deleted from inside the app — both stores require it | `deleteAccount`, `account deletion` | Medium | no |

## 12. AI and LLM features

MAS has no AI control yet. Key these rows to the OWASP Top 10 for LLM Applications 2025
(`LLM01:2025` …) and the closest MASVS control. Applies to cloud model calls and on-device models.

| Lens | MASVS · LLM | What a hit looks like | Search for | Floor | Mech? |
|---|---|---|---|---|---|
| Model key in the app | STORAGE-1 · LLM02 | A cloud model API key in source, `BuildConfig`, `Info.plist` or remote config — anyone can bill and read through it | `generativeai`, `openai`, `anthropic`, `apiKey =`, `GEMINI`, `Bearer sk-` | Critical | partial |
| Untrusted text concatenated into prompts | CODE-4 · LLM01 | Notes, emails, web pages or shared files placed in a prompt with no delimiting as data, so embedded instructions are followed (indirect prompt injection) | `prompt`, `systemInstruction`, `generateContent(`, `buildString` near model calls | High | no |
| Model output trusted | CODE-4 · LLM05 | Output rendered unescaped in a WebView, loaded as a URL, used in SQL, a file path or an intent, or parsed into actions without validation | `evaluateJavascript`, `loadDataWithBaseURL`, `loadHTMLString`, `Json.decodeFromString` on model text | High | partial |
| Excessive agency | PLATFORM-1 · LLM06 | Tools or function calls that let the model delete, send, pay, share or change settings without user confirmation, or open-ended tools (any query, any URL, any file) | `functionDeclarations`, `tools =`, `FunctionCall`, `toolHandler` | High | no |
| Sensitive data sent to or shown by the model | STORAGE-2, PRIVACY-1 · LLM02 | PII, tokens or whole databases in the context; output not scanned for secrets or card numbers before display; prompts and replies in logs or analytics | prompt builders; `Log.`, `logEvent` near model calls | High | partial |
| Unverified on-device model | CODE-4 · LLM03, LLM04 | A model file downloaded over cleartext or from a mutable location and loaded without a hash or signature check | `.tflite`, `.task`, `.gguf`, `.mlmodel`, `LiteRT`, `MLModel(contentsOf:` | Medium | partial |
| Unbounded use | CODE-4 · LLM10 | No per-user rate or token limit on a model call the app can trigger in a loop (cost and battery) | retry loops around model calls | Low | no |

Sources: [Mitigate AI risks in your app](https://developer.android.com/privacy-and-security/risks/ai-risks/risks-mitigations)
(prompt injection, sensitive information disclosure, excessive agency) and the
[OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/).
