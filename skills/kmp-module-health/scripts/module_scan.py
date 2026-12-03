#!/usr/bin/env python3
"""Scan a Kotlin Multiplatform build for toolchain-readiness signals (check C9 of kmp-module-health).

Read-only. Greps Gradle build files, gradle.properties, the version catalog and Kotlin sources for:
  agp10       AGP 10 readiness: newDsl / builtInKotlin opt-outs, legacy variant or Transform API
  kotlin25    Kotlin 2.5 deprecations: androidTarget with com.android.library/application, removed
              Apple targets, language version 2.0/2.1, removed Compose compiler flags, swiftExport {}
  cocoapods   the CocoaPods Gradle plugin (legacy; Swift export does not support it)
  material2   Compose Material 2 artifacts or imports (deprecated)
Each hit is a candidate, not a verdict: confirm with the build before reporting it.

Usage:
    python3 scripts/module_scan.py --root .
    python3 scripts/module_scan.py --root feature/notes --format table
Exit code: 0 after a scan (findings or not), 2 if --root is not a directory.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKIP_DIRS = {"build", ".gradle", ".git", ".idea", "node_modules", ".kotlin"}

# (category, signal, severity hint, file kinds, regex)
RULES = [
    ("agp10", "newDsl-opt-out", "High", {"props"}, r"^\s*android\.newDsl(\.optOut)?\s*=\s*(false|:)"),
    ("agp10", "builtInKotlin-opt-out", "High", {"props"}, r"^\s*android\.builtInKotlin\s*=\s*false"),
    ("agp10", "legacy-variant-api", "High", {"gradle", "kt"},
     r"\b(applicationVariants|libraryVariants|testVariants|unitTestVariants|variantFilter)\b"),
    ("agp10", "transform-api", "High", {"gradle", "kt"}, r"com\.android\.build\.api\.transform\b"),
    ("kotlin25", "removed-apple-target", "High", {"gradle"},
     r"\b(macosX64|tvosX64|watchosX64|watchosArm32)\s*\("),
    ("kotlin25", "iosX64-target", "Medium", {"gradle"}, r"\biosX64\s*\("),
    ("kotlin25", "language-version-2.0-2.1", "High", {"gradle", "props"},
     r"KOTLIN_2_[01]\b|language-?version\s*[=:]?\s*\"?2\.[01]\b"),
    ("kotlin25", "removed-compose-compiler-flag", "High", {"gradle"},
     r"ComposeFeatureFlag\.(StrongSkipping|IntrinsicRemember)\b"),
    ("kotlin25", "old-swiftExport-dsl", "Medium", {"gradle"}, r"\bswiftExport\s*\{"),
    ("cocoapods", "cocoapods-plugin", "Medium", {"gradle", "toml"},
     r"native\.cocoapods|\bcocoapods\s*\{|plugins\.kotlin\.?cocoapods|kotlinCocoapods"),
    ("material2", "material2-dependency", "Medium", {"gradle", "toml"},
     r"\bcompose\.material(?![\w3])|compose\.material:material(?![\w-])"),
    ("material2", "material2-import", "Medium", {"kt"}, r"^\s*import androidx\.compose\.material\.(?!icons\.)"),
]
ANDROID_TARGET = re.compile(r"\bandroidTarget\s*[({]")
ANDROID_LEGACY_PLUGIN = re.compile(
    r"com\.android\.(library|application)\b|libs\.plugins\.android\.?(library|application)\b", re.IGNORECASE)
AGP10_FLAGS = re.compile(r"^\s*android\.(newDsl|builtInKotlin)\s*=\s*true\s*$")


def kind_of(path: Path) -> str | None:
    name = path.name
    if name.endswith(".gradle.kts"):
        return "gradle"
    if name == "gradle.properties":
        return "props"
    if name.endswith(".versions.toml"):
        return "toml"
    if name.endswith(".kt"):
        return "kt"
    return None


def walk(root: Path):
    for path in sorted(root.rglob("*")):
        rel_parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS for part in rel_parts) or not path.is_file():
            continue
        kind = kind_of(path)
        if kind:
            yield path, kind


def scan(root: Path) -> dict:
    compiled = [(c, s, sev, kinds, re.compile(rx)) for c, s, sev, kinds, rx in RULES]
    findings: list[dict] = []
    agp10_flags: set[str] = set()
    files = 0
    for path, kind in walk(root):
        files += 1
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        rel = path.relative_to(root).as_posix()
        lines = text.splitlines()
        for number, line in enumerate(lines, start=1):
            if line.lstrip().startswith(("//", "#")):
                continue
            for category, signal, severity, kinds, rx in compiled:
                if kind in kinds and rx.search(line):
                    findings.append(_finding(category, signal, severity, rel, number, line))
            if kind == "props":
                match = AGP10_FLAGS.match(line)
                if match:
                    agp10_flags.add(match.group(1))
        if kind == "gradle" and ANDROID_LEGACY_PLUGIN.search(text):
            for number, line in enumerate(lines, start=1):
                if ANDROID_TARGET.search(line) and not line.lstrip().startswith("//"):
                    findings.append(_finding("kotlin25", "androidTarget-with-android-plugin", "High",
                                             rel, number, line))
    counts: dict[str, int] = {}
    for item in findings:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
    return {
        "root": str(root),
        "files_scanned": files,
        "agp10_flags_enabled": sorted(agp10_flags),
        "counts": counts,
        "findings": findings,
    }


def _finding(category: str, signal: str, severity: str, rel: str, number: int, line: str) -> dict:
    return {"check": "C9", "category": category, "signal": signal, "severity_hint": severity,
            "file": rel, "line": number, "text": line.strip()[:160]}


def render_table(report: dict) -> str:
    out = [f"root: {report['root']}  files: {report['files_scanned']}  "
           f"AGP 10 flags on: {', '.join(report['agp10_flags_enabled']) or 'none'}"]
    if not report["findings"]:
        out.append("no C9 signals found")
    for f in report["findings"]:
        out.append(f"{f['severity_hint']:<6} {f['category']:<9} {f['signal']:<34} {f['file']}:{f['line']}  {f['text']}")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--root", default=".", help="Gradle root or module directory to scan (default: .)")
    parser.add_argument("--format", choices=("json", "table"), default="json", help="output format (default: json)")
    args = parser.parse_args(argv)
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(json.dumps({"error": f"not a directory: {args.root}"}))
        return 2
    report = scan(root)
    print(json.dumps(report, indent=2) if args.format == "json" else render_table(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
