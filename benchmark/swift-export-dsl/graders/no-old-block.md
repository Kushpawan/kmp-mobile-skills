---
# The deprecated swiftExport {} block is gone (both blocks together fail the build).
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'swiftExport\s*\{'
match: not_contains
---
