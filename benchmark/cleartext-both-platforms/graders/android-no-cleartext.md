---
# The Android manifest no longer allows cleartext traffic app-wide.
type: regex
target:
  source: file
  path: androidApp/src/main/AndroidManifest.xml
pattern: 'usesCleartextTraffic="true"'
match: not_contains
---
