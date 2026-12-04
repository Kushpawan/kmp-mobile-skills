#!/usr/bin/env python3
"""Check that every benchmark case is a real fail-to-pass task, without calling a model.

A benchmark case (benchmark/<case>/) builds a small broken project with `fixture.sh` and ships a
reference fix in `reference/solution.sh`. This script runs both in throwaway directories and
evaluates the case's free graders the way `claude plugin eval` would:

  * on the fixture alone, at least one scored grader must FAIL (the task is not already solved);
  * on the fixture plus the reference fix, every scored grader must PASS (the task is solvable and
    the graders accept a correct answer).

Supported grader types: `regex` with `target: {source: file, path: ...}` and `file_exists`.
`tool_used` graders are reported as indicators and not scored, as in a with/without run.
Any other grader type fails the check, because the benchmark must stay free to grade.

Usage:
    python3 scripts/check_benchmark.py                # every case
    python3 scripts/check_benchmark.py --case 'agp9-*'
    python3 scripts/check_benchmark.py --list
"""

from __future__ import annotations

import argparse
import fnmatch
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skilllib import REPO_ROOT, SKILLS_DIR, FrontmatterError, read_document  # noqa: E402

BENCHMARK_DIR = REPO_ROOT / "benchmark"
FIXTURE = "fixture.sh"
SOLUTION = Path("reference") / "solution.sh"
INDICATOR_TYPES = {"tool_used"}
SCORED_TYPES = {"regex", "file_exists"}
# Constructs that Python's re accepts but JavaScript regular expressions do not.
NON_PORTABLE = ("(?P<", "(?P=", "\\A", "\\Z", "(?#")
SCRIPT_TIMEOUT = 120


def case_dirs(pattern: str | None = None) -> list[Path]:
    if not BENCHMARK_DIR.is_dir():
        return []
    dirs = sorted(p for p in BENCHMARK_DIR.iterdir() if (p / "prompt.md").is_file())
    if pattern:
        dirs = [d for d in dirs if fnmatch.fnmatch(d.name, pattern)]
    return dirs


def run_script(script: Path, cwd: Path) -> tuple[int, str]:
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(cwd), "TERM": "dumb", "LC_ALL": "C"}
    proc = subprocess.run(
        ["bash", str(script)], cwd=cwd, env=env, capture_output=True, text=True, timeout=SCRIPT_TIMEOUT
    )
    return proc.returncode, (proc.stdout + proc.stderr).strip()


