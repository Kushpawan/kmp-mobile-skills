"""Tests for module_scan.py. Run: python3 -m unittest discover -s scripts/tests (from the skill dir)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import tempfile
import textwrap
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "module_scan.py"
spec = importlib.util.spec_from_file_location("module_scan", SCRIPT)
module_scan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module_scan)

CLEAN_MODULE = """
plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidKmpLibrary)
}
kotlin {
    android { namespace = "com.example.app.notes" }
    iosArm64()
    iosSimulatorArm64()
    sourceSets { commonMain.dependencies { implementation(compose.material3) } }
}
"""

LEGACY_MODULE = """
plugins {
    alias(libs.plugins.kotlinMultiplatform)
    alias(libs.plugins.androidLibrary)
    kotlin("native.cocoapods")
}
kotlin {
    androidTarget()
    iosX64()
    macosX64()
    watchosArm32()
    sourceSets { commonMain.dependencies { implementation(compose.material) } }
}
android {
    libraryVariants.all { }
}
"""


class ScanTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def write(self, rel: str, text: str) -> None:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(textwrap.dedent(text), encoding="utf-8")

    def signals(self) -> set[str]:
        return {f["signal"] for f in module_scan.scan(self.root)["findings"]}

    def test_should_reportNothing_when_moduleUsesModernSetup(self) -> None:
        self.write("feature/notes/build.gradle.kts", CLEAN_MODULE)
        self.write("gradle.properties", "android.newDsl=true\nandroid.builtInKotlin=true\n")
        report = module_scan.scan(self.root)
        self.assertEqual(report["findings"], [])
        self.assertEqual(report["agp10_flags_enabled"], ["builtInKotlin", "newDsl"])

    def test_should_flagKotlin25AndLegacySignals_when_moduleUsesDeprecatedSetup(self) -> None:
        self.write("shared/build.gradle.kts", LEGACY_MODULE)
        self.assertTrue({
            "androidTarget-with-android-plugin", "removed-apple-target", "iosX64-target",
            "cocoapods-plugin", "material2-dependency", "legacy-variant-api",
        } <= self.signals())

    def test_should_notFlagAndroidTarget_when_noAndroidLibraryPluginApplied(self) -> None:
        self.write("shared/build.gradle.kts", "kotlin {\n    androidTarget()\n}\n")
        self.assertNotIn("androidTarget-with-android-plugin", self.signals())

    def test_should_flagOptOuts_when_gradlePropertiesDisableAgp10Behaviour(self) -> None:
        self.write("gradle.properties", "android.newDsl=false\nandroid.builtInKotlin=false\nandroid.newDsl.optOut=:lib\n")
        found = [f["signal"] for f in module_scan.scan(self.root)["findings"]]
        self.assertEqual(found.count("newDsl-opt-out"), 2)
        self.assertIn("builtInKotlin-opt-out", found)

    def test_should_flagMaterial2Import_when_notIconsPackage(self) -> None:
        self.write("src/commonMain/kotlin/A.kt", "import androidx.compose.material.Button\n")
        self.write("src/commonMain/kotlin/B.kt", "import androidx.compose.material.icons.Icons\nimport androidx.compose.material3.Text\n")
        hits = [f for f in module_scan.scan(self.root)["findings"] if f["signal"] == "material2-import"]
        self.assertEqual([f["file"] for f in hits], ["src/commonMain/kotlin/A.kt"])

    def test_should_ignoreFiles_when_insideBuildDirectory(self) -> None:
        self.write("shared/build/generated/build.gradle.kts", LEGACY_MODULE)
        self.assertEqual(module_scan.scan(self.root)["findings"], [])

    def test_should_skipCommentedLines_when_signalIsCommentedOut(self) -> None:
        self.write("shared/build.gradle.kts", "kotlin {\n    // macosX64()\n}\n")
        self.assertEqual(module_scan.scan(self.root)["findings"], [])

    def test_should_printJson_when_runFromCommandLine(self) -> None:
        self.write("shared/build.gradle.kts", LEGACY_MODULE)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module_scan.main(["--root", str(self.root)])
        self.assertEqual(code, 0)
        report = json.loads(out.getvalue())
        self.assertIn("kotlin25", report["counts"])
        self.assertTrue(all(f["check"] == "C9" for f in report["findings"]))

    def test_should_exitTwo_when_rootIsMissing(self) -> None:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = module_scan.main(["--root", str(self.root / "missing")])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
