---
# The catalog adds JetBrains' multiplatform lifecycle-runtime-compose, not the Android-only androidx one.
type: regex
target:
  source: file
  path: gradle/libs.versions.toml
pattern: 'org\.jetbrains\.androidx\.lifecycle:lifecycle-runtime-compose'
---
