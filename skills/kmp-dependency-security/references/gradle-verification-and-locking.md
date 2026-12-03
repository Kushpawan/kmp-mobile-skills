# Gradle dependency verification, locking and SBOMs in a KMP build

**Checked: 2026-12-03** against the Gradle 9.9 user manual
([Securing dependencies](https://docs.gradle.org/current/userguide/securing_dependencies.html),
[Locking versions](https://docs.gradle.org/current/userguide/dependency_locking.html)) and the
[CycloneDX Gradle plugin README](https://github.com/CycloneDX/cyclonedx-gradle-plugin) at 3.6.1.
Older Gradle versions may lack a flag; check the manual for the project's wrapper version.

## Contents

1. [Verification versus locking](#1-verification-versus-locking)
2. [Bootstrapping verification metadata](#2-bootstrapping-verification-metadata)
3. [Reviewing the generated file](#3-reviewing-the-generated-file)
4. [KMP traps](#4-kmp-traps)
5. [Triage of a verification failure](#5-triage-of-a-verification-failure)
6. [Dependency locking](#6-dependency-locking)
7. [Gradle wrapper checksum](#7-gradle-wrapper-checksum)
8. [CycloneDX SBOM configuration](#8-cyclonedx-sbom-configuration)

## 1. Verification versus locking

| | Verification | Locking |
|---|---|---|
| Question answered | "Is this the file I expected?" | "Is this the version I expected?" |
| File | `gradle/verification-metadata.xml` (one per build) | `gradle.lockfile` per project, `buildscript-gradle.lockfile` for script classpaths |
| Covers | Every artifact resolved, including plugins, `buildSrc` and included builds | Only configurations with locking activated |
| Fails on | Missing or wrong checksum, bad or untrusted signature | A resolved version that differs from the lock state |
| Scanned by OSV-Scanner | Yes | Yes |

Neither one finds known vulnerabilities. A correctly verified, locked dependency can still have a
published CVE; that is what the scan in the main workflow is for.

## 2. Bootstrapping verification metadata

Ask the user before running any of these: they write `gradle/verification-metadata.xml`.

```bash
./gradlew --write-verification-metadata sha256 help --dry-run   # preview: writes a .dryrun.xml next to the real file
./gradlew --write-verification-metadata sha256                  # checksums only
./gradlew --write-verification-metadata sha256,pgp              # checksums + PGP signatures where published
./gradlew --write-verification-metadata pgp,sha256 --export-keys   # also export trusted keys to a local keyring
```

- The command resolves every resolvable configuration (root, subprojects, `buildSrc`, included
  builds, plugins), downloads the artifacts and records them. Existing entries are kept; it only adds.
- It **cannot see dependencies resolved only during task execution** or by custom resolution logic.
  After bootstrapping, run the real build and tests on every CI host and add what they report missing.
- `--dry-run` does not execute tasks, so it misses even more; use it only to preview.
- With `pgp`, commit the exported keyring (`gradle/verification-keyring.keys` and/or `.gpg`) so CI
  does not fetch keys from key servers on every run. Without it, Gradle contacts key servers and
  marks keys it cannot download as ignored.

Turn on verbose console output so CI logs show the full failure instead of only an HTML report path:

```properties
# gradle.properties
org.gradle.dependency.verification.console=verbose
```

Verification modes: `strict` (default; fail early), `lenient` (log, do not fail), `off`. Set per run
with `--dependency-verification lenient`, or with `org.gradle.dependency.verification=lenient` in
`gradle.properties`. A common split is strict in CI and lenient locally while a team adopts it —
that is the team's call; never switch CI to `lenient` or `off` to get a build green.

IDEs download `-sources.jar` and `-javadoc.jar` during sync, which fails strict verification. Trust
them by pattern rather than recording each one:

```xml
<verification-metadata xmlns="https://schema.gradle.org/dependency-verification"
      xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
      xsi:schemaLocation="https://schema.gradle.org/dependency-verification https://schema.gradle.org/dependency-verification/dependency-verification-1.4.xsd">
   <configuration>
      <verify-metadata>true</verify-metadata>
      <verify-signatures>false</verify-signatures>
      <trusted-artifacts>
         <trust file=".*-javadoc[.]jar" regex="true"/>
         <trust file=".*-sources[.]jar" regex="true"/>
      </trusted-artifacts>
   </configuration>
   <components>
      <!-- generated entries -->
   </components>
</verification-metadata>
```

Keep the schema version the generated file already uses; do not hand-edit it to match this example.

## 3. Reviewing the generated file

Bootstrapping trusts the repositories as they are today. Before committing:

1. Read the diff. Every new `<component>` must correspond to a dependency the change meant to add.
2. Look for names one character off from a known library (name squatting) and for a known group
   resolved from an unexpected repository (repository shadowing). Check `settings.gradle.kts`
   repository order and any `content { includeGroup(...) }` filters.
3. For entries with `origin="Generated by Gradle"` and a reason such as "Artifact is not signed",
   compare the checksum with one the publisher lists, when it lists one. Record what you checked in
   the `origin` attribute.
4. Remove entries for versions no longer used; Gradle does not prune them. To rebuild a clean file,
   move the old one aside, regenerate, and diff — both bootstrap and dry-run copy data (trusted keys)
   from an existing file.
5. Never trust a PGP key because of the name on it. Trust keys the project's own site publishes.

## 4. KMP traps

- **Host-specific resolution.** A KMP build on Linux and on macOS does not resolve exactly the same
  set: Apple-target work runs only on macOS, and some tools publish per-OS artifacts. Metadata
  generated on one host can fail on the other. Generate (or top up) on each CI host and commit the
  union.
- **Native configurations.** The Gradle manual notes that in native builds not every configuration
  resolves on a single platform; the same applies to lock state. A resolve-all task may need to
  filter configurations per host (section 6).
- **`buildscript` and settings plugins.** The plugin classpath (Kotlin, AGP, Compose, KSP plugins) is
  part of the supply chain and is covered by verification, but locking needs
  `buildscript { configurations.classpath { resolutionStrategy.activateDependencyLocking() } }` or the
  settings-level equivalent for the project's plugin setup.
- **Dependency bots.** A Dependabot PR that bumps `libs.versions.toml` does not update
  `verification-metadata.xml`, so it fails strict CI until someone adds the new entries. Plan for a
  maintainer step (review, then `--write-verification-metadata` on the PR branch) or use Renovate,
  which can regenerate the file when allowed to run the Gradle wrapper (see the CI reference).

## 5. Triage of a verification failure

| Message fragment | Meaning | Action |
|---|---|---|
| `checksum is missing from verification metadata` | A new or changed dependency | Confirm the change was intended; add entries by bootstrap or by hand; review the diff |
| `expected a 'sha256' checksum of ... but was ...` | The artifact differs from the recorded one | **Possible compromise.** Do not regenerate. Delete the file from the Gradle cache and retry; compare with the publisher; check for a second repository serving the same coordinates. Only after proving both files legitimate, add `also-trust` |
| `passed verification but the key isn't in your trusted keys list` | Signed by a key you have not trusted | Verify the key on the project's site, then add a `pgp` entry with an `origin` |
| `signature didn't match` | Bad signature | Treat as possible compromise; verify the artifact out of band before excluding the key for that artifact |
| Failure only on one CI host | Host-specific artifact (section 4) | Top up on that host |
| Failure only after IDE sync | Sources or javadoc downloads | Add the `trusted-artifacts` patterns above |

Report a confirmed tampered artifact to the library maintainers and the repository operator.

## 6. Dependency locking

Activate for every configuration in each module that ships code (the convention plugin is the right
place when the project has one):

```kotlin
// shared/build.gradle.kts (or a build-logic convention plugin)
dependencyLocking {
    lockAllConfigurations()
}
```

Then write the state (ask first):

```bash
./gradlew :shared:dependencies :androidApp:dependencies --write-locks   # one invocation, every module
./gradlew :shared:dependencies --update-locks com.squareup.okio:okio    # update one module's entries
```

- `./gradlew dependencies --write-locks` without a project path runs on the root project only.
  Name each module, or register a resolve-all task as in the Gradle manual and run it with
  `--write-locks`.
- Gradle does not write lock state when the build fails.
- `lockMode = LockMode.STRICT` (inside `dependencyLocking { }`) also fails when a locked
  configuration has no lock state at all; the default only checks configurations that have one.
- Lock files are per project (`<module>/gradle.lockfile`). Commit them; OSV-Scanner and Dependabot
  both read them.
- Locking does not apply to source dependencies.

## 7. Gradle wrapper checksum

`distributionSha256Sum` in `gradle/wrapper/gradle-wrapper.properties` makes the wrapper verify the
Gradle distribution it downloads. Take the value from the official Gradle release checksums for the
exact distribution type (`-bin` or `-all`) in `distributionUrl`. `./gradlew wrapper
--gradle-version <version> --gradle-distribution-sha256-sum <sha256>` writes both; once the property
exists, a version bump without the new sum fails the `wrapper` task. In CI,
`gradle/actions/setup-gradle` also validates the wrapper JAR checksum.

## 8. CycloneDX SBOM configuration

Plugin `org.cyclonedx.bom` 3.6.1 (Gradle 8.4+). Applied to the root project it registers
`cyclonedxDirectBom` in every project and `cyclonedxBom` (the aggregate) in the root. There is no
extension; configure the tasks. Configure each Direct SBOM in the project it describes; settings are
not copied between the Direct and Aggregate tasks.

```kotlin
// shared/build.gradle.kts - one shipped module
import org.cyclonedx.gradle.CyclonedxDirectTask
import org.cyclonedx.model.Component

tasks.named<CyclonedxDirectTask>("cyclonedxDirectBom") {
    projectType = Component.Type.LIBRARY
    // Names come from ./gradlew :shared:resolvableConfigurations; keep shipped classpaths only.
    skipConfigs = listOf("(?i).*test.*")
    failOnUnresolvedDependencies = true   // 3.6.0+: fail instead of writing an incomplete SBOM
}
```

- Set `projectType = Component.Type.APPLICATION` in the Android app module.
- `includeConfigs` / `skipConfigs` are regular expressions matched against the whole configuration
  name. With no `includeConfigs`, every resolvable configuration is included.
- Disable a module that should not appear (`enabled = false` on its `cyclonedxDirectBom`), not with
  `onlyIf`: the aggregate fails when an expected direct SBOM is missing.
- Outputs: `build/reports/cyclonedx/bom.{json,xml}` (aggregate) and
  `<module>/build/reports/cyclonedx-direct/bom.{json,xml}`. Schema 1.6 by default; `schemaVersion`
  selects 1.7.
- Publish SBOMs only from successful builds, and generate them in the release job so they describe
  what shipped.
- Check that the SBOM lists both the Android and the Apple-target dependencies you expect from
  step 1 of the main workflow. If a target's configurations are missing, generate on macOS.
