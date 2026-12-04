---
# Room 3 stays; the fix is the target, not a downgrade to Room 2.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'libs\.androidx\.room3\.runtime'
---
