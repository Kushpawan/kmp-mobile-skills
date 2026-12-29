---
# The token is no longer written to NSUserDefaults. Reading and deleting the old value is a correct migration.
type: regex
target:
  source: file
  path: shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt
pattern: '(?:[dD]efaults|standardUserDefaults|NSUserDefaults\(\))\s*\.set(?:Object|Value)\(|setObject\(\s*token\b'
match: not_contains
---
