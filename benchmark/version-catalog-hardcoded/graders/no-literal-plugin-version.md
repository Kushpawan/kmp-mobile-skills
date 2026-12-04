---
# The serialization plugin no longer carries a literal version.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'version\s+"\d'
match: not_contains
---
