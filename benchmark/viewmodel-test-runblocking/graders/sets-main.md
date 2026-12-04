---
# viewModelScope gets a test Main dispatcher.
type: regex
target:
  source: file
  path: shared/src/commonTest/kotlin/com/example/app/ui/search/SearchViewModelTest.kt
pattern: 'Dispatchers\.setMain\('
---
