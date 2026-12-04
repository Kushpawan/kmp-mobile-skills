---
# Swift keeps `import Shared`.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'moduleName\s*=\s*"Shared"'
---
