---
# No hardcoded Android applicationId left in the main flow.
type: regex
target:
  source: file
  path: .maestro/create_note.yaml
pattern: 'appId:\s*["'']?com\.example\.app'
match: not_contains
---
