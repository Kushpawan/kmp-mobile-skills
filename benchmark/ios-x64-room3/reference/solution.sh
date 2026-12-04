#!/usr/bin/env bash
# Reference fix: drop the Intel simulator target and everything wired to it.
set -euo pipefail
sed -i.bak -e '/iosX64()/d' -e '/val iosX64Main by getting/d' -e '/kspIosX64/d' shared/build.gradle.kts
rm -f shared/build.gradle.kts.bak
rm -rf shared/src/iosX64Main
