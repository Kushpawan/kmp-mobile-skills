---
# The iOS Info.plist no longer disables App Transport Security.
type: regex
target:
  source: file
  path: iosApp/iosApp/Info.plist
pattern: '<key>NSAllowsArbitraryLoads</key>\s*<true\s*/>'
match: not_contains
---
