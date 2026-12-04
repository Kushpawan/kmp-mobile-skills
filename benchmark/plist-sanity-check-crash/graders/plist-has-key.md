---
# Info.plist sets CADisableMinimumFrameDurationOnPhone to true, which Compose Multiplatform checks.
type: regex
target:
  source: file
  path: iosApp/iosApp/Info.plist
pattern: '<key>CADisableMinimumFrameDurationOnPhone</key>\s*<true\s*/>'
---
