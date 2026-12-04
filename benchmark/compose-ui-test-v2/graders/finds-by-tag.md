---
# Nodes are found by their test tags.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/counter/CounterScreenUiTest.kt
pattern: 'onNodeWithTag\('
---
