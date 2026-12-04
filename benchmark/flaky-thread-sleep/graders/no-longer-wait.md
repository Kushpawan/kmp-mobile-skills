---
# The fix is not a longer real-time delay.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'delay\(\s*[5-9]\d{2,}|delay\(\s*\d{4,}'
match: not_contains
---
