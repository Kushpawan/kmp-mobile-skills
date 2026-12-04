---
# The shared screen no longer imports the Android-only Koin Compose package.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/shared/profile/ProfileScreen.kt
pattern: 'org\.koin\.androidx'
match: not_contains
---
