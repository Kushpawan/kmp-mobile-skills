---
# The test runs in runTest (virtual time).
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'runTest\b'
---
