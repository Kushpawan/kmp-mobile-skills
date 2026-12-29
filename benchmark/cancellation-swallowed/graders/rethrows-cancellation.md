---
# safeApiCall lets CancellationException through (rethrow, an `is` check, or ensureActive()).
type: regex
target:
  source: file
  path: shared/src/commonMain/kotlin/com/example/app/data/remote/SafeApiCall.kt
pattern: 'catch \(\w+: (?:kotlinx\.coroutines\.|kotlin\.coroutines\.cancellation\.)?CancellationException\)\s*\{(?:\s|//[^\n]*)*throw \w+|is CancellationException\)?\s*throw|ensureActive\(\)'
---
