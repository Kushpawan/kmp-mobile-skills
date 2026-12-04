#!/usr/bin/env bash
# Reference fix: the xcode-27 runner with Xcode pinned, and no Intel job.
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path(".github/workflows/ci.yml")
s = p.read_text()
s = s[: s.index("  ios-intel:")].rstrip() + "\n"
s = s.replace(
    "  ios:\n    runs-on: macos-15\n    steps:\n      - uses: actions/checkout@v6\n",
    "  ios:\n    runs-on: xcode-27\n    steps:\n      - uses: actions/checkout@v6\n"
    "      - uses: maxim-lobanov/setup-xcode@v1\n        with:\n          xcode-version: '27.0'\n",
)
p.write_text(s)
PY
