---
# Swift export is configured with the Kotlin 2.5 export { swift { } } DSL.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'export\s*\{[\s\S]*swift\s*\{'
---
