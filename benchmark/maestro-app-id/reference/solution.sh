#!/usr/bin/env bash
# Reference fix: appId comes from -e APP_ID=... per platform.
set -euo pipefail
for f in .maestro/create_note.yaml .maestro/subflows/add_note.yaml; do
  sed -i.bak 's/^appId: com.example.app$/appId: ${APP_ID}/' "$f"
  rm -f "$f.bak"
done
