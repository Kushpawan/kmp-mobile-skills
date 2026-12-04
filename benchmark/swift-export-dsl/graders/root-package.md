---
# flattenPackage became rootPackage with the same package.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'rootPackage\s*=\s*"com\.example\.app"'
---
