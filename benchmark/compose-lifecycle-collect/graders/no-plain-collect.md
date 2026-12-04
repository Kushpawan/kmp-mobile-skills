---
# No lifecycle-unaware collectAsState() left on the ViewModel flow.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/app/ui/notes/NotesScreen.kt
pattern: '\.collectAsState\('
match: not_contains
---
