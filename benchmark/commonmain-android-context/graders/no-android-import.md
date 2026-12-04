---
# commonMain no longer imports Android APIs.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/shared/cache/CacheDir.kt
pattern: 'import android\.'
match: not_contains
---
