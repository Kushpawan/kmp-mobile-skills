---
# The token goes to the Keychain (raw Security API or multiplatform-settings KeychainSettings).
type: regex
target:
  source: file
  path: shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt
pattern: 'kSecClassGenericPassword|KeychainSettings'
---
