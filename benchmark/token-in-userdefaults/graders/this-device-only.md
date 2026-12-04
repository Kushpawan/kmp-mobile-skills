---
# A raw Keychain item uses a ThisDeviceOnly accessibility class (never syncs or restores elsewhere).
type: regex
target:
  source: file
  path: shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt
pattern: 'kSecAttrAccessible\w*ThisDeviceOnly|KeychainSettings'
---
