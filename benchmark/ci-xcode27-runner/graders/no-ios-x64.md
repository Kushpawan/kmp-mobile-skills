---
# The Intel simulator job is gone (no iosX64 target with Kotlin 2.5 and Compose Multiplatform 1.11+).
type: regex
target:
  source: file
  path: .github/workflows/ci.yml
pattern: 'iosX64|macos-15-intel'
match: not_contains
---
