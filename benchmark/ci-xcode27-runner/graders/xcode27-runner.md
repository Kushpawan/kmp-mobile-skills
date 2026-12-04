---
# Kotlin 2.5 needs Xcode 27, which GitHub ships only on the xcode-27 runner image.
type: regex
target:
  source: file
  path: .github/workflows/ci.yml
pattern: 'runs-on:\s*xcode-27'
---