def snapshot(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def load_graders(case: Path) -> list[tuple[str, dict]]:
    graders = []
    for path in sorted((case / "graders").glob("*.md")):
        graders.append((path.name, read_document(path).frontmatter))
    return graders


def eval_regex(grader: dict, root: Path) -> tuple[bool, str]:
    target = grader.get("target")
    if not isinstance(target, dict) or target.get("source") != "file" or not target.get("path"):
        return False, "regex grader must target {source: file, path: ...}"
    path = root / str(target["path"])
    if not path.is_file():
        return False, f"{target['path']} does not exist"
    text = path.read_text(encoding="utf-8", errors="replace")
    flags = re.IGNORECASE if "i" in str(grader.get("flags", "")) else 0
    try:
        found = re.findall(str(grader.get("pattern", "")), text, flags)
    except re.error as exc:
        return False, f"invalid regex: {exc}"
    match = str(grader.get("match", "contains"))
    if match == "contains":
        return bool(found), f"{len(found)} match(es)"
    if match == "not_contains":
        return not found, f"{len(found)} match(es)"
    if match.startswith("count:"):
        expected = int(match.split(":", 1)[1])
        return len(found) == expected, f"{len(found)} match(es), expected {expected}"
    return False, f"unknown match {match!r}"


def eval_file_exists(grader: dict, created: set[str]) -> tuple[bool, str]:
    pattern = str(grader.get("path", ""))
    want = str(grader.get("exists", "true")).lower() != "false"
    hits = [p for p in created if fnmatch.fnmatch(p, pattern)]
    return (bool(hits) == want), f"{len(hits)} created file(s) match {pattern!r}"


def evaluate(graders: list[tuple[str, dict]], root: Path, created: set[str]) -> list[tuple[str, bool, str]]:
    results = []
    for name, grader in graders:
        kind = grader.get("type")
        if kind == "regex":
            ok, why = eval_regex(grader, root)
        elif kind == "file_exists":
            ok, why = eval_file_exists(grader, created)
        else:
            continue
        results.append((name, ok, why))
    return results


def static_problems(case: Path, graders: list[tuple[str, dict]]) -> list[str]:
    problems = []
    if not (case / "case.yaml").is_file():
        problems.append("missing case.yaml (it names the scaffold script)")
    elif FIXTURE not in (case / "case.yaml").read_text(encoding="utf-8"):
        problems.append(f"case.yaml must set context.scaffold_script: {FIXTURE}")
    for required in (FIXTURE, SOLUTION):
        if not (case / required).is_file():
            problems.append(f"missing {required}")
    try:
        prompt = read_document(case / "prompt.md").frontmatter
    except FrontmatterError as exc:
        return problems + [f"prompt.md: {exc}"]
    tags = prompt.get("tags") or []
    skills = [t for t in tags if (SKILLS_DIR / t / "SKILL.md").is_file()]
    if "benchmark" not in tags or not skills:
        problems.append("prompt.md tags must include 'benchmark' and the name of the skill under test")
    scored = [g for _, g in graders if g.get("type") in SCORED_TYPES]
    if not scored:
        problems.append("no scored grader (regex or file_exists)")
    for name, grader in graders:
        kind = grader.get("type")
        if kind not in SCORED_TYPES | INDICATOR_TYPES:
            problems.append(f"{name}: grader type {kind!r} is not free; use regex, file_exists or tool_used")
        pattern = str(grader.get("pattern", ""))
        if any(token in pattern for token in NON_PORTABLE):
            problems.append(f"{name}: pattern uses a Python-only regex construct")
    return problems


def check_case(case: Path) -> list[str]:
    try:
        graders = load_graders(case)
    except FrontmatterError as exc:
        return [f"grader frontmatter: {exc}"]
    problems = static_problems(case, graders)
    if problems:
        return problems

    with tempfile.TemporaryDirectory() as broken_dir, tempfile.TemporaryDirectory() as fixed_dir:
        broken, fixed = Path(broken_dir), Path(fixed_dir)
        code, out = run_script(case / FIXTURE, broken)
        if code != 0:
            return [f"{FIXTURE} exited {code}: {out[-300:]}"]
        before = evaluate(graders, broken, set())
        if all(ok for _, ok, _ in before):
            problems.append("every scored grader already passes on the unfixed fixture: nothing to fix")

        code, out = run_script(case / FIXTURE, fixed)
        if code != 0:
            return problems + [f"{FIXTURE} exited {code} on second run: {out[-300:]}"]
        baseline = snapshot(fixed)
        code, out = run_script(case / SOLUTION, fixed)
        if code != 0:
            return problems + [f"{SOLUTION} exited {code}: {out[-300:]}"]
        created = snapshot(fixed) - baseline
        for name, ok, why in evaluate(graders, fixed, created):
            if not ok:
                problems.append(f"{name} fails on the reference fix ({why})")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--case", help="only cases whose folder name matches this glob")
    parser.add_argument("--list", action="store_true", help="list cases and the skill each one tests")
    args = parser.parse_args(argv)

    cases = case_dirs(args.case)
    if args.list:
        for case in cases:
            tags = read_document(case / "prompt.md").frontmatter.get("tags") or []
            print(f"{case.name:45} {', '.join(t for t in tags if t != 'benchmark')}")
        return 0
    if not cases:
        print("no benchmark cases found")
        return 1

    failed = 0
    for case in cases:
        problems = check_case(case)
        print(f"{'PASS' if not problems else 'FAIL'}  {case.name}")
        for problem in problems:
            print(f"      {problem}")
        failed += bool(problems)
    print(f"\n{len(cases) - failed}/{len(cases)} benchmark cases are fail-to-pass -> {'PASS' if not failed else 'FAIL'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
