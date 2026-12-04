---
# The namespace survives the move.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'namespace = "com\.example\.shared"'
---
