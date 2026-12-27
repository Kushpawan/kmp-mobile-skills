# Store requirements (checked 2026-12-27)

The rows dated 2027 (except 16 KB pages, developer verification and content descriptors) and Apple's
SDK and deployment rows were read from the linked primary source on **2026-12-27**; the other rows on
2026-12-03. Store rules change
several times a year. Before you rely on a row, open its source and compare the date. If the source
now says something different, the source wins: tell the user what changed.

Contents

1. Google Play
2. Android targetSdk 37 readiness (no Play deadline yet)
3. Apple App Store
4. Expected but not announced
5. Agent skills and tools for store work

## 1. Google Play

| Requirement | Since / from | What it means | Source |
|---|---|---|---|
| Target API level | 31 Aug 2026 | New apps and app updates must target Android 16 (API 36) or higher. Wear OS and Android Automotive OS: API 35+. Android TV and Android XR: API 34+. Existing apps must target API 35+ to stay available to new users on newer Android versions; an extension to 1 Nov 2026 was available | [Target API requirement](https://developer.android.com/google/play/requirements/target-sdk), [Play Console Help](https://support.google.com/googleplay/android-developer/answer/11926878) |
| 16 KB memory page size | Enforced for updates from **1 Feb 2027** | Apps targeting API 35+ must support 16 KB pages on 64-bit devices. From 1 Feb 2027, an update that does not support them cannot be released | [16 KB page sizes](https://developer.android.com/guide/practices/page-sizes) |
| Memory and bitmap usage | From **15 Feb 2027** | 90th-percentile memory in Android vitals must stay under the thresholds below. Phones and tablets only. "Exceeding these thresholds may affect your app's visibility and publishing capabilities on Google Play" | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/18852573) |
| DEX code optimization | From **15 Feb 2027** | Apps with 10 MB or more of uncompressed DEX (games: 50 MB) need at least 25% in each of optimization, shrinking and obfuscation. All form factors | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/18852573), [code optimization vital](https://developer.android.com/google/play/vitals/code-optimization) |
| Zero-Tap Sign-In | From **April 2027** (the Android 18 page says 1 April) | Apps with optional or mandatory sign-in must restore it on a new phone or tablet. Out of scope: games, permanently private and enterprise device-management apps. Apps that had Block Store sign-in restore in production by 30 Sep 2026 comply. Regulated apps (finance, health) may be eligible for an exemption | [Play Console Help](https://support.google.com/googleplay/android-developer/answer/17492799), [Android 18 changes](https://developer.android.com/about/versions/18/features-and-changes) |
| Android developer verification | 30 Sep 2026 in Brazil, Indonesia, Singapore and Thailand; globally in 2027 | Certified devices in those countries block installs of apps from unverified developers, starting with participating stores. Play developers are verified through Play Console; other channels use the Android Developer Console. Users can still install unverified apps with ADB or an "advanced flow" | [Android Developers Blog](https://android-developers.googleblog.com/2026/03/android-developer-verification-rolling-out-to-all-developers.html), [Android Developer Console Help](https://support.google.com/android-developer-console/answer/16561738) |

More dated policy changes, such as the contacts and call-log rules of 27 Jan 2027, are in Google's
[policy deadlines table](https://support.google.com/googleplay/android-developer/table/12921780). Check
it when the app uses a permission or API it names.

### Memory, bitmap and DEX thresholds

Memory is anonymous RSS plus swap, measured as the daily 90th percentile over a rolling 7 days. Limits
for **apps** ([source](https://support.google.com/googleplay/android-developer/answer/18852573); games have higher memory limits there):

| Device RAM | Foreground | User-perceived services | Background |
|---|---|---|---|
| 4 GB | 2 GB | 1 GB | 1 GB |
| 6 GB | 2.25 GB | 1.25 GB | 1.25 GB |
| 8 GB | 2.25 GB | 1.5 GB | 1.5 GB |
| 12 GB | 3.25 GB | 1.75 GB | 1.75 GB |
| 16 GB | 4.25 GB | 2 GB | 2 GB |

Bitmap limits, apps and games: 200 MB in user-perceived services, 200 MB in the background, 400 MB when
cached. There is no foreground bitmap limit.

- Memory: read the values in Play Console → Android vitals. One local measurement is not a 90th
  percentile. To reduce memory, use `mobile-performance-fix`.
- DEX: run `android analyze <app>.aab`. Google says its percentages match Android vitals, while R8
  Configuration Analyzer scores can differ. Shared Kotlin code counts, because it compiles into the same
  DEX. To improve the score, use Google's `r8-analyzer`.
- AGP 8.10.x, 8.11.0–8.11.1 and 8.12.0–8.12.2 can write wrong R8 statistics for large apps. After
  moving to a fixed AGP, run `android analyze` before the release: a hidden problem can appear.

### Zero-Tap Sign-In for a KMP app

It is Android-only work behind a shared interface, plus server support for restore keys. Scope and the
logout rule are in `kmp-secure-storage`; the implementation is in Google's
[`restore-credentials`](https://github.com/android/skills/tree/main/identity/restore-credentials) skill.
Whether an exemption applies is the account owner's decision, in Play Console.

### 16 KB checks for a KMP app

Kotlin/Native code does not ship in the Android app. The risk is native `.so` files: your own NDK
code and prebuilt libraries from dependencies (SQLCipher, ML runtimes, media codecs, game engines).

- Toolchain: AGP 8.5.1+ and NDK r28+ produce 16 KB-compatible packaging and 16 KB-aligned libraries
  by default. Prebuilt `.so` files from dependencies still need versions built for 16 KB.
- Find native libraries: `unzip -l androidApp/build/outputs/bundle/release/androidApp-release.aab | grep '\.so$'`.
  No `.so` → nothing to fix.
- Check an APK: `$ANDROID_HOME/build-tools/<version>/zipalign -v -c -P 16 4 app-release.apk`, Android
  Studio's APK Analyzer (Alignment column), or Google's `check_elf_alignment.sh` from the 16 KB page.
- Runtime test: a 16 KB emulator image, or on Android 17
  `adb shell setprop bionic.linker.16kb.app_compat.enabled fatal` so an unaligned library aborts at once.

### Developer verification checklist

- Play-only apps: the Play Console account is the verification path. Confirm the account owner has
  finished it before the next release.
- Apps also distributed outside Play (direct APK, other stores, sideloading): complete verification
  in the Android Developer Console (its help page lists what to register), or installs on certified
  devices in the listed countries (2027: everywhere) will be blocked.
- Debug builds installed with ADB are not affected.

## 2. Android targetSdk 37 readiness (no Play deadline yet)

Android 17 (API 37) is stable. Play has **not** announced when API 37 becomes the target floor. By the
yearly pattern it would be around late August 2027, but that is a guess, not a rule. Raising
`targetSdk` to 37 turns on these behaviour changes, among others
([behaviour changes: apps targeting Android 17](https://developer.android.com/about/versions/17/behavior-changes-17)):

| Change at target 37 | Check in a KMP app |
|---|---|
| Large screens (sw ≥ 600 dp): the opt-out from ignored orientation, resizability and aspect-ratio limits is removed | Tablet and foldable layouts of the Android host and Compose UI |
| `ACCESS_LOCAL_NETWORK` is a runtime permission | LAN discovery, local device control, on-LAN debugging endpoints |
| `static final` fields cannot be changed by reflection (`IllegalAccessException`) | Test frameworks and libraries that patch constants |
| New `MessageQueue` implementation breaks reflection on it | Old test helpers and idling resources |
| SMS OTP protection extends to standard SMS | OTP auto-fill: use SMS Retriever or SMS User Consent |

## 3. Apple App Store

| Requirement | Since / from | What it means | Source |
|---|---|---|---|
| Xcode and SDK | 28 Apr 2026 | Uploads must be built with Xcode 26 or later using the iOS 26 (or iPadOS, tvOS, visionOS, watchOS 26) SDK | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) |
| Minimum deployment target | 9 Sep 2026 | "iOS and iPadOS apps uploaded to App Store Connect must target iOS 13 or later" | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) |
| Xcode and SDK, next step | From **April 2027** (no day given) | "iOS and iPadOS apps must be built with the iOS & iPadOS 27 SDK or later, and target iOS 15 or later" | [Submitting apps](https://developer.apple.com/app-store/submitting/), [Apple news, 9 Sep 2026](https://developer.apple.com/news?id=k1mtkt1k) (SDK only) |
| iPhone Duo screenshots | From **April 2027** | "Screenshots will be required for any app using the iOS 27.1 SDK or later." Outer display 1398 × 2034, inner display 2007 × 2853 pixels, or the landscape equivalents. Submitting them also adds a badge to the product page | [Screenshot specifications](https://developer.apple.com/help/app-store-connect/reference/app-information/screenshot-specifications/) |
| Age ratings | Answers required since 31 Jan 2026 | New tiers 13+, 16+ and 18+ join 4+ and 9+. Answer the updated questionnaire for each app in App Store Connect → App Information | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/), [Updated age ratings](https://developer.apple.com/news/?id=ks775ehf) |
| Social media questions | Required for submissions since September 2026 | The questionnaire asks whether the app redistributes, amplifies or lets users interact with user-generated content in a feed. It drives the Social Media content descriptor and iOS 27 Time Allowances | [Social media questions](https://developer.apple.com/news/?id=tlur8uvi) |
| New content descriptors | From 16 Nov 2026; every app by **12 Jan 2027** | Declare "Shared Location" and "Dating and Relationships" when you submit an update or edit the questionnaire. Dating and Relationships means a minimum rating of 18+ | [New content descriptors](https://developer.apple.com/news/?id=yxkh08us) |
| Required-reason APIs (privacy manifest) | 1 May 2024 | Uploads must declare approved reasons for listed APIs, including those used by third-party SDKs. Kotlin frameworks can call them; see `kmp-xcframework-distribution` | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) |
| Accessibility Nutrition Labels | Voluntary today, no date | Apple says labels will become required "over time" to submit new apps and updates. Claim a feature only if users can finish every common task with it | [Accessibility Nutrition Labels](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels) |

KMP notes:

- **The April 2027 rows are not on Apple's "Upcoming requirements" page** (2026-12-27). Open the
  submission page as well.
- Kotlin 2.5.0 pairs with Xcode 27.0, and Kotlin 2.4.x with Xcode 26.4. Both meet the Xcode 26 rule, but
  only Kotlin 2.5.0 is paired with an Xcode that meets the April 2027 rule. Plan that upgrade with
  `kmp-toolchain-upgrade`. Release CI must run a matching Xcode on Apple-silicon runners.
- Kotlin/Native's default minimum iOS is 15.0 since Kotlin 2.4.0, and Compose Multiplatform 1.11+
  needs iOS 14. Both are above today's iOS 13 floor. For April 2027, raise any
  `IPHONEOS_DEPLOYMENT_TARGET` of 13 or 14 to 15, including extensions.
- An app with an unanswered age-rating questionnaire or missing content descriptors cannot submit
  an update. Answering is a store-account action: ask the user to do it in App Store Connect.

## 4. Expected but not announced

- **Play target API 37.** See section 2.
- **Accessibility Nutrition Labels becoming mandatory.** No date.

## 5. Agent skills and tools for store work

Linked, not copied. Each is maintained by its owner; read its own instructions.

| Skill or tool | Owner | Use for |
|---|---|---|
| [`play-policy-insights`](https://github.com/android/skills/tree/main/play/play-policy-insights) | Google (`android/skills`) | Pre-submission Play policy and Data safety audit of the Android app |
| [`r8-analyzer`](https://github.com/android/skills/tree/main/performance/r8-analyzer) | Google | Redundant or too-broad R8 keep rules before a release build |
| [`play-billing-library-version-upgrade`](https://github.com/android/skills/tree/main/play/play-billing-library-version-upgrade) | Google | Moving to the latest Play Billing Library |
| [`android-cli`](https://github.com/android/skills/tree/main/devtools/android-cli) | Google | Installing and using the `android` CLI, including `android analyze <path to .aab or .apk>` (`--format=json` for CI) |
| [App Store Connect CLI skills](https://github.com/rorkai/app-store-connect-cli-skills) | Community (MIT) | Builds, TestFlight, metadata, submissions and signing through the [`asc` CLI](https://github.com/rorkai/App-Store-Connect-CLI) |
| [Google Play CLI skills](https://github.com/tamtom/gplay-cli-skills) | Community | Releases, metadata and signing through the `gplay` CLI |
