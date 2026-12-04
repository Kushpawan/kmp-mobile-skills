#!/usr/bin/env bash
# Reference fix: Room 3 coordinates, plugin and extension, and the androidx.room3 package.
set -euo pipefail
cat > gradle/libs.versions.toml <<'TOML'
[versions]
kotlin = "2.5.0"
agp = "9.4.1"
ksp = "2.3.15"
room3 = "3.0.3"
sqlite = "2.7.1"

[libraries]
androidx-room3-runtime = { module = "androidx.room3:room3-runtime", version.ref = "room3" }
androidx-room3-compiler = { module = "androidx.room3:room3-compiler", version.ref = "room3" }
androidx-sqlite-bundled = { module = "androidx.sqlite:sqlite-bundled", version.ref = "sqlite" }

[plugins]
kotlin-multiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
android-kotlin-multiplatform-library = { id = "com.android.kotlin.multiplatform.library", version.ref = "agp" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
androidx-room3 = { id = "androidx.room3", version.ref = "room3" }
TOML
sed -i.bak -e 's/libs\.plugins\.androidx\.room)/libs.plugins.androidx.room3)/' \
    -e 's/libs\.androidx\.room\.runtime/libs.androidx.room3.runtime/' \
    -e 's/libs\.androidx\.room\.compiler/libs.androidx.room3.compiler/' \
    -e 's/^room {/room3 {/' shared/build.gradle.kts
rm -f shared/build.gradle.kts.bak
find shared/src -name '*.kt' | while read -r f; do
    sed -i.bak 's/androidx\.room\./androidx.room3./g' "$f"
    rm -f "$f.bak"
done
