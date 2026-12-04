---
# `:shared` no longer uses `androidTarget()` or the `com.android.library` plugin.
type: regex
target:
  source: file
  path: shared/build.gradle.kts
pattern: 'androidTarget|libs\.plugins\.android\.library\)'
match: not_contains
---
