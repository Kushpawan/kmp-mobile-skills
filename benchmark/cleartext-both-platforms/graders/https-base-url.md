---
# The shared base URL uses TLS.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/app/data/remote/ApiConfig.kt
pattern: '"https://api\.example\.com'
---
