# Supply-chain CI for a KMP repository on GitHub

**Checked: 2026-12-03.** Versions: `gradle/actions` v6 (6.4.1), `actions/dependency-review-action`
v5 (5.0.1), `google/osv-scanner-action` v2.7.1, gitleaks v8.30.1, CycloneDX Gradle plugin 3.6.1.
Checkout, setup-java and setup-gradle majors match `kmp-ci-github-actions`. Add these as separate
workflow files next to the build workflow; do not merge them into it. Ask before adding any file.

**Pin before you commit.** The examples use tags so they stay readable, but a tag can be moved to other
code. Replace each `uses:` tag, including the reusable workflows, with the full commit SHA of that release
and keep the tag as a comment (`uses: actions/checkout@<40-character sha>  # v7`). Pin container images by
digest (`image@sha256:<digest>`). Dependabot's `github-actions` updates below keep SHA pins current.

## Contents

1. [Dependabot configuration](#1-dependabot-configuration)
2. [Gradle dependency submission and PR review](#2-gradle-dependency-submission-and-pr-review)
3. [OSV-Scanner](#3-osv-scanner)
4. [gitleaks](#4-gitleaks)
5. [SBOM in the release workflow](#5-sbom-in-the-release-workflow)
6. [Renovate instead of Dependabot](#6-renovate-instead-of-dependabot)

## 1. Dependabot configuration

`.github/dependabot.yml`. Keep only the ecosystems the project has (Step 0).

```yaml
version: 2
updates:
  # Reads gradle/libs.versions.toml, build.gradle.kts and gradle.lockfile without running Gradle.
  # It does not update gradle/verification-metadata.xml: a maintainer adds those entries on the PR.
  - package-ecosystem: "gradle"
    directory: "/"
    schedule:
      interval: "weekly"
    groups:
      # Toolchain pieces move together and need kmp-toolchain-upgrade, not a blind merge.
      kotlin-toolchain:
        patterns:
          - "org.jetbrains.kotlin*"
          - "com.google.devtools.ksp*"
          - "org.jetbrains.compose*"
          - "com.android.tools.build*"
    open-pull-requests-limit: 10

  # Xcode-managed packages (Package.resolved inside .xcodeproj/.xcworkspace) since 31 Mar 2026,
  # or a Package.swift. Point directory at the folder that holds the .xcodeproj or Package.swift,
  # then confirm in the first Dependabot run log that the Package.resolved file was found.
  - package-ecosystem: "swift"
    directory: "/iosApp"
    schedule:
      interval: "weekly"

  - package-ecosystem: "bundler"      # Fastlane's Gemfile.lock
    directory: "/"
    schedule:
      interval: "monthly"

  - package-ecosystem: "github-actions"
    directory: "/"
    schedule:
      interval: "monthly"
```

Dependabot **version updates** for Gradle work from files alone. Dependabot **security alerts and
security updates** for Gradle need the dependency graph from section 2. Even then, an alert on a
transitive Gradle dependency gets no automatic security PR; fix it with a constraint (main workflow,
step 4).

## 2. Gradle dependency submission and PR review

Submitting the graph needs `contents: write`, and resolving it runs the project's build scripts. Do not
combine the two on a pull request: that would run unreviewed code with a token that can push. So the
default branch submits directly, and a pull request only saves its graph for a second workflow.

`.github/workflows/dependency-submission.yml` — submits the resolved Gradle graph of `main` so
Dependabot can raise alerts:

```yaml
name: Dependency submission

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: write        # required by the submission API

jobs:
  dependency-submission:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: '17'     # match the build workflow
      - uses: gradle/actions/dependency-submission@v6
        with:
          cache-provider: basic  # same choice as the build workflow
          # Keep build tooling and test classpaths out of the alert surface if the team prefers:
          # dependency-graph-exclude-configurations: '.*[Tt]est.*'
```

The next three files are needed only for the pull request check.
`.github/workflows/dependency-graph-pr.yml` — runs the PR's code with a read-only token:

```yaml
name: Save dependency graph

on:
  pull_request:

permissions:
  contents: read

jobs:
  save-graph:
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: '17'
      - uses: gradle/actions/dependency-submission@v6
        with:
          cache-provider: basic
          dependency-graph: generate-and-upload
```

`.github/workflows/dependency-graph-submit.yml` — has the write token, and never checks out or runs PR code:

```yaml
name: Submit saved dependency graph

on:
  workflow_run:
    workflows: ['Save dependency graph']   # must equal the name above
    types: [completed]

permissions:
  actions: read
  contents: write

jobs:
  submit-graph:
    if: ${{ github.event.workflow_run.conclusion == 'success' }}
    runs-on: ubuntu-latest
    steps:
      - uses: gradle/actions/dependency-submission@v6
        with:
          dependency-graph: download-and-submit
```

`.github/workflows/dependency-review.yml` — fails a PR that adds a vulnerable dependency:

```yaml
name: Dependency review

on:
  pull_request:

permissions:
  contents: read

jobs:
  dependency-review:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/dependency-review-action@v5
        with:
          fail-on-severity: high
          # Wait for the PR's Gradle graph from the two workflows above.
          retry-on-snapshot-warnings: true
          retry-on-snapshot-warnings-timeout: 600
```

- This is the two-workflow pattern from the
  [dependency-submission docs](https://github.com/gradle/actions/blob/main/docs/dependency-submission.md).
  It also works for PRs from public forks, which never get `contents: write`. A `workflow_run` workflow
  runs only once its file is on the default branch, so the first PR that adds it is not checked.
- The action resolves all configurations with a built-in task, on the runner's OS. Open
  *Insights → Dependency graph* after the first run and confirm the Apple-target (`ios*`) libraries
  appear. If they do not, run the job on the macOS runner the build workflow uses.
- If the build uses dependency verification, a new artifact the resolve-all task touches must be in
  `verification-metadata.xml`, or this job fails like any other build.

## 3. OSV-Scanner

Two reusable workflows from Google. They need lockfiles (`gradle.lockfile`,
`gradle/verification-metadata.xml`, `Gemfile.lock`) or an SBOM to read.

`.github/workflows/osv-scanner.yml`:

```yaml
name: OSV-Scanner

on:
  pull_request:
    branches: [main]
  merge_group:
    branches: [main]
  push:
    branches: [main]
  schedule:
    - cron: '30 6 * * 1'     # weekly: new advisories appear without code changes

permissions:
  actions: read
  security-events: write     # SARIF upload to code scanning
  contents: read

jobs:
  scan-pr:
    if: ${{ github.event_name == 'pull_request' || github.event_name == 'merge_group' }}
    uses: google/osv-scanner-action/.github/workflows/osv-scanner-reusable-pr.yml@v2.7.1
  scan-full:
    if: ${{ github.event_name == 'push' || github.event_name == 'schedule' }}
    uses: google/osv-scanner-action/.github/workflows/osv-scanner-reusable.yml@v2.7.1
```

- Inputs: `scan-args` (one CLI argument per line; do not set `--format` or `--output`),
  `fail-on-vuln` (default `true`), `upload-sarif` (default `true`), `download-artifact`.
- Accepted findings live in `osv-scanner.toml` in the directory of the scanned file (one id per
  entry, with `reason` and `effectiveUntil`). A config does not apply to child directories; pass
  `--config` in `scan-args` to use one file for the whole repository.
- **No lockfiles:** generate the CycloneDX SBOM in a job, upload it with `actions/upload-artifact@v7`,
  then call the reusable workflow with `download-artifact: <artifact name>` and
  `scan-args: --lockfile=bom.json` (adjust to the artifact's path).

## 4. gitleaks

The CLI in its pinned container: MIT, no licence key. (`gitleaks/gitleaks-action@v3` requires a
`GITLEAKS_LICENSE` secret for organization repositories and is not under an open-source licence.)

`.github/workflows/secrets.yml`:

```yaml
name: Secret scan

on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  gitleaks:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0     # full history so commits in the range can be read
      - name: gitleaks (commits in this PR or push)
        env:
          BASE: ${{ github.event.pull_request.base.sha || github.event.before }}
        run: >
          docker run --rm -v "$PWD":/repo ghcr.io/gitleaks/gitleaks:v8.30.1
          git --redact --verbose
          --gitleaks-ignore-path /repo
          --log-opts="$BASE..HEAD"
          /repo
```

- `--redact` keeps values out of the job log, which anyone with read access can open.
- On the first push of a new branch `github.event.before` is all zeros; scan the full history once
  locally (`git --redact` without `--log-opts`) and record existing findings as a baseline
  (`--baseline-path`) or in `.gitleaksignore` after they are rotated.
- `--gitleaks-ignore-path` defaults to the working directory, which inside the container may not be the
  mounted repository; pass the mount path so `.gitleaksignore` is honoured.
- Repository-specific rules or allowlists go in `.gitleaks.toml` at the root (read from the target
  path). An allowlist entry for
  a real secret is never the fix: rotate it.
- GitHub's own secret scanning and push protection, where available for the repository, block
  pushes before they land; they complement this job.

## 5. SBOM in the release workflow

In the release workflow from `kmp-ci-github-actions`, after the build steps:

```yaml
      - name: SBOM (CycloneDX)
        run: ./gradlew cyclonedxBom
      - uses: actions/upload-artifact@v7
        with:
          name: sbom-${{ github.ref_name }}
          path: build/reports/cyclonedx/bom.json
          if-no-files-found: error
```

Generate it in the same job and commit as the shipped binaries, so it describes what was released.
Add the SwiftPM SBOM (`swift package generate-sbom`) in the iOS release job when the iOS code has a
`Package.swift`.

## 6. Renovate instead of Dependabot

Use it only when the project already runs Renovate. Its `gradle` manager reads version catalogs
(`gradle/*.toml`, `*.versions.toml`) and `gradle.lockfile` (updating lock state with
`--update-locks`), and can regenerate `gradle/verification-metadata.xml` with the existing hash
types — but only where the Gradle wrapper is allowed to run (`allowedUnsafeExecutions` including
`gradleWrapper` on self-hosted Renovate; check the hosted app's behaviour for your installation).
Its `swift` manager reads `Package.swift` only, not `.xcodeproj` packages; its `cocoapods` manager
reads the `Podfile`.
