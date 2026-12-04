"""Tests for the link checker, the benchmark checker and the benchmark report (stdlib unittest, offline)."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import textwrap
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

SCRIPTS = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SCRIPTS))

import benchmark_report  # noqa: E402
import check_benchmark  # noqa: E402
import check_links  # noqa: E402
import sync_manifests  # noqa: E402


class FakeResponse:
    def __init__(self, status: int, body: dict | None = None) -> None:
        self.status = status
        self._body = json.dumps(body or {}).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self) -> "FakeResponse":
        return self

    def __exit__(self, *exc) -> None:
        return None


def opener_returning(status: int, body: dict | None = None):
    def opener(request, timeout=None):
        if status >= 400:
            raise urllib.error.HTTPError(request.full_url, status, "error", {}, io.BytesIO())
        return FakeResponse(status, body)
    return opener


class CheckLinksTest(unittest.TestCase):
    def test_should_pass_when_companion_exists_and_is_active(self) -> None:
        opener = opener_returning(200, {"full_name": "android/skills", "archived": False, "pushed_at": "2026-12-01"})
        self.assertEqual(check_links.check_companion("android/skills", opener)[0], "PASS")

    def test_should_fail_when_companion_is_archived(self) -> None:
        opener = opener_returning(200, {"full_name": "a/b", "archived": True})
        self.assertEqual(check_links.check_companion("a/b", opener), ("FAIL", "repository is archived"))

    def test_should_fail_when_companion_was_renamed(self) -> None:
        opener = opener_returning(200, {"full_name": "a/new-name", "archived": False})
        status, detail = check_links.check_companion("a/b", opener)
        self.assertEqual(status, "FAIL")
        self.assertIn("a/new-name", detail)

    def test_should_fail_when_companion_is_missing(self) -> None:
        self.assertEqual(check_links.check_companion("a/b", opener_returning(404))[0], "FAIL")

    def test_should_warn_not_fail_when_rate_limited(self) -> None:
        self.assertEqual(check_links.check_companion("a/b", opener_returning(403))[0], "WARN")

    def test_should_fail_link_on_404_and_warn_on_blocked_site(self) -> None:
        self.assertEqual(check_links.check_url("https://x.test/a", opener_returning(404))[0], "FAIL")
        self.assertEqual(check_links.check_url("https://x.test/a", opener_returning(403))[0], "WARN")
        self.assertEqual(check_links.check_url("https://x.test/a", opener_returning(200))[0], "PASS")

    def test_should_retry_with_get_when_head_fails(self) -> None:
        calls = []

        def opener(request, timeout=None):
            calls.append(request.get_method())
            if request.get_method() == "HEAD":
                raise urllib.error.HTTPError(request.full_url, 404, "error", {}, io.BytesIO())
            return FakeResponse(200)

        self.assertEqual(check_links.check_url("https://x.test/a", opener)[0], "PASS")
        self.assertEqual(calls, ["HEAD", "GET"])

    def test_should_skip_code_blocks_inline_code_and_placeholders_when_extracting(self) -> None:
        text = textwrap.dedent(
            """\
            See [docs](https://kotlinlang.org/docs/whatsnew25.html).
            Inline `https://inline.test/skip` and https://api.example.com/v1 and https://repo/$G/x.
            ```bash
            curl https://fenced.test/skip
            ```
            """
        )
        self.assertEqual(check_links.extract_urls(text), {"https://kotlinlang.org/docs/whatsnew25.html"})


CASE_PROMPT = textwrap.dedent(
    """\
    ---
    max_turns: 10
    allowed_tools: [Read, Edit, Skill]
    tags: [benchmark, demo-skill]
    ---

    Fix the greeting.
    """
)
CASE_GRADER = textwrap.dedent(
    """\
    ---
    # The greeting says hello.
    type: regex
    target:
      source: file
      path: greeting.txt
    pattern: 'hello'
    ---
    """
)


class CheckBenchmarkTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name)
        (root / "skills" / "demo-skill").mkdir(parents=True)
        (root / "skills" / "demo-skill" / "SKILL.md").write_text("---\nname: demo-skill\n---\n", encoding="utf-8")
        self.case = root / "benchmark" / "demo-case"
        (self.case / "graders").mkdir(parents=True)
        (self.case / "reference").mkdir()
        (self.case / "case.yaml").write_text("schema_version: \"1.1\"\nname: demo-case\ncontext:\n  scaffold_script: fixture.sh\n", encoding="utf-8")
        (self.case / "prompt.md").write_text(CASE_PROMPT, encoding="utf-8")
        (self.case / "fixture.sh").write_text("echo goodbye > greeting.txt\n", encoding="utf-8")
        (self.case / "reference" / "solution.sh").write_text("echo hello > greeting.txt\n", encoding="utf-8")
        (self.case / "graders" / "greets.md").write_text(CASE_GRADER, encoding="utf-8")
        self._patches = [
            mock.patch.object(check_benchmark, "BENCHMARK_DIR", root / "benchmark"),
            mock.patch.object(check_benchmark, "SKILLS_DIR", root / "skills"),
        ]
        for patcher in self._patches:
            patcher.start()

    def tearDown(self) -> None:
        for patcher in self._patches:
            patcher.stop()
        self._tmp.cleanup()

    def test_should_pass_when_fixture_fails_and_reference_fix_passes(self) -> None:
        self.assertEqual(check_benchmark.check_case(self.case), [])

    def test_should_fail_when_fixture_already_passes(self) -> None:
        (self.case / "fixture.sh").write_text("echo hello > greeting.txt\n", encoding="utf-8")
        problems = check_benchmark.check_case(self.case)
        self.assertTrue(any("already passes" in p for p in problems), problems)

    def test_should_fail_when_reference_fix_does_not_satisfy_graders(self) -> None:
        (self.case / "reference" / "solution.sh").write_text("echo hi > greeting.txt\n", encoding="utf-8")
        problems = check_benchmark.check_case(self.case)
        self.assertTrue(any("fails on the reference fix" in p for p in problems), problems)

    def test_should_fail_when_grader_is_paid(self) -> None:
        (self.case / "graders" / "judge.md").write_text("---\ntype: llm\ncriteria: 'Is it good'\n---\n", encoding="utf-8")
        problems = check_benchmark.check_case(self.case)
        self.assertTrue(any("not free" in p for p in problems), problems)

    def test_should_fail_when_prompt_does_not_tag_a_skill(self) -> None:
        (self.case / "prompt.md").write_text(CASE_PROMPT.replace("demo-skill", "no-such-skill"), encoding="utf-8")
        problems = check_benchmark.check_case(self.case)
        self.assertTrue(any("tags must include" in p for p in problems), problems)

    def test_should_fail_not_crash_when_regex_is_invalid(self) -> None:
        (self.case / "graders" / "greets.md").write_text(CASE_GRADER.replace("'hello'", "'hel(lo'"), encoding="utf-8")
        problems = check_benchmark.check_case(self.case)
        self.assertTrue(any("invalid regex" in p for p in problems), problems)

    def test_should_count_only_created_files_when_grading_file_exists(self) -> None:
        grader = {"type": "file_exists", "path": "src/iosMain/*.kt"}
        self.assertTrue(check_benchmark.eval_file_exists(grader, {"src/iosMain/Store.kt"})[0])
        self.assertFalse(check_benchmark.eval_file_exists(grader, set())[0])


class BenchmarkReportTest(unittest.TestCase):
    def test_should_report_mean_sd_and_delta_per_case_and_skill(self) -> None:
        results = {"cases": [{
            "name": "demo-case",
            "arms": {
                "with": [{"score": 1.0}, {"score": 1.0}, {"score": 0.5}],
                "without": [
                    {"graders": [{"passed": True, "scored": True}, {"passed": False, "scored": True}]},
                    {"graders": [{"passed": False}, {"passed": True, "scored": False}]},
                    {"error": "timeout"},
                ],
            },
        }]}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "results.json"
            path.write_text(json.dumps(results), encoding="utf-8")
            cases = benchmark_report.collect([path])
        self.assertEqual(cases["demo-case"]["with"], [1.0, 1.0, 0.5])
        self.assertEqual(cases["demo-case"]["without"], [0.5, 0.0])
        self.assertEqual(cases["demo-case"]["failed_runs"], 1)
        with mock.patch.object(benchmark_report, "case_skill", return_value="demo-skill"):
            table = benchmark_report.render(cases)
        self.assertIn("| `demo-skill` | `demo-case` | 0.83 ± 0.29 | 0.25 ± 0.35 | +0.58 | 3/2 | 1 |", table)


class CompanionsTableTest(unittest.TestCase):
    def test_should_render_companion_rows_between_markers(self) -> None:
        block = sync_manifests.render_companions([
            {"repo": "android/skills", "publisher": "Google (official)", "covers": "A | B", "license": "Apache-2.0"},
        ])
        self.assertTrue(block.startswith(sync_manifests.COMPANIONS_START))
        self.assertTrue(block.endswith(sync_manifests.COMPANIONS_END))
        self.assertIn("| [android/skills](https://github.com/android/skills) | Google (official) | A \\| B | Apache-2.0 |", block)


if __name__ == "__main__":
    unittest.main()
