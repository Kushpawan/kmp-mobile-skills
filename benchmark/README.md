# Benchmark

Does installing this pack make an agent better at Kotlin Multiplatform work? The trigger evals in
`evals/` only prove that a skill **loads**. The cases here measure whether the agent **gets the fix
right**, with the plugin and without it, on the same task.

Each folder is one [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals) case:

```text
benchmark/<case>/
├── case.yaml            names the scaffold script
├── prompt.md            run limits, tools, tags [benchmark, <skill under test>], and the user's request
├── fixture.sh           writes a small broken KMP project into the empty run directory
├── reference/solution.sh  one correct fix (never shown to the agent)
└── graders/*.md         free graders: regex over the files the agent leaves behind
```

## How a case is graded

A run starts in an empty directory. `fixture.sh` writes the broken project, the agent works on it,
and the graders read the files it leaves behind. All scored graders are free (`regex` with
`target: {source: file}` and `file_exists`), so grading costs nothing beyond the agent runs.

The graders check the KMP-specific part of the fix (the Android-KMP plugin id, `androidx.room3`,
`CADisableMinimumFrameDurationOnPhone`, `testTagsAsResourceId`, a Keychain write, the `xcode-27`
runner, and so on). They do **not** compile the project: a run's Bash is sandboxed without network,
so Gradle cannot download dependencies. A pass therefore means "the agent made the change a correct
fix needs", not "the project builds". The fixes themselves were checked against `samples/notes`.

Each case also has a `skill-fired.md` grader (`tool_used: Skill`). In a with/without run it is shown
as an indicator and left out of the score, so the score measures the fix, not the routing.

`scripts/check_benchmark.py` keeps the cases honest without calling a model. For every case it runs
the fixture alone (at least one grader must fail) and the fixture plus `reference/solution.sh`
(every grader must pass). CI runs it on every pull request.

```bash
python3 scripts/check_benchmark.py          # all cases fail-to-pass?
python3 scripts/check_benchmark.py --list   # case -> skill
```

## Running it

Every run is a real agent session on your account. The full suite is about 19 cases × 2 arms ×
3 runs = 114 runs. Start with one case and one run, read the result, then decide.

```bash
# one case, one run, both arms (with the plugin, and the no-plugin baseline)
claude plugin eval . --eval-dir benchmark --scaffold --trust-plugin \
  --case agp9-android-kmp-plugin --runs 1 --no-publish \
  --allow-tools Edit Write --json benchmark/results/one.json

# the full suite under a hard cost ceiling
claude plugin eval . --eval-dir benchmark --scaffold --trust-plugin --no-publish \
  --allow-tools Edit Write --max-cost-usd 40 --json benchmark/results/full.json

# per-case and per-skill table with mean ± standard deviation
python3 scripts/benchmark_report.py benchmark/results/full.json --out benchmark/results/RESULTS.md
```

`--scaffold` runs each case's `fixture.sh` as you; only use it on cases you have read.
`--allow-tools Edit Write` lets the agent change files. `benchmark/results/` is git-ignored.
The **Benchmark** workflow (`.github/workflows/benchmark.yml`, manual only) runs the same command in
CI when the repository has an `ANTHROPIC_API_KEY` secret.

## Reading the numbers

`claude plugin eval` reports a mean score per arm and a Δ (with minus without) per case.
`benchmark_report.py` adds the standard deviation across runs and a roll-up per skill. Three runs
per arm is the minimum for a spread; a Δ smaller than the standard deviation is noise.

Expect some skills to show no lift. Published studies found that curated skills raise pass rates on
average ([SkillsBench](https://arxiv.org/abs/2602.12670)) but that most individual skills give none
on general coding tasks ([arXiv 2603.15401](https://arxiv.org/abs/2603.15401)). A skill with no
lift here is a candidate to slim down or retire, and the result is published either way.

## Adding a case

1. Pick a real bug or migration a KMP developer hits, where the correct fix depends on knowledge a
   skill in this repo carries.
2. Write `fixture.sh` with heredocs only (no network, no downloads), under about 80 lines per file.
3. Write `prompt.md` the way a developer would describe the symptom, without naming the skill.
4. Write graders that accept every correct fix, not only yours. Use JavaScript-compatible regex.
5. Write `reference/solution.sh`, then run `python3 scripts/check_benchmark.py --case <name>`.

## External check

The [Kotlin Benchmark](https://kotlinlang.org/benchmark/methodology/) open tasks (including its KMP
subset) are a broader, independent test of Kotlin coding agents. They run through their own harness
and are not part of this suite.
