# iOS-side dependencies: SwiftPM, CocoaPods, Bundler

**Checked: 2026-12-03.** Sources: [SE-0509](https://github.com/swiftlang/swift-evolution/blob/main/proposals/0509-swift-sboms-via-swiftpm.md)
(status: Implemented, Swift 6.4), [Swift 6.4 release post](https://www.swift.org/blog/swift-6.4-released/),
[SwiftPM SBOM guide](https://docs.swift.org/latest/documentation/packagemanagerdocs/generatingsboms),
[Dependabot xcodeproj support](https://github.blog/changelog/2026-03-31-dependabot-now-supports-xcode-projects-using-swiftpm-with-xcodeproj-manifests),
[Dependabot supported ecosystems](https://docs.github.com/en/code-security/dependabot/ecosystems-supported-by-dependabot/supported-ecosystems-and-repositories),
[OSV-Scanner supported lockfiles](https://github.com/google/osv-scanner/blob/main/docs/supported_languages_and_lockfiles.md),
[CocoaPods trunk read-only plan](https://blog.cocoapods.org/CocoaPods-Specs-Repo/).

## Contents

1. [Where the pins live](#1-where-the-pins-live)
2. [Scanning Swift packages](#2-scanning-swift-packages)
3. [SwiftPM SBOM (Swift 6.4+)](#3-swiftpm-sbom-swift-64)
4. [Update bots for Swift](#4-update-bots-for-swift)
5. [CocoaPods](#5-cocoapods)
6. [Bundler and Fastlane](#6-bundler-and-fastlane)

## 1. Where the pins live

| Setup | Version rules | Resolved pins |
|---|---|---|
| Xcode project with package dependencies | `project.pbxproj` | `<App>.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved` |
| Xcode workspace | `project.pbxproj` of each project | `<App>.xcworkspace/xcshareddata/swiftpm/Package.resolved` |
| Swift package (`Package.swift`) | `Package.swift` | `Package.resolved` next to it |
| CocoaPods (often via the Kotlin CocoaPods Gradle plugin) | `Podfile` / podspec | `Podfile.lock` |

Commit every `Package.resolved` and `Podfile.lock`. A `.gitignore` that drops `Package.resolved` lets
each machine and CI resolve different versions, and leaves scanners and bots nothing to read.
`Package.resolved` pins each package to a version and a commit revision; review a revision change
on an unchanged version as carefully as a Gradle checksum mismatch.

## 2. Scanning Swift packages

OSV-Scanner's supported-lockfile list has no `Package.resolved` entry. The OSV **database** does
cover Swift packages under the `SwiftURL` ecosystem, keyed by repository URL without the scheme or
`.git` (for example `github.com/apple/swift-nio`). Options, best first:

1. **Dependabot alerts.** Dependabot lists security updates as supported for the `swift` ecosystem
   and, since 31 Mar 2026, discovers `Package.resolved` inside `.xcodeproj` / `.xcworkspace`
   bundles. Enable the dependency graph and Dependabot alerts in the repository settings.
2. **Query OSV directly** for each public pin. List the pins (Package.resolved format v2 or later;
   v1 files nest them under `object.pins` with `repositoryURL`):

   ```bash
   python3 -c 'import json,sys; d=json.load(sys.stdin); [print(p["location"], p["state"].get("version") or p["state"].get("revision")) for p in d["pins"]]' \
     < iosApp/iosApp.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved
   ```

   Then query one pin (strip `https://` and `.git` from the location):

   ```bash
   curl -s https://api.osv.dev/v1/query \
     -d '{"package":{"name":"github.com/apple/swift-nio","ecosystem":"SwiftURL"},"version":"2.29.0"}'
   ```

   This sends package names to osv.dev. Skip private packages: their names are internal data.
   A pin with only a revision (branch or commit dependency) cannot be matched by version; treat it as
   unscanned and say so.
3. **SBOM route (unverified).** OSV-Scanner reads CycloneDX SBOMs that use Package URLs. Whether it
   matches the components in a SwiftPM-generated SBOM is not documented; if you try it, compare its
   output with option 2 before relying on it.

## 3. SwiftPM SBOM (Swift 6.4+)

Works for anything with a `Package.swift` — for example a local Swift package that holds the iOS
app's feature code. JSON output, CycloneDX 1.7 or SPDX 3.0.

```bash
swift package generate-sbom --sbom-spec cyclonedx                       # package graph only, no build
swift build --build-system swiftbuild --sbom-spec cyclonedx             # most accurate: applies build-time conditions
swift build --build-system swiftbuild --product MyProduct --sbom-spec cyclonedx --sbom-output-dir sbom
```

- Default output directory: `<build output>/sboms`. `--sbom-filter package|product` narrows content;
  `--sbom-warning-only` turns SBOM failures into warnings (do not use it in a release job).
- `--sbom-spec` cannot be combined with `--target`.
- An Xcode project with no `Package.swift` is not covered by these commands. Record its packages from
  `Package.resolved` (section 1) and say the iOS SBOM is partial. Check the current Xcode release
  notes for built-in SBOM support before claiming there is none.
- The Kotlin framework that the iOS app embeds is described by the Gradle SBOM, not the SwiftPM one.
  Ship both, or say which half is missing.

## 4. Update bots for Swift

| Bot | `Package.swift` | `.xcodeproj` / `.xcworkspace` | Notes |
|---|---|---|---|
| Dependabot (`package-ecosystem: "swift"`) | Yes | Yes, since 31 Mar 2026 (GitHub Enterprise Server from 3.22) | Updates `Package.resolved` in place and respects `project.pbxproj` version rules. Private dependencies need a `git` registry with credentials in `dependabot.yml`; Swift registries are not supported |
| Renovate (`swift` manager) | Yes | No — its file pattern matches `Package.swift` only | Use Dependabot for Xcode-only projects, or update by hand |

## 5. CocoaPods

- OSV-Scanner does not list `Podfile.lock`, and Dependabot has no CocoaPods ecosystem. Renovate has a
  `cocoapods` manager that reads the `Podfile`.
- CocoaPods' maintainers planned to switch the trunk Specs repo to permanently read-only on
  2 Dec 2026: no new pods or versions after that. Existing pods keep installing, but a security fix
  published after the switch will not arrive through trunk.
- For each pod, check whether the library is also published as a Swift package. A finding in a pod
  with no SwiftPM release is a migration item for the user, not a version bump.
- In a KMP project the Kotlin CocoaPods Gradle plugin may generate the podspec and `Podfile`
  entries; change the Gradle `cocoapods { }` block, not the generated files.

## 6. Bundler and Fastlane

Fastlane runs with signing credentials, so its gems are part of the release supply chain. Commit
`Gemfile.lock`; OSV-Scanner reads it, and Dependabot supports `package-ecosystem: "bundler"`.
