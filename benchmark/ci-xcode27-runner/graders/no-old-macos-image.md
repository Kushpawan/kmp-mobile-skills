---
# No job still runs on an image without Xcode 27.
type: regex
target:
  source: file
  path: .github/workflows/ci.yml
pattern: 'runs-on:\s*macos-(?:15|latest)\b'
match: not_contains
---
