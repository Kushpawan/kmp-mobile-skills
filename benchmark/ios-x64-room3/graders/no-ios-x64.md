---
# :shared no longer declares or wires the iosX64 target (Room 3 has no iosx64 artifacts).
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'iosX64|IosX64'
match: not_contains
---
