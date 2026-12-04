---
# No runBlocking: it waits in real time and does not drive the test scheduler.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'runBlocking'
match: not_contains
---
