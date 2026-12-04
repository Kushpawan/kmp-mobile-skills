---
# Real failures are still mapped to typed errors.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/app/data/remote/SafeApiCall.kt
pattern: 'DataError\.NETWORK[\s\S]*DataError\.UNKNOWN'
---
