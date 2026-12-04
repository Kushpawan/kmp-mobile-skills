---
# The iOS builder also moved to androidx.room3.
type: regex
target:
  source: file
  path: shared/src/iosMain/kotlin/com/example/shared/db/DatabaseBuilder.ios.kt
pattern: 'import androidx\.room3\.Room\b'
---
