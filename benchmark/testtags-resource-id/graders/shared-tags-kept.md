---
# The shared screen keeps its tags, so iOS ids do not change.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/app/App.kt
pattern: 'testTag\("(?:add_note_button|note_title_field)"\)'
match: count:2
---
