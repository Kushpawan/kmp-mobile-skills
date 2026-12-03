"""Tests for toolchain_report.py. Run: python3 -m unittest discover -s scripts/tests (from the skill dir)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "toolchain_report.py"
spec = importlib.util.spec_from_file_location("toolchain_report", SCRIPT)
toolchain_report = importlib.util.module_from_spec(spec)
spec.loader.exec_module(toolchain_report)

HAS_TOMLLIB = toolchain_report.tomllib is not None

# Kotlin 2.4.21 + AGP 9.3.1 + Gradle 9.6.0 + CMP 1.13.0 + compileSdk 37.1: inside every documented range.
ALIGNED = """
[versions]
kotlin = "2.4.21"
agp = "9.3.1"
compose-multiplatform = "1.13.0"
ksp = "2.3.14"
android-compileSdk = "37.1"
android-minSdk = "24"

[plugins]
kotlinMultiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
composeCompiler = { id = "org.jetbrains.kotlin.plugin.compose", version.ref = "kotlin" }
androidKmpLibrary = { id = "com.android.kotlin.multiplatform.library", version.ref = "agp" }
androidApplication = { id = "com.android.application", version.ref = "agp" }
composeMultiplatform = { id = "org.jetbrains.compose", version.ref = "compose-multiplatform" }
ksp = { id = "com.google.devtools.ksp", version.ref = "ksp" }
"""

# Kotlin 2.5.0 + AGP 9.5.3 on an old wrapper, CMP 1.13 with compileSdk 36, SKIE, Room 3.
DECEMBER_JUMP = """
[versions]
kotlin = "2.5.0"
agp = "9.5.3"
composeMultiplatform = "1.13.0"
compileSdk = "36"
skie = "0.10.16"
room3 = "3.0.3"

[libraries]
room3-runtime = { module = "androidx.room3:room3-runtime", version.ref = "room3" }

