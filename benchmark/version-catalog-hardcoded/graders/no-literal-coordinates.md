---
# No dependency is declared as a "group:artifact:version" string any more.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: '"[\w.-]+:[\w.-]+:\d'
match: not_contains
---
