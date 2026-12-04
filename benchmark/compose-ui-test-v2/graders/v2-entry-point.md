---
# The new test uses the v2 runComposeUiTest (Compose Multiplatform 1.11+), not the deprecated v1.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/counter/CounterScreenUiTest.kt
pattern: 'import androidx\.compose\.ui\.test\.v2\.runComposeUiTest'
---
