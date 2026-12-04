---
# The Android host root sets testTagsAsResourceId = true.
type: regex
target:
  source: file
  path: androidApp/src/main/kotlin/com/example/app/MainActivity.kt
pattern: 'testTagsAsResourceId\s*=\s*true'
---
