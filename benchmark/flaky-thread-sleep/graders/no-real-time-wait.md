---
# The test no longer waits on a real dispatcher or thread.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'Thread\.sleep|withContext\(Dispatchers\.Default\)|Dispatchers\.IO'
match: not_contains
---
