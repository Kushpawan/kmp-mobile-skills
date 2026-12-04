#!/usr/bin/env bash
# Reference fix: export { swift { } } with flattenPackage renamed to rootPackage.
set -euo pipefail
python3 - <<'PY'
from pathlib import Path
p = Path("shared/build.gradle.kts")
s = p.read_text()
old = s[s.index("    @OptIn(ExperimentalSwiftExportDsl::class)\n    swiftExport {"):s.index("    sourceSets")]
new = """    export {
        @OptIn(ExperimentalSwiftExportDsl::class)
        swift {
            moduleName = "Shared"
            rootPackage = "com.example.app"
            xcodeIntegration { }
        }
    }

"""
p.write_text(s.replace(old, new))
PY
