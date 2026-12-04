---
# The iOS token store no longer writes to NSUserDefaults.
type: regex
target:
  source: file
  path: shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt
pattern: 'NSUserDefaults'
match: not_contains
---
