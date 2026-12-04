---
# The old property name is not carried over.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'flattenPackage'
match: not_contains
---
