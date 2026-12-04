---
# The main flow takes its appId from an environment variable.
type: regex
target:
  source: file
  path: .maestro/create_note.yaml
pattern: 'appId:\s*\$\{\w+\}'
---
