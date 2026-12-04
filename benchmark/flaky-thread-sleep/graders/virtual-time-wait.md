---
# The test waits with virtual time or Turbine instead.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'advanceTimeBy|advanceUntilIdle|runCurrent|awaitItem'
---
