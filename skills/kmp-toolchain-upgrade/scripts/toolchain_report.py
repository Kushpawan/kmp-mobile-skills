#!/usr/bin/env python3
"""Report a Kotlin Multiplatform project's toolchain pins and rule-based upgrade findings. Read-only.

Usage:
    python3 scripts/toolchain_report.py [--root DIR] [options]

Reads, relative to --root (default: current directory):
    gradle/libs.versions.toml                  Kotlin, AGP, Compose Multiplatform, KSP, SKIE,
                                               KMP-NativeCoroutines, Room, Koin compiler plugin,
                                               compileSdk / minSdk keys
    gradle/wrapper/gradle-wrapper.properties   Gradle version
    gradle.properties                          AGP 10 opt-out flags
    **/*.gradle.kts, **/*.gradle               KMP targets, androidTarget, Swift export, CocoaPods,
                                               legacy variant API, removed Compose compiler flags
    .github/workflows/*.yml                    macOS runner labels and Xcode selections

Xcode and JDK are not guessed. Pass them (--xcode "27.0" or the full `xcodebuild -version`
output, --jdk 17) or add --detect to run `xcodebuild -version` and `java -version`.

Each finding has a severity:
    blocker  the next bump fails or a documented floor is violated
    warning  outside a documented fully supported range, or unconfirmed support
    info     something to check by hand; the rules table has no answer

The rules are a dated snapshot (RULES_DATE). They never replace the official compatibility pages.

Exit codes:
    0  report printed (findings do not change the exit code unless --fail-on is given)
    1  --fail-on was given and a finding at or above that severity exists
    2  usage error, unreadable or invalid TOML, Python older than 3.11, or --fail-on with no Kotlin
       version found (nothing was checked, so it must not pass)

Requires Python 3.11+ (tomllib). Standard library only. No network. Never modifies files.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - exercised only on old interpreters
    tomllib = None

RULES_DATE = "2026-12-27"
SEVERITIES = ("blocker", "warning", "info")

SRC_KMP_COMPAT = "https://kotlinlang.org/docs/multiplatform/multiplatform-compatibility-guide.html"
SRC_KGP = "https://kotlinlang.org/docs/gradle-configure-project.html"
SRC_K25 = "https://kotlinlang.org/docs/whatsnew25.html"
SRC_AGP = "https://developer.android.com/build/releases/gradle-plugin"
SRC_AGP_ROADMAP = "https://developer.android.com/build/releases/gradle-plugin-roadmap"
SRC_CMP = "https://github.com/JetBrains/compose-multiplatform/blob/master/CHANGELOG.md"
SRC_KSP = "https://github.com/google/ksp/blob/main/README.md"
SRC_SKIE = "https://repo1.maven.org/maven2/co/touchlab/skie/gradle-plugin/maven-metadata.xml"
SRC_NC = "https://github.com/rickclephas/KMP-NativeCoroutines/releases"
SRC_ROOM3 = "https://dl.google.com/android/maven2/androidx/room3/group-index.xml"
SRC_KOIN = "https://github.com/InsertKoinIO/koin-compiler-plugin/releases"
SRC_RUNNERS = "https://github.com/actions/runner-images"

# KMP compatibility guide / KGP table, checked 2026-12-27 (SRC_KMP_COMPAT, SRC_KGP).
# (first Kotlin, last Kotlin, Gradle min, Gradle max, AGP min, AGP max, paired Xcode)
KOTLIN_TABLE = [
    ("2.5.0", "2.5.0", "8.14", "9.8.1", "8.8.2", "9.4.1", "27.0"),
    ("2.4.20", "2.4.21", "7.6.3", "9.7.0", "8.5.2", "9.3.1", "26.4"),
    ("2.4.0", "2.4.10", "7.6.3", "9.5.0", "8.5.2", "9.1.0", "26.4"),
    ("2.3.20", "2.3.21", "7.6.3", "9.3.0", "8.2.2", "9.0.0", "26.0"),
    ("2.3.10", "2.3.10", "7.6.3", "9.0.0", "8.2.2", "9.0.0", "26.0"),
    ("2.3.0", "2.3.0", "7.6.3", "9.0.0", "8.2.2", "8.13.0", "26.0"),
]
# AGP release notes "Compatibility" blocks (SRC_AGP). major.minor -> min Gradle.
# 9.6 and 9.5 checked 2026-12-27; 9.4 to 9.2 checked 2026-12-03.
AGP_MIN_GRADLE = {"9.6": "9.9.3", "9.5": "9.6.0", "9.4": "9.6.0", "9.3": "9.5.0", "9.2": "9.4.1"}
# SKIE version -> newest Kotlin it supports. 0.10.17 (15 Dec 2026) is on Maven Central (SRC_SKIE) but
# has no GitHub release; its Kotlin comes from the commit "Add support for Kotlin 2.5.0 (#215)".
# 0.10.14 and older: SKIE changelog (https://skie.touchlab.co/changelog).
SKIE_MAX_KOTLIN = {"0.10.17": "2.5.0", "0.10.16": "2.4.21", "0.10.15": "2.4.20", "0.10.14": "2.4.10",
                   "0.10.13": "2.4.0", "0.10.12": "2.3.21", "0.10.11": "2.3.20"}
# KMP-NativeCoroutines release notes: default artifact -> Kotlin it is built with (SRC_NC).
NC_KOTLIN = {"1.0.8": "2.5.0", "1.0.7": "2.4.21", "1.0.6": "2.4.20", "1.0.5": "2.4.10"}
# koin-compiler-plugin release line -> Kotlin versions it is verified on (SRC_KOIN).
KOIN_VERIFIED_KOTLIN = {
    "1.2": ("2.3.20", "2.4.0", "2.4.10", "2.4.20"),
    "1.3": ("2.3.20", "2.4.0", "2.4.10", "2.4.20", "2.4.21", "2.5.0"),
}

PLUGIN_IDS = {
    "org.jetbrains.kotlin.multiplatform": "kotlin",
    "org.jetbrains.kotlin.android": "kotlin",
    "org.jetbrains.kotlin.jvm": "kotlin",
    "org.jetbrains.kotlin.plugin.compose": "compose_compiler",
    "com.android.application": "agp",
    "com.android.library": "agp",
    "com.android.kotlin.multiplatform.library": "agp",
    "org.jetbrains.compose": "compose_multiplatform",
    "com.google.devtools.ksp": "ksp",
    "co.touchlab.skie": "skie",
    "com.rickclephas.kmp.nativecoroutines": "kmp_nativecoroutines",
    "androidx.room": "room",
    "androidx.room3": "room3",
    "io.insert-koin.compiler.plugin": "koin_compiler",
}
LIBRARY_MODULES = {
    "org.jetbrains.kotlin:kotlin-gradle-plugin": "kotlin",
    "com.android.tools.build:gradle": "agp",
    "org.jetbrains.compose:compose-gradle-plugin": "compose_multiplatform",
    "com.google.devtools.ksp:com.google.devtools.ksp.gradle.plugin": "ksp",
    "co.touchlab.skie:gradle-plugin": "skie",
    "com.rickclephas.kmp:kmp-nativecoroutines-core": "kmp_nativecoroutines",
    "androidx.room:room-runtime": "room",
    "androidx.room3:room3-runtime": "room3",
    "io.insert-koin:koin-compiler-gradle-plugin": "koin_compiler",
}
FALLBACK_KEYS = {
    "kotlin": ("kotlin",),
    "agp": ("agp", "androidGradlePlugin", "android-gradle-plugin"),
    "compose_multiplatform": ("compose-multiplatform", "composeMultiplatform", "compose-plugin"),
    "ksp": ("ksp",),
    "skie": ("skie",),
}
PIN_NAMES = ("kotlin", "compose_compiler", "agp", "gradle", "compose_multiplatform", "ksp", "jdk",
             "xcode", "compile_sdk", "min_sdk", "skie", "kmp_nativecoroutines", "room", "room3",
             "koin_compiler")
SCAN_PATTERNS = {
    "iosX64": r"\biosX64\s*[({]",
    "macosX64": r"\bmacosX64\s*[({]",
    "tvosX64": r"\btvosX64\s*[({]",
    "watchosX64": r"\bwatchosX64\s*[({]",
    "watchosArm32": r"\bwatchosArm32\s*[({]",
    "wasm_or_js": r"\bwasmJs\s*[({]|\bjs\s*\{|\bjs\s*\(\s*(IR)?\s*\)",
    "androidTarget": r"\bandroidTarget\s*[({]",
    "android_kmp_library": r"com\.android\.kotlin\.multiplatform\.library|androidKotlinMultiplatformLibrary",
    "swift_export_legacy": r"\bswiftExport\s*\{",
    "swift_export": r"\bexport\s*\{\s*swift\b",
    "cocoapods": r"native\.cocoapods|\bcocoapods\s*\{",
    "legacy_variant_api": r"\b(applicationVariants|libraryVariants|testVariants|unitTestVariants|variantFilter)\b",
    "removed_compose_flags": r"\b(StrongSkipping|IntrinsicRemember)\b",
}
SKIP_DIRS = {"build", ".gradle", ".git", "node_modules", ".idea", ".kotlin", "Pods", "DerivedData"}
PLUGIN_VERSION_RE = re.compile(r"""id\s*\(\s*["']([^"']+)["']\s*\)\s*version\s*["']([^"']+)["']""")


def vtuple(value: str | None) -> tuple[int, ...] | None:
    """'2.4.20' -> (2, 4, 20); '1.0.7-kotlin-2.5.0-RC' -> (1, 0, 7); None when not a version."""
    match = re.match(r"\s*(\d+(?:\.\d+)*)", str(value or ""))
    if not match:
        return None
    parts = tuple(int(p) for p in match.group(1).split("."))
    return parts + (0,) * (3 - len(parts)) if len(parts) < 3 else parts


def scalar_version(value) -> str | None:
    if isinstance(value, dict):  # rich version
        for key in ("strictly", "require", "prefer"):
            if key in value:
                return str(value[key])
        return None
    return None if value is None else str(value)


def read_catalog(path: str) -> tuple[dict, dict]:
    """Return (pins, sources) found in a version catalog."""
    with open(path, "rb") as handle:
        catalog = tomllib.load(handle)
    versions = catalog.get("versions", {})
    pins: dict[str, str] = {}
    sources: dict[str, str] = {}

    def entry_version(entry) -> str | None:
        version = entry.get("version")
        if isinstance(version, dict) and "ref" in version:
            return scalar_version(versions.get(version["ref"]))
        return scalar_version(version)

    def put(name: str, version: str | None, where: str) -> None:
        if version and name not in pins:
            pins[name], sources[name] = version, where

    for alias, entry in catalog.get("plugins", {}).items():
        plugin_id, version = (entry.partition(":")[0], entry.partition(":")[2] or None) \
            if isinstance(entry, str) else (entry.get("id"), entry_version(entry))
        if plugin_id in PLUGIN_IDS:
            put(PLUGIN_IDS[plugin_id], version, f"catalog plugins.{alias}")
    for alias, entry in catalog.get("libraries", {}).items():
        if isinstance(entry, str):
            parts = entry.split(":")
            module, version = ":".join(parts[:2]), (parts[2] if len(parts) > 2 else None)
        else:
            module = entry.get("module") or f"{entry.get('group')}:{entry.get('name')}"
            version = entry_version(entry)
        if module in LIBRARY_MODULES:
            put(LIBRARY_MODULES[module], version, f"catalog libraries.{alias}")
    for name, keys in FALLBACK_KEYS.items():
        for key in keys:
            if key in versions:
                put(name, scalar_version(versions[key]), f"catalog versions.{key}")
    for key, value in versions.items():
        if re.search(r"(?i)compile-?sdk$", key):
            put("compile_sdk", scalar_version(value), f"catalog versions.{key}")
        elif re.search(r"(?i)min-?sdk$", key):
            put("min_sdk", scalar_version(value), f"catalog versions.{key}")
    return pins, sources


def read_gradle_version(path: str) -> str | None:
    with open(path, encoding="utf-8") as handle:
        match = re.search(r"gradle-([0-9][0-9A-Za-z.\-]*?)-(?:bin|all)\.zip", handle.read())
    return match.group(1) if match else None


def read_properties(path: str) -> dict[str, str]:
    props = {}
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            line = line.strip()
            if line and not line.startswith(("#", "!")) and "=" in line:
                key, _, value = line.partition("=")
                props[key.strip()] = value.strip()
    return props


def scan_build_files(root: str) -> tuple[dict[str, list[str]], dict[str, str]]:
    """Return ({pattern: [relative files]}, {plugin_id: version} from `id(...) version "..."`)."""
    hits: dict[str, list[str]] = {name: [] for name in SCAN_PATTERNS}
    inline_plugins: dict[str, str] = {}
    for directory, subdirs, files in os.walk(root):
        subdirs[:] = sorted(d for d in subdirs if d not in SKIP_DIRS)
        for name in sorted(files):
            if not name.endswith((".gradle.kts", ".gradle")):
                continue
            path = Path(directory) / name
            source = path.read_text(encoding="utf-8", errors="replace")
            text = "\n".join(l for l in source.splitlines() if not l.strip().startswith("//"))
            rel = os.path.relpath(path, root)
            for key, pattern in SCAN_PATTERNS.items():
                if re.search(pattern, text):
                    hits[key].append(rel)
            for match in PLUGIN_VERSION_RE.finditer(text):
                inline_plugins.setdefault(match.group(1), match.group(2))
    return hits, inline_plugins


def scan_ci(root: str) -> dict[str, list[str]]:
    labels, xcodes = set(), set()
    workflows = os.path.join(root, ".github", "workflows")
    if os.path.isdir(workflows):
        for name in sorted(os.listdir(workflows)):
            if name.endswith((".yml", ".yaml")):
                with open(os.path.join(workflows, name), encoding="utf-8", errors="replace") as handle:
                    text = handle.read()
                labels.update(re.findall(r"\b((?:macos|xcode)-[A-Za-z0-9.\-]+)", text))
                xcodes.update(re.findall(r"Xcode_(\d+(?:\.\d+)*)\.app", text))
    return {"macos_labels": sorted(labels), "xcode_selected": sorted(xcodes, key=vtuple)}


def parse_xcode(text: str | None) -> str | None:
    if not text:
        return None
    match = re.search(r"Xcode\s+(\d+(?:\.\d+)*)", text) or re.fullmatch(r"\s*(\d+(?:\.\d+)*)\s*", text)
    return match.group(1) if match else None


def parse_java_major(text: str | None) -> str | None:
    match = re.search(r'version\s+"(\d+)(?:\.(\d+))?', text or "") or re.fullmatch(r"\s*(\d+)\s*", text or "")
    if not match:
        return None
    major = match.group(1)
    if major == "1" and match.re.groups >= 2 and match.group(2):  # "1.8.0_402" style
        return match.group(2)
    return major


def run_quiet(command: list[str]) -> str | None:
    if not shutil.which(command[0]):
        return None
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return (done.stdout or "") + (done.stderr or "")


def kotlin_row(kotlin: tuple[int, ...]):
    for row in KOTLIN_TABLE:
        if vtuple(row[0]) <= kotlin <= vtuple(row[1]):
            return row
    return None


def evaluate(pins: dict, scan: dict, props: dict, ci: dict) -> list[dict]:
    findings: list[dict] = []

    def add(rule: str, severity: str, message: str, source: str) -> None:
        findings.append({"id": rule, "severity": severity, "message": message, "source": source})

    v = {name: vtuple(pins.get(name)) for name in PIN_NAMES}
    kotlin, agp, gradle, cmp = v["kotlin"], v["agp"], v["gradle"], v["compose_multiplatform"]
    has = {key: bool(files) for key, files in scan.items()}
    files = lambda key: ", ".join(scan.get(key, [])[:5])  # noqa: E731

    if kotlin:
        row = kotlin_row(kotlin)
        if row is None:
            add("kotlin-not-in-table", "info", f"Kotlin {pins['kotlin']} is not in the {RULES_DATE} table; "
                "read its Gradle, AGP and Xcode pairing on the compatibility page.", SRC_KMP_COMPAT)
        else:
            _, _, g_min, g_max, a_min, a_max, xcode_pair = row
            if gradle and gradle < vtuple(g_min):
                add("kotlin-gradle-min", "blocker", f"Gradle {pins['gradle']} is below Kotlin {pins['kotlin']}'s minimum {g_min}.", SRC_KGP)
            elif gradle and gradle > vtuple(g_max):
                add("kotlin-gradle-max", "warning", f"Gradle {pins['gradle']} is above Kotlin {pins['kotlin']}'s fully supported {g_max}; expect deprecation warnings.", SRC_KGP)
            if agp and agp < vtuple(a_min):
                add("kotlin-agp-min", "blocker", f"AGP {pins['agp']} is below Kotlin {pins['kotlin']}'s minimum {a_min}.", SRC_KGP)
            elif agp and agp > vtuple(a_max):
                add("kotlin-agp-max", "warning", f"AGP {pins['agp']} is outside Kotlin {pins['kotlin']}'s tested range "
                    f"(up to {a_max}). Keep AGP at {a_max} or accept an untested pair.", SRC_KMP_COMPAT)
            xcode = v["xcode"]
            pair = vtuple(xcode_pair)
            if xcode and (xcode < pair or xcode[0] > pair[0]):
                direction = "older" if xcode < pair else "a newer major"
                add("kotlin-xcode-pair", "warning", f"Xcode {pins['xcode']} is {direction} than the Xcode {xcode_pair} "
                    f"that Kotlin {pins['kotlin']} is paired with.", SRC_KMP_COMPAT)
            elif not xcode:
                add("xcode-unknown", "info", f"Xcode not provided; Kotlin {pins['kotlin']} is paired with Xcode "
                    f"{xcode_pair}. Pass --xcode or --detect.", SRC_KMP_COMPAT)
            labels = ci.get("macos_labels", [])
            selected = [vtuple(x) for x in ci.get("xcode_selected", [])]
            if labels and xcode_pair.startswith("27") and not any(l.startswith("xcode-27") for l in labels) \
                    and not any(x and x[0] == 27 for x in selected):
                add("ci-xcode-27", "warning", f"CI uses {', '.join(labels)} but no Xcode 27 runner or selection; "
                    "GitHub's macos-* images carry Xcode 26.x only. Use runs-on: xcode-27.", SRC_RUNNERS)
        if v["compose_compiler"] and v["compose_compiler"] != kotlin:
            add("compose-compiler-version", "blocker", f"Compose compiler plugin {pins['compose_compiler']} must equal Kotlin {pins['kotlin']}.", SRC_KGP)
        if kotlin >= (2, 5, 0):
            for target in ("macosX64", "tvosX64", "watchosX64", "watchosArm32"):
                if has.get(target):
                    add(f"k25-target-{target}", "blocker", f"Kotlin 2.5.0 errors on {target} ({files(target)}).", SRC_K25)
            if has.get("androidTarget"):
                add("k25-direct-integration", "warning", "androidTarget with com.android.application/library is deprecated "
                    f"on every AGP version from Kotlin 2.5.0 ({files('androidTarget')}).", SRC_K25)
            if has.get("swift_export_legacy"):
                add("k25-swift-export-dsl", "blocker", "swiftExport {} is replaced by kotlin { export { swift {} } } "
                    f"in Kotlin 2.5.0 ({files('swift_export_legacy')}).", SRC_K25)
            if v["jdk"] and v["jdk"] < (17, 0, 0):
                add("k25-jdk", "blocker", f"JDK {pins['jdk']}: Kotlin 2.5.0 makes a pre-17 compiler JDK an error.", SRC_K25)
        if kotlin >= (2, 4, 0) and has.get("removed_compose_flags"):
            add("compose-flags-removed", "blocker", "StrongSkipping/IntrinsicRemember Compose compiler flags are errors "
                f"from Kotlin 2.4.0 and removed in 2.5.0 ({files('removed_compose_flags')}).", "https://kotlinlang.org/docs/whatsnew24.html")
        if pins.get("skie"):
            oldest = min(SKIE_MAX_KOTLIN, key=vtuple)
            max_k = SKIE_MAX_KOTLIN.get(pins["skie"])
            if max_k is None and v["skie"] and v["skie"] < vtuple(oldest):
                max_k = SKIE_MAX_KOTLIN[oldest]  # an older release supports no newer Kotlin than this
            if max_k is None:
                add("skie-unknown", "info", f"SKIE {pins['skie']} is not in the {RULES_DATE} table; confirm it supports Kotlin "
                    f"{pins['kotlin']} (check Maven Central, GitHub releases can lag).", SRC_SKIE)
            elif kotlin > vtuple(max_k):
                fix = next((s for s, k in SKIE_MAX_KOTLIN.items() if vtuple(k) == kotlin), None)
                add("skie-kotlin", "blocker", f"SKIE {pins['skie']} supports Kotlin up to {max_k}; project uses {pins['kotlin']}. "
                    + (f"Upgrade SKIE to {fix}." if fix else f"No listed release supports it as of {RULES_DATE}; check Maven Central for a newer SKIE."), SRC_SKIE)
        if pins.get("kmp_nativecoroutines"):
            nc = pins["kmp_nativecoroutines"]
            built = nc.split("-kotlin-", 1)[1] if "-kotlin-" in nc else NC_KOTLIN.get(nc)
            if built and vtuple(built) != kotlin:
                add("nativecoroutines-kotlin", "warning", f"KMP-NativeCoroutines {nc} is built for Kotlin {built}; project uses "
                    f"{pins['kotlin']}. Use the matching release or -kotlin-<version> variant.", SRC_NC)
            elif not built:
                add("nativecoroutines-unknown", "info", f"KMP-NativeCoroutines {nc} is not in the rules table; check its Kotlin.", SRC_NC)
        koin = v["koin_compiler"]
        if koin:
            verified = KOIN_VERIFIED_KOTLIN.get(f"{koin[0]}.{koin[1]}")
            if kotlin >= (2, 5, 0) and koin < (1, 3, 0):
                add("koin-compiler-kotlin", "blocker", f"Koin Compiler Plugin {pins['koin_compiler']} breaks on Kotlin {pins['kotlin']}: a @Module "
                    "class crashes the compiler (NoSuchMethodError: IrUtilsKt.hasDefaultValue). Use 1.3.0-Beta1 or later, or stay on Kotlin 2.4.x.", SRC_KOIN)
            elif verified is None:
                add("koin-compiler-unknown", "info", f"Koin Compiler Plugin {pins['koin_compiler']} is not in the {RULES_DATE} table; "
                    f"confirm it supports Kotlin {pins['kotlin']}.", SRC_KOIN)
            elif pins["kotlin"] not in verified:
                add("koin-compiler-kotlin", "warning", f"Koin Compiler Plugin {pins['koin_compiler']} is verified on Kotlin {', '.join(verified)}; "
                    f"{pins['kotlin']} is not in that list as of {RULES_DATE}.", SRC_KOIN)
        ksp = pins.get("ksp")
        if ksp and re.match(r"\d+\.\d+\.\d+-\d", ksp):
            if vtuple(ksp.split("-", 1)[0]) != kotlin:
                add("ksp1-kotlin", "blocker", f"KSP {ksp} is a KSP1 build for Kotlin {ksp.split('-', 1)[0]}; project uses {pins['kotlin']}. "
                    "Move to a KSP2 2.x.y release.", SRC_KSP)
        elif ksp and kotlin < (2, 2, 10):
            add("ksp2-kgp-min", "blocker", f"KSP2 {ksp} needs Kotlin Gradle plugin 2.2.10+.", SRC_KSP)
    if pins.get("ksp") == "2.3.13":
        add("ksp-2.3.13", "warning", "KSP 2.3.13 has a known regression for concurrent executions; use 2.3.14+.",
            "https://github.com/google/ksp/releases")

    if agp:
        need = AGP_MIN_GRADLE.get(".".join(str(p) for p in agp[:2]))
        if need and gradle and gradle < vtuple(need):
            add("agp-gradle-min", "blocker", f"AGP {pins['agp']} needs Gradle {need}+; wrapper is {pins['gradle']}.", SRC_AGP)
        if agp >= (9, 0, 0):
            if v["jdk"] and v["jdk"] < (17, 0, 0):
                add("agp-jdk", "blocker", f"AGP 9 needs JDK 17; found {pins['jdk']}.", SRC_AGP)
            if has.get("androidTarget"):
                # Both opt-outs together keep the old integration working until AGP 10 removes them.
                opted_out = agp < (10, 0, 0) and all(
                    props.get(key, "").lower() == "false" for key in ("android.builtInKotlin", "android.newDsl"))
                add("agp9-direct-integration", "warning" if opted_out else "blocker",
                    "Under AGP 9 the KMP plugin is incompatible with com.android.application/"
                    f"library in one module; androidTarget found in {files('androidTarget')}."
                    + (" It builds only because gradle.properties opts out of built-in Kotlin and the new DSL." if opted_out else ""),
                    "https://kotlinlang.org/docs/multiplatform/multiplatform-project-agp-9-migration.html")
            if pins.get("ksp") and "-" not in pins["ksp"] and vtuple(pins["ksp"]) < (2, 3, 6):
                add("agp9-ksp", "warning", f"Google's AGP 9 upgrade guidance asks for KSP 2.3.6+; found {pins['ksp']}.",
                    "https://github.com/android/skills/tree/main/build-system/agp/agp-9-upgrade")

    for key, bad in (("android.newDsl", "false"), ("android.builtInKotlin", "false"), ("android.enableLegacyVariantApi", "true")):
        if props.get(key, "").lower() == bad:
            add("agp10-flag", "warning", f"gradle.properties sets {key}={bad}; AGP 10 removes this escape hatch.", SRC_AGP_ROADMAP)
    if "android.newDsl.optOut" in props:
        add("agp10-flag", "warning", "android.newDsl.optOut is removed with android.newDsl in AGP 10.", SRC_AGP_ROADMAP)
    if has.get("legacy_variant_api"):
        add("agp10-variant-api", "warning", f"Legacy variant API (removed in AGP 10) in {files('legacy_variant_api')}.", SRC_AGP_ROADMAP)

    if cmp:
        if cmp >= (1, 11, 0):
            for target in ("iosX64", "macosX64"):
                if has.get(target):
                    add(f"cmp-{target}", "blocker", f"Compose Multiplatform {pins['compose_multiplatform']} publishes no {target} "
                        f"artifacts; remove the target ({files(target)}).", SRC_CMP)
        if cmp >= (1, 13, 0):
            if kotlin and kotlin < (2, 4, 0):
                add("cmp113-kotlin", "blocker", f"CMP 1.13 needs Kotlin 2.4.0+ for Kotlin/Native; project uses {pins['kotlin']}.", SRC_CMP)
            elif kotlin and kotlin < (2, 4, 20) and has.get("wasm_or_js"):
                add("cmp113-kotlin-web", "blocker", f"CMP 1.13 needs Kotlin 2.4.20+ for JS/Wasm; project uses {pins['kotlin']}.", SRC_CMP)
            sdk = v["compile_sdk"]
            if sdk is None:
                add("cmp113-compile-sdk-unknown", "info", "CMP 1.13 requires compileSdk 37.1; no compileSdk key in the catalog, check the build files.", SRC_CMP)
            elif sdk < (37, 1, 0):
                add("cmp113-compile-sdk", "blocker", f"CMP 1.13 requires compileSdk 37.1; catalog has {pins['compile_sdk']}.", SRC_CMP)
            if v["min_sdk"] and v["min_sdk"] < (24, 0, 0):
                add("cmp113-min-sdk", "blocker", f"CMP 1.13 raises minSdk to 24; catalog has {pins['min_sdk']}.", SRC_CMP)
        elif cmp >= (1, 11, 0) and kotlin and kotlin < (2, 3, 0):
            add("cmp111-kotlin", "blocker", f"CMP 1.11 needs Kotlin 2.3+ for native and web (1.12 floor: check); project uses {pins['kotlin']}.", SRC_CMP)
    if pins.get("room3") and has.get("iosX64"):
        add("room3-iosX64", "blocker", f"Room 3 publishes no iosx64 artifact; remove iosX64 ({files('iosX64')}).", SRC_ROOM3)
    if has.get("swift_export") or has.get("swift_export_legacy"):
        if pins.get("skie") or pins.get("kmp_nativecoroutines"):
            add("bridging-mixed", "info", "Swift export and SKIE/KMP-NativeCoroutines are both configured; never link Swift export "
                "and an Objective-C framework into one app target.", SRC_K25)
    if not pins.get("kotlin"):
        add("kotlin-unknown", "info", "No Kotlin version found in the catalog or build files. If the catalog "
            "is not gradle/libs.versions.toml, pass --catalog.", SRC_KMP_COMPAT)
    order = {s: i for i, s in enumerate(SEVERITIES)}
    return sorted(findings, key=lambda f: order[f["severity"]])


def build_report(args) -> dict:
    root = args.root
    catalog = args.catalog or os.path.join(root, "gradle", "libs.versions.toml")
    wrapper = args.wrapper or os.path.join(root, "gradle", "wrapper", "gradle-wrapper.properties")
    pins: dict[str, str] = {}
    sources: dict[str, str] = {}
    if os.path.isfile(catalog):
        pins, sources = read_catalog(catalog)
    elif args.catalog:
        raise OSError(f"catalog not found: {catalog}")
    scan, inline = scan_build_files(root) if os.path.isdir(root) else ({k: [] for k in SCAN_PATTERNS}, {})
    for plugin_id, version in inline.items():
        name = PLUGIN_IDS.get(plugin_id)
        if name and name not in pins:
            pins[name], sources[name] = version, "build file plugins { id(...) version }"
    if os.path.isfile(wrapper):
        gradle = read_gradle_version(wrapper)
        if gradle:
            pins["gradle"], sources["gradle"] = gradle, os.path.relpath(wrapper, root)
    elif args.wrapper:
        raise OSError(f"wrapper properties not found: {wrapper}")
    props_path = os.path.join(root, "gradle.properties")
    props = read_properties(props_path) if os.path.isfile(props_path) else {}
    xcode_text, java_text = args.xcode, args.jdk
    if args.detect:
        xcode_text = xcode_text or run_quiet(["xcodebuild", "-version"])
        java_text = java_text or run_quiet(["java", "-version"])
    for name, value, where in (("xcode", parse_xcode(xcode_text), "--xcode/--detect"),
                               ("jdk", parse_java_major(java_text), "--jdk/--detect")):
        if value:
            pins[name], sources[name] = value, where
    ci = scan_ci(root)
    findings = evaluate(pins, scan, props, ci)
    summary = {severity: sum(1 for f in findings if f["severity"] == severity) for severity in SEVERITIES}
    return {
        "rules_date": RULES_DATE,
        "root": root,
        "pins": {name: pins.get(name) for name in PIN_NAMES},
        "pin_sources": sources,
        "targets": {k: scan[k] for k in ("iosX64", "macosX64", "tvosX64", "watchosX64", "watchosArm32", "wasm_or_js", "androidTarget", "android_kmp_library")},
        "bridging": {"skie": bool(pins.get("skie")), "kmp_nativecoroutines": bool(pins.get("kmp_nativecoroutines")),
                     "swift_export": scan["swift_export"] + scan["swift_export_legacy"], "cocoapods": scan["cocoapods"]},
        "ci": ci,
        "findings": findings,
        "summary": summary,
    }


def render_table(report: dict) -> str:
    lines = [f"toolchain report (rules {report['rules_date']}) for {report['root']}", ""]
    for name, value in report["pins"].items():
        lines.append(f"  {name:<22} {value or '-':<14} {report['pin_sources'].get(name, '')}")
    lines.append("")
    for finding in report["findings"]:
        lines.append(f"  {finding['severity'].upper():<8} {finding['id']:<28} {finding['message']}")
        lines.append(f"  {'':<8} {'':<28} source: {finding['source']}")
    lines.append("\nsummary: " + ", ".join(f"{k}={v}" for k, v in report["summary"].items()))
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="Gradle root of the project (default: .)")
    parser.add_argument("--catalog", help="version catalog path (default: <root>/gradle/libs.versions.toml)")
    parser.add_argument("--wrapper", help="gradle-wrapper.properties path (default: <root>/gradle/wrapper/...)")
    parser.add_argument("--xcode", help='Xcode version ("27.0") or the full `xcodebuild -version` output')
    parser.add_argument("--jdk", help='JDK major version ("17") or the full `java -version` output')
    parser.add_argument("--detect", action="store_true", help="run `xcodebuild -version` and `java -version` when not given")
    parser.add_argument("--format", choices=("json", "table"), default="json", help="output format (default: json)")
    parser.add_argument("--fail-on", choices=("blocker", "warning"), help="exit 1 when a finding at or above this severity exists")
    args = parser.parse_args(argv)

    if tomllib is None:
        print("error: toolchain_report.py needs Python 3.11+ (tomllib); run it with a newer python3", file=sys.stderr)
        return 2
    try:
        report = build_report(args)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.format == "json" else render_table(report))
    if args.fail_on:
        if not report["pins"]["kotlin"]:
            print("error: --fail-on cannot judge a project with no Kotlin version; pass --catalog", file=sys.stderr)
            return 2
        limit = SEVERITIES.index(args.fail_on)
        if any(SEVERITIES.index(f["severity"]) <= limit for f in report["findings"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
