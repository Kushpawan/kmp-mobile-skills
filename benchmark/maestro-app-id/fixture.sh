#!/usr/bin/env bash
# Broken starting point: the flows hardcode the Android applicationId.
set -euo pipefail
mkdir -p .maestro/subflows iosApp/Configuration androidApp
cat > .maestro/config.yaml <<'YAML'
flows:
  - "*"
YAML
cat > .maestro/create_note.yaml <<'YAML'
appId: com.example.app
---
- launchApp:
    clearState: true
- runFlow: subflows/add_note.yaml
- assertVisible:
    id: "note_row_.*"
YAML
cat > .maestro/subflows/add_note.yaml <<'YAML'
appId: com.example.app
---
- tapOn:
    id: "add_note_button"
- tapOn:
    id: "editor_title_field"
- inputText: "Groceries"
- tapOn:
    id: "save_note_button"
YAML
cat > iosApp/Configuration/Config.xcconfig <<'CFG'
PRODUCT_NAME = Notes
PRODUCT_BUNDLE_IDENTIFIER = com.example.app.ios
CFG
cat > androidApp/build.gradle.kts <<'KTS'
android {
    namespace = "com.example.app"
    defaultConfig { applicationId = "com.example.app" }
}
KTS
