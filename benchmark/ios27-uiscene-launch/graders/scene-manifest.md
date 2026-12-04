---
# Info.plist declares the UIKit scene manifest that the iOS 27 SDK requires.
type: regex
target:
  source: file
  path: iosApp/iosApp/Info.plist
pattern: '<key>UIApplicationSceneManifest</key>'
---
