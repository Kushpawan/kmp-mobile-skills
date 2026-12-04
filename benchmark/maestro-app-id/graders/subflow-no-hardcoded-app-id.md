---
# The subflow does not pin the Android applicationId either.
type: regex
target:
  source: file
  path: .maestro/subflows/add_note.yaml
pattern: 'appId:\s*["'']?com\.example\.app'
match: not_contains
---
