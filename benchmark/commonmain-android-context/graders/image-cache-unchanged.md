---
# ImageCache keeps calling cacheDir.path().
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/shared/cache/ImageCache.kt
pattern: 'cacheDir\.path\(\)'
---
