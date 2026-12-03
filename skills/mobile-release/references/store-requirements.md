# Store requirements (checked 2026-12-03)

Every date below was read from the linked primary source on **2026-12-03**. Store rules change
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
| Android developer verification | 30 Sep 2026 in Brazil, Indonesia, Singapore and Thailand; globally in 2027 | Certified devices in those countries block installs of apps from unverified developers, starting with participating stores. Play developers are verified through Play Console; other channels use the Android Developer Console. Users can still install unverified apps with ADB or an "advanced flow" | [Android Developers Blog](https://android-developers.googleblog.com/2026/03/android-developer-verification-rolling-out-to-all-developers.html), [Android Developer Console Help](https://support.google.com/android-developer-console/answer/16561738) |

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
| Age ratings | Answers required since 31 Jan 2026 | New tiers 13+, 16+ and 18+ join 4+ and 9+. Answer the updated questionnaire for each app in App Store Connect → App Information | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/), [Updated age ratings](https://developer.apple.com/news/?id=ks775ehf) |
| Social media questions | Required for submissions since September 2026 | The questionnaire asks whether the app redistributes, amplifies or lets users interact with user-generated content in a feed. It drives the Social Media content descriptor and iOS 27 Time Allowances | [Social media questions](https://developer.apple.com/news/?id=tlur8uvi) |
| New content descriptors | From 16 Nov 2026; every app by **12 Jan 2027** | Declare "Shared Location" and "Dating and Relationships" when you submit an update or edit the questionnaire. Dating and Relationships means a minimum rating of 18+ | [New content descriptors](https://developer.apple.com/news/?id=yxkh08us) |
| Required-reason APIs (privacy manifest) | 1 May 2024 | Uploads must declare approved reasons for listed APIs, including those used by third-party SDKs. Kotlin frameworks can call them; see `kmp-xcframework-distribution` | [Upcoming requirements](https://developer.apple.com/news/upcoming-requirements/) |
| Accessibility Nutrition Labels | Voluntary today, no date | Apple says labels will become required "over time" to submit new apps and updates. Claim a feature only if users can finish every common task with it | [Accessibility Nutrition Labels](https://developer.apple.com/help/app-store-connect/manage-app-accessibility/overview-of-accessibility-nutrition-labels) |

KMP notes:

- Kotlin 2.5.0 pairs with Xcode 27.0, and Kotlin 2.4.x with Xcode 26.4. Both meet the Xcode 26 rule.
  Release CI must run a matching Xcode on Apple-silicon runners.
- Kotlin/Native's default minimum iOS is 15.0 since Kotlin 2.4.0, and Compose Multiplatform 1.11+
  needs iOS 14. Both are above Apple's iOS 13 floor, so the floor rarely bites a KMP app.
- An app with an unanswered age-rating questionnaire or missing content descriptors cannot submit
  an update. Answering is a store-account action: ask the user to do it in App Store Connect.

## 4. Expected but not announced

- **Xcode 27 / iOS 27 SDK upload minimum.** Apple has raised the SDK minimum each spring (Xcode 26 on
  28 Apr 2026). A similar Xcode 27 rule in spring 2027 is likely, but on 2026-12-03 Apple's
  upcoming-requirements page shows no date. Say "expected, not announced" and check the page.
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
