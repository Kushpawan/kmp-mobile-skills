---
# No Room 2 imports are left in the database class.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/shared/db/AppDatabase.kt
pattern: 'import androidx\.room\.'
match: not_contains
---
