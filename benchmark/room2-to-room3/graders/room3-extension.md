---
# The Gradle extension is renamed to room3 { } (schemaDirectory is required).
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'room3\s*\{\s*schemaDirectory'
---
