---
# The screen uses the multiplatform koinViewModel.
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/shared/profile/ProfileScreen.kt
pattern: 'import org\.koin\.compose\.viewmodel\.koinViewModel'
---
