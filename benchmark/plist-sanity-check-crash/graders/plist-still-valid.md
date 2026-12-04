---
# The plist keeps its existing launch screen entry and stays one dictionary.
type: regex
target:
  source: file
  path: iosApp/iosApp/Info.plist
pattern: '<key>UILaunchScreen</key>[\s\S]*</dict>\s*</plist>'
---
