#!/usr/bin/env bash
# Reference fix: put the key in the Info.plist file that Xcode merges into the built app.
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path("iosApp/iosApp/Info.plist")
s = p.read_text()
s = s.replace("<dict>\n", "<dict>\n\t<key>CADisableMinimumFrameDurationOnPhone</key>\n\t<true/>\n", 1)
p.write_text(s)
PY
