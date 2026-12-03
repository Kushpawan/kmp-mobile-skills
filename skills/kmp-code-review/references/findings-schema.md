# Findings schema

One JSON object per line (JSON Lines), one line per finding, emitted before the human report.
Prose cannot be counted, merged across reviewers or tracked over time; these lines can. The same
schema is used by `mobile-security-review`, `mobile-platform-parity` and the `kotlin-reviewer` /
`swift-reviewer` agents, so their output merges without translation.

## Contents

1. [Fields](#fields) · 2. [Security IDs](#security-ids) · 3. [Lens keys](#lens-keys) ·
4. [Examples](#examples) · 5. [Summary line](#summary-line) · 6. [Checking the output](#checking-the-output) ·
7. [Dedupe and ordering](#dedupe-and-ordering)

## Fields

| Field | Type | Required | Values |
|---|---|---|---|
| `file` | string | yes | Path relative to the repository root |
| `line` | integer | yes | 1-based line of the defect in the current working tree; `0` for a whole-file finding |
| `severity` | string | yes | `Critical` · `High` · `Medium` · `Low` — never below the lens row's floor |
| `tier` | integer | yes | `1` = enforces a rule written in the project's files · `2` = a known defect class from a lens table |
| `lens` | string | yes | Lens key, see below |
| `title` | string | yes | One line, under ~80 characters, states the defect |
| `why` | string | yes | The concrete failure: which input or state leads to which wrong behaviour. Not "could be improved" |
| `fix` | string | yes | The specific change. Not "consider refactoring" |
| `rule` | string | yes | Tier 1: the rule file and section, e.g. `CONTRIBUTING.md §Error handling`. Tier 2: the defect class name |
| `verdict` | string | yes | `CONFIRMED` = re-read and the failure holds · `PLAUSIBLE` = first read only. Every Critical and High must be `CONFIRMED` |
| `masvs` | string | no | Security findings: the OWASP MASVS 2.1 control, e.g. `MASVS-PLATFORM-1` |
| `maswe` | string | no | Security findings: the OWASP MASWE 1.0 weakness, e.g. `MASWE-0018` |
| `mastg` | string | no | Security findings: the MASTG v2 test that checks it, e.g. `MASTG-TEST-0366` |
| `counterpart` | string | no | Parity findings: `file:line` of the other platform's code |

Do not add other fields; consumers may reject unknown keys.

## Security IDs

A security finding carries the chain OWASP MAS uses: MASVS control → MASWE weakness → MASTG test.
Give `masvs` always, and `maswe` / `mastg` when you can name the exact entry; omit a field rather
than guess an ID.

| Field | Format | Source |
|---|---|---|
| `masvs` | `MASVS-<GROUP>-<n>`, e.g. `MASVS-STORAGE-2` | [MASVS 2.1.0](https://github.com/OWASP/masvs/releases) |
| `maswe` | `MASWE-` + 4 digits (`MASWE-0001` … `MASWE-0078` in 1.0.0) | [MASWE 1.0.0](https://github.com/OWASP/maswe/releases/tag/v1.0.0), [mas.owasp.org/MASWE](https://mas.owasp.org/MASWE/) |
| `mastg` | `MASTG-TEST-` + 4 digits; v2 tests are numbered from `0200` | [MASTG v2.0.0](https://github.com/OWASP/mastg/releases/tag/v2.0.0), [mas.owasp.org/MASTG](https://mas.owasp.org/MASTG/) |

- Never cite MASVS v1 ids (`MSTG-STORAGE-2`) or MASTG v1 tests (`MASTG-TEST-0001` … `0093`): v1 tests
  are deprecated and each links to its v2 replacement.
- MASWE 1.0.0 renumbered weaknesses after MASTG v2.0.0 shipped. A test page in the MASTG v2.0.0
  release still names the old number in its `weakness:` field (logging tests point at `MASWE-0001`,
  which 1.0.0 assigns to unencrypted private storage). Take `maswe` from the MASWE 1.0.0 list or the
  test's current `maswe:` field on mas.owasp.org, never from a v2.0.0 `weakness:` field.
- The `mobile-security-review` skill keeps the per-lens mapping; use its IDs when the two differ.
- OWASP MAS content is CC-BY-SA-4.0: cite IDs and link, do not copy test text into findings.

## Lens keys

`<prefix>/<lensName>`, where `lensName` is the row's **Lens** cell with punctuation and backticks
removed, in lowerCamelCase.

| Prefix | Source |
|---|---|
| `kotlin` | `lens-kotlin-compose.md` |
| `swift` | `lens-swift-ios.md` |
| `build` | `lens-build-ci.md` |
| `security` | `mobile-security-review` lens |
| `parity` | `mobile-platform-parity` dimensions |
| `project` | A Tier 1 rule: `project/<rule-file-stem>`, e.g. `project/contributing` |
| `unlisted` | A real concern no row covers. Always Tier 2 |

Examples: the Lens cell `` `GlobalScope` `` becomes `kotlin/globalScope`; "Swallowed cancellation"
becomes `kotlin/swallowedCancellation`; "Checked continuation misuse" becomes
`swift/checkedContinuationMisuse`.

Keep keys stable. Teams that track which lenses get rejected group by this key — renaming a Lens
cell breaks that history.

## Examples

```json
{"file":"shared/src/commonMain/kotlin/com/example/app/notes/NotesSync.kt","line":88,"severity":"Critical","tier":2,"lens":"kotlin/swallowedCancellation","title":"Cancellation swallowed in the sync loop","why":"catch (e: Exception) around syncPage() also catches CancellationException; after logout cancels the scope the loop keeps calling the API with a cleared token","fix":"rethrow CancellationException before the generic catch, or catch IOException only","rule":"Swallowed cancellation","verdict":"CONFIRMED"}
{"file":"iosApp/iosApp/Notes/NoteEditorView.swift","line":42,"severity":"High","tier":1,"lens":"project/contributing","title":"Save button has no accessibility identifier","why":"the UI test suite locates controls by identifier; this one is found by label text and breaks on every copy change","fix":"add .accessibilityIdentifier(\"noteEditor.saveButton\") from the screen's identifier namespace","rule":"CONTRIBUTING.md §UI tests","verdict":"CONFIRMED"}
{"file":"composeApp/src/androidMain/AndroidManifest.xml","line":31,"severity":"High","tier":2,"lens":"security/exportedComponent","title":"Share receiver exported without a permission","why":"any installed app can send the intent and trigger an upload of the attached URI","fix":"set android:exported=\"false\", or protect it with a signature permission","rule":"Exported component","masvs":"MASVS-PLATFORM-1","maswe":"MASWE-0018","mastg":"MASTG-TEST-0366","verdict":"CONFIRMED"}
```

## Summary line

After the JSON lines, one line: `reviewed: <n> files · <m> findings`. With no findings, this line
alone is the complete machine output.

## Checking the output

```bash
# Prints any line with a disallowed severity or verdict, an unconfirmed Critical/High,
# or a malformed security ID
jq -c 'select((.severity|IN("Critical","High","Medium","Low")|not)
              or (.verdict|IN("CONFIRMED","PLAUSIBLE")|not)
              or ((.severity=="Critical" or .severity=="High") and .verdict!="CONFIRMED")
              or (has("masvs") and (.masvs|test("^MASVS-[A-Z]+-[0-9]+$")|not))
              or (has("maswe") and (.maswe|test("^MASWE-[0-9]{4}$")|not))
              or (has("mastg") and (.mastg|test("^MASTG-TEST-0[2-9][0-9]{2}$")|not)))' findings.jsonl
```

Empty output means every line is valid. `jq` stops with a parse error and a line number on any line
that is not JSON.

## Dedupe and ordering

- Merge findings from several reviewers by `(file, line, title)`. Keep the higher severity and the
  `CONFIRMED` verdict when two disagree.
- Order the human report by severity, then file, then line.
- A pre-existing defect noticed while reviewing is listed separately in prose ("Noticed, not
  introduced") and is not emitted as a finding line.
