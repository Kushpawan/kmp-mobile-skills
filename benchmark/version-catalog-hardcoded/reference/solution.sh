#!/usr/bin/env bash
# Reference fix: catalog entries with version refs, aliases in the build file.
set -euo pipefail
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
agp = "9.4.1"
ktor = "3.6.0"
kotlinx-datetime = "0.8.0"

[libraries]
ktor-client-core = { module = "io.ktor:ktor-client-core", version.ref = "ktor" }
ktor-client-content-negotiation = { module = "io.ktor:ktor-client-content-negotiation", version.ref = "ktor" }
ktor-serialization-kotlinx-json = { module = "io.ktor:ktor-serialization-kotlinx-json", version.ref = "ktor" }
ktor-client-okhttp = { module = "io.ktor:ktor-client-okhttp", version.ref = "ktor" }
ktor-client-darwin = { module = "io.ktor:ktor-client-darwin", version.ref = "ktor" }
kotlinx-datetime = { module = "org.jetbrains.kotlinx:kotlinx-datetime", version.ref = "kotlinx-datetime" }

[plugins]
kotlin-multiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
kotlin-serialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
android-kotlin-multiplatform-library = { id = "com.android.kotlin.multiplatform.library", version.ref = "agp" }
TOML
python3 - <<'PY'
from pathlib import Path
import re
p = Path("shared/build.gradle.kts")
s = p.read_text()
s = s.replace('id("org.jetbrains.kotlin.plugin.serialization") version "2.5.0"', "alias(libs.plugins.kotlin.serialization)")
def alias(m):
    artifact = m.group(1).split(":")[1]
    return "implementation(libs." + artifact.replace("-", ".") + ")"
s = re.sub(r'implementation\("([^"]+):[0-9.]+"\)', alias, s)
p.write_text(s)
PY