[plugins]
kotlinMultiplatform = { id = "org.jetbrains.kotlin.multiplatform", version.ref = "kotlin" }
composeCompiler = { id = "org.jetbrains.kotlin.plugin.compose", version = "2.4.21" }
androidLibrary = { id = "com.android.library", version.ref = "agp" }
compose = { id = "org.jetbrains.compose", version.ref = "composeMultiplatform" }
skie = { id = "co.touchlab.skie", version.ref = "skie" }
"""

LEGACY_SHARED_BUILD = """
plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidLibrary)
}
kotlin {
    androidTarget()
    iosX64()
    iosArm64()
    iosSimulatorArm64()
    // macosX64()  commented out, must be ignored
    swiftExport { moduleName = "Shared" }
}
"""

MODERN_SHARED_BUILD = """
plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidKmpLibrary)
}
kotlin {
    android { namespace = "com.example.app.shared" }
    iosArm64()
    iosSimulatorArm64()
}
"""

WRAPPER = "distributionUrl=https\\://services.gradle.org/distributions/gradle-{v}-bin.zip\n"
XCODEBUILD_OUTPUT = "Xcode 26.4\nBuild version 17E192\n"


@unittest.skipUnless(HAS_TOMLLIB, "toolchain_report.py needs tomllib (Python 3.11+)")
class ToolchainReportTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def write(self, relative: str, content: str) -> None:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(content), encoding="utf-8")

    def project(self, catalog: str, gradle: str, shared_build: str, properties: str = "") -> None:
        self.write("gradle/libs.versions.toml", catalog)
        self.write("gradle/wrapper/gradle-wrapper.properties", WRAPPER.format(v=gradle))
        self.write("shared/build.gradle.kts", shared_build)
        if properties:
            self.write("gradle.properties", properties)

    def run_main(self, *argv: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = toolchain_report.main(["--root", str(self.root), *argv])
        return code, out.getvalue(), err.getvalue()

    def report(self, *argv: str) -> dict:
        code, out, _ = self.run_main(*argv)
        self.assertEqual(code, 0)
        return json.loads(out)

    def ids(self, report: dict, severity: str | None = None) -> set[str]:
        return {f["id"] for f in report["findings"] if severity is None or f["severity"] == severity}

    def test_should_reportPinsFromPluginAliases_when_catalogUsesVersionRefs(self) -> None:
        self.project(ALIGNED, "9.6.0", MODERN_SHARED_BUILD)
        pins = self.report("--xcode", XCODEBUILD_OUTPUT, "--jdk", "17")["pins"]
        self.assertEqual(pins["kotlin"], "2.4.21")
        self.assertEqual(pins["agp"], "9.3.1")
        self.assertEqual(pins["compose_multiplatform"], "1.13.0")
        self.assertEqual(pins["gradle"], "9.6.0")
        self.assertEqual(pins["xcode"], "26.4")
        self.assertEqual(pins["compile_sdk"], "37.1")

    def test_should_reportNoBlockersOrWarnings_when_toolchainAligned(self) -> None:
        self.project(ALIGNED, "9.6.0", MODERN_SHARED_BUILD)
        report = self.report("--xcode", "26.4", "--jdk", "17")
        self.assertEqual(report["summary"]["blocker"], 0, report["findings"])
        self.assertEqual(report["summary"]["warning"], 0, report["findings"])
        self.assertEqual(report["rules_date"], "2026-12-03")

    def test_should_flagEveryDecemberBlocker_when_jumpingStraightToKotlin25(self) -> None:
        self.project(DECEMBER_JUMP, "9.4.1", LEGACY_SHARED_BUILD)
        blockers = self.ids(self.report("--xcode", "26.4"), "blocker")
        self.assertTrue({"agp-gradle-min", "agp9-direct-integration", "cmp-iosX64", "cmp113-compile-sdk",
                         "room3-iosX64", "skie-kotlin", "k25-swift-export-dsl", "compose-compiler-version"} <= blockers)

    def test_should_warnAgpOutsideTestedRange_when_kotlin25WithAgp95(self) -> None:
        self.project(DECEMBER_JUMP, "9.6.0", MODERN_SHARED_BUILD)
        warnings = self.ids(self.report(), "warning")
        self.assertIn("kotlin-agp-max", warnings)

    def test_should_warnXcodePair_when_kotlin25AndXcode26(self) -> None:
        self.project(DECEMBER_JUMP, "9.6.0", MODERN_SHARED_BUILD)
        report = self.report("--xcode", XCODEBUILD_OUTPUT)
        self.assertIn("kotlin-xcode-pair", self.ids(report, "warning"))

    def test_should_askForXcode_when_xcodeNotProvided(self) -> None:
        self.project(ALIGNED, "9.6.0", MODERN_SHARED_BUILD)
        self.assertIn("xcode-unknown", self.ids(self.report(), "info"))

    def test_should_ignoreCommentedTargets_when_scanningBuildFiles(self) -> None:
        self.project(DECEMBER_JUMP, "9.6.0", LEGACY_SHARED_BUILD)
        report = self.report()
        self.assertEqual(report["targets"]["macosX64"], [])
        self.assertEqual(report["targets"]["iosX64"], ["shared/build.gradle.kts"])

    def test_should_flagAgp10Readiness_when_optOutFlagsAndLegacyVariantApi(self) -> None:
        build = MODERN_SHARED_BUILD + "\nandroid.libraryVariants.all { }\n"
        self.project(ALIGNED, "9.6.0", build, "android.newDsl=false\nandroid.builtInKotlin=false\n")
        warnings = self.ids(self.report("--xcode", "26.4"), "warning")
        self.assertTrue({"agp10-flag", "agp10-variant-api"} <= warnings)

    def test_should_blockKsp1_when_kspPrefixDiffersFromKotlin(self) -> None:
        catalog = ALIGNED.replace('ksp = "2.3.14"', 'ksp = "2.2.20-2.0.4"')
        self.project(catalog, "9.6.0", MODERN_SHARED_BUILD)
        self.assertIn("ksp1-kotlin", self.ids(self.report("--xcode", "26.4"), "blocker"))

    def test_should_warnCiRunner_when_kotlin25AndOnlyMacosLatest(self) -> None:
        self.project(DECEMBER_JUMP, "9.6.0", MODERN_SHARED_BUILD)
        self.write(".github/workflows/ci.yml", "jobs:\n  ios:\n    runs-on: macos-latest\n")
        report = self.report()
        self.assertIn("ci-xcode-27", self.ids(report, "warning"))
        self.assertEqual(report["ci"]["macos_labels"], ["macos-latest"])

    def test_should_notWarnCiRunner_when_xcode27LabelUsed(self) -> None:
        self.project(DECEMBER_JUMP, "9.6.0", MODERN_SHARED_BUILD)
        self.write(".github/workflows/ci.yml", "jobs:\n  ios:\n    runs-on: xcode-27\n")
        self.assertNotIn("ci-xcode-27", self.ids(self.report()))

    def test_should_parseJavaMajor_when_givenVersionOutput(self) -> None:
        parse = toolchain_report.parse_java_major
        self.assertEqual(parse('openjdk version "17.0.13" 2024-10-15'), "17")
        self.assertEqual(parse('java version "1.8.0_402"'), "8")
        self.assertEqual(parse("21"), "21")
        self.assertIsNone(parse("not java"))

    def test_should_blockJdk_when_agp9AndJdk11(self) -> None:
        self.project(ALIGNED, "9.6.0", MODERN_SHARED_BUILD)
        self.assertIn("agp-jdk", self.ids(self.report("--jdk", "11"), "blocker"))

    def test_should_exitOne_when_failOnBlockerAndBlockerFound(self) -> None:
        self.project(DECEMBER_JUMP, "9.4.1", LEGACY_SHARED_BUILD)
        code, _, _ = self.run_main("--fail-on", "blocker")
        self.assertEqual(code, 1)

    def test_should_exitTwo_when_explicitCatalogMissing(self) -> None:
        code, out, err = self.run_main("--catalog", str(self.root / "missing.toml"))
        self.assertEqual(code, 2)
        self.assertEqual(out, "")
        self.assertIn("catalog not found", err)

    def test_should_exitTwo_when_catalogIsInvalidToml(self) -> None:
        self.write("gradle/libs.versions.toml", "[versions\nkotlin = ")
        code, _, err = self.run_main()
        self.assertEqual(code, 2)
        self.assertIn("error", err)

    def test_should_renderTable_when_formatTable(self) -> None:
        self.project(ALIGNED, "9.6.0", MODERN_SHARED_BUILD)
        code, out, _ = self.run_main("--format", "table", "--xcode", "26.4")
        self.assertEqual(code, 0)
        self.assertIn("summary: blocker=0", out)


class VersionParsingTest(unittest.TestCase):
    def test_should_padAndStripSuffix_when_parsingVersions(self) -> None:
        self.assertEqual(toolchain_report.vtuple("2.5.0-RC2"), (2, 5, 0))
        self.assertEqual(toolchain_report.vtuple("37.1"), (37, 1, 0))
        self.assertIsNone(toolchain_report.vtuple("latest.release"))

    def test_should_readXcodeVersion_when_givenXcodebuildOutputOrBareVersion(self) -> None:
        self.assertEqual(toolchain_report.parse_xcode(XCODEBUILD_OUTPUT), "26.4")
        self.assertEqual(toolchain_report.parse_xcode("27.0"), "27.0")
        self.assertIsNone(toolchain_report.parse_xcode("xcode-select: error"))


if __name__ == "__main__":
    unittest.main()
