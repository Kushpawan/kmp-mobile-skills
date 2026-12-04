#!/usr/bin/env python3
"""Turn `claude plugin eval --json` output from the benchmark into a per-skill table with variance.

`claude plugin eval` reports a mean score per arm and a delta per case. This script adds what the
summary leaves out: the standard deviation across runs, the number of runs behind each number, and
a roll-up per skill (each case's `tags` name the skill it tests).

The per-run score is read from the run's `score` field when present; otherwise it is computed from
the run's scored grader results (weighted share of graders that passed). Runs that errored or were
aborted are counted separately and left out of the means.

Usage:
    claude plugin eval . --eval-dir benchmark --scaffold --json results.json ...
    python3 scripts/benchmark_report.py results.json                 # Markdown to stdout
    python3 scripts/benchmark_report.py results.json more.json --out benchmark/RESULTS.md
"""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from skilllib import REPO_ROOT, FrontmatterError, read_document  # noqa: E402

BENCHMARK_DIR = REPO_ROOT / "benchmark"
PASS_KEYS = ("passed", "pass", "ok", "success")


def case_skill(name: str) -> str:
    prompt = BENCHMARK_DIR / name / "prompt.md"
    try:
        tags = read_document(prompt).frontmatter.get("tags") or []
    except (FrontmatterError, OSError):
        return "?"
    skills = [t for t in tags if t not in ("benchmark", "trigger")]
    return skills[0] if skills else "?"


def grader_passed(result: dict) -> bool | None:
    for key in PASS_KEYS:
        if isinstance(result.get(key), bool):
            return result[key]
    verdict = str(result.get("verdict", result.get("status", ""))).lower()
    if verdict in ("pass", "passed"):
        return True
    if verdict in ("fail", "failed"):
        return False
    if isinstance(result.get("score"), (int, float)):
        return result["score"] >= 1
    return None


def run_score(run: dict) -> float | None:
    if run.get("error") or run.get("aborted"):
        return None
    if isinstance(run.get("score"), (int, float)):
        return float(run["score"])
    graders = run.get("graders") or run.get("graderResults") or run.get("results") or []
    total = earned = 0.0
    for result in graders:
        if not isinstance(result, dict) or result.get("scored") is False:
            continue
        passed = grader_passed(result)
        if passed is None:
            continue
        weight = float(result.get("weight", 1) or 1)
        total += weight
        earned += weight if passed else 0.0
    return earned / total if total else None


def summarize(scores: list[float]) -> tuple[float | None, float | None]:
    if not scores:
        return None, None
    mean = statistics.fmean(scores)
    sd = statistics.stdev(scores) if len(scores) > 1 else 0.0
    return mean, sd


def collect(paths: list[Path]) -> dict[str, dict]:
    cases: dict[str, dict] = {}
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        for case in data.get("cases", []):
            name = case.get("name") or case.get("case") or "?"
            entry = cases.setdefault(name, {"with": [], "without": [], "failed_runs": 0})
            arms = case.get("arms") or {}
            for arm in ("with", "without"):
                for run in arms.get(arm) or []:
                    score = run_score(run)
                    if score is None:
                        entry["failed_runs"] += 1
                    else:
                        entry[arm].append(score)
    return cases


def fmt(mean: float | None, sd: float | None) -> str:
    return "n/a" if mean is None else f"{mean:.2f} ± {sd:.2f}"


def render(cases: dict[str, dict]) -> str:
    rows, by_skill = [], {}
    for name in sorted(cases):
        entry = cases[name]
        skill = case_skill(name)
        w_mean, w_sd = summarize(entry["with"])
        o_mean, o_sd = summarize(entry["without"])
        delta = None if w_mean is None or o_mean is None else w_mean - o_mean
        rows.append(f"| `{skill}` | `{name}` | {fmt(w_mean, w_sd)} | {fmt(o_mean, o_sd)} | "
                    f"{'n/a' if delta is None else f'{delta:+.2f}'} | {len(entry['with'])}/{len(entry['without'])} | "
                    f"{entry['failed_runs']} |")
        bucket = by_skill.setdefault(skill, {"with": [], "without": []})
        bucket["with"] += entry["with"]
        bucket["without"] += entry["without"]

    out = ["## Per case", "",
           "| Skill | Case | With plugin (mean ± sd) | Without (mean ± sd) | Δ | Runs with/without | Errored runs |",
           "|---|---|---|---|---|---|---|", *rows, "", "## Per skill", "",
           "| Skill | With plugin | Without | Δ |", "|---|---|---|---|"]
    for skill in sorted(by_skill):
        w_mean, w_sd = summarize(by_skill[skill]["with"])
        o_mean, o_sd = summarize(by_skill[skill]["without"])
        delta = None if w_mean is None or o_mean is None else w_mean - o_mean
        out.append(f"| `{skill}` | {fmt(w_mean, w_sd)} | {fmt(o_mean, o_sd)} | "
                   f"{'n/a' if delta is None else f'{delta:+.2f}'} |")
    out += ["", "Scores are the share of scored graders that passed (0–1). Δ is with minus without. "
            "A Δ inside one standard deviation is noise, not lift."]
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("results", nargs="+", type=Path, help="JSON files written by claude plugin eval --json")
    parser.add_argument("--out", type=Path, help="write the Markdown here instead of stdout")
    args = parser.parse_args(argv)

    cases = collect(args.results)
    if not cases:
        print("no cases found in the result files")
        return 1
    report = render(cases)
    if args.out:
        args.out.write_text(report, encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(report, end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
