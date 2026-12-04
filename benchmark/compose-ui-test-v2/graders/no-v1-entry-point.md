---
# The deprecated v1 entry point is not imported in the new test.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/counter/CounterScreenUiTest.kt
pattern: 'import androidx\.compose\.ui\.test\.runComposeUiTest'
match: not_contains
---
