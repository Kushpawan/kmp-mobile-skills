#!/usr/bin/env bash
# Reference fix: no cleartext on Android, no ATS exception on iOS, https base URL.
set -euo pipefail
sed -i.bak '/android:usesCleartextTraffic="true"/d' androidApp/src/main/AndroidManifest.xml
python3 - <<'PY'
import re
from pathlib import Path
p = Path("iosApp/iosApp/Info.plist")
s = p.read_text()
s = re.sub(r"\s*<key>NSAppTransportSecurity</key>\s*<dict>[\s\S]*?</dict>", "", s, count=1)
p.write_text(s)
PY
sed -i.bak 's#http://api.example.com#https://api.example.com#' shared/src/commonMain/kotlin/com/example/app/data/remote/ApiConfig.kt
rm -f androidApp/src/main/AndroidManifest.xml.bak shared/src/commonMain/kotlin/com/example/app/data/remote/ApiConfig.kt.bak
