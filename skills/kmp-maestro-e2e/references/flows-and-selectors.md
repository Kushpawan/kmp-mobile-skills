# Flows, selectors and flake control

- [Workspace layout](#workspace-layout)
- [Selectors](#selectors)
- [Commands used most in KMP flows](#commands-used-most-in-kmp-flows)
- [One flow, two platforms](#one-flow-two-platforms)
- [Subflows and parameters](#subflows-and-parameters)
- [Flake control](#flake-control)
- [Reading a failure](#reading-a-failure)

Facts here come from the Maestro docs (docs.maestro.dev) and CHANGELOG as of Maestro 2.13.0.

## Workspace layout

```text
.maestro/
├── config.yaml            workspace config (detected by its keys, not run as a flow)
├── create_note.yaml       one user journey per file
├── edit_note.yaml
└── subflows/
    └── add_note.yaml      shared steps; not run on its own because "*" does not recurse
```

```yaml
# .maestro/config.yaml
flows:
  - "*"                    # top-level flows only; use "**" to recurse, "!path" to exclude
excludeTags:
  - wip
platform:                  # disableAnimations is honoured on Maestro Cloud only
  android:
    disableAnimations: true
  ios:
    disableAnimations: true
```

Tags go in each flow's header (`tags: [smoke]`). Filter with `--include-tags=smoke` or
`--exclude-tags=wip`. Several tags in one flag are OR; include plus exclude is AND.

Since 2.13, every flow and subflow file needs a config section (`appId: ...` then `---`).
`check-syntax` rejects a file that is only a list of commands.

## Selectors

| Selector | Android | iOS | Notes |
|---|---|---|---|
| `id` | `resource-id` | `accessibilityIdentifier` | Compose tags need `testTagsAsResourceId` on Android |
| `text` | text and `contentDescription` | text and `accessibilityLabel` | Changes with copy and locale |
| `index` | 0-based pick among matches | same | Combine with a regex `id` |
| `point` | `"50%, 50%"` or pixels | same | Last resort |
| `enabled`, `checked`, `focused`, `selected` | state filters | same | Use with `assertVisible` |

- `id` and `text` are regular expressions that must match the whole value. `- tapOn: Login` matches
  exactly "Login"; `text: ".*Login.*"` matches it anywhere.
- Escape regex characters (`.`, `$`, `[`, `(`) with `\` when the id or text contains them.
- A Compose row whose clickable node merges its children can expose one combined text on Android.
  Assert row content with a partial regex, or select the row by `id`.
- `description:` selects by `contentDescription` on Android. Do not put test ids in descriptions;
  screen readers read them aloud.

## Commands used most in KMP flows

```yaml
- launchApp:
    clearState: true          # Android: pm clear. iOS: reinstalls the app
    clearKeychain: true       # iOS only; clearState alone keeps Keychain items
    permissions:
      notifications: allow    # default is allow-all; set what the journey needs
    arguments:                # Android intent extras / iOS launch arguments
      useFakeBackend: true
- tapOn:
    id: save_note_button
    retryTapIfNoChange: true  # only for a button that ignores early taps
- inputText: Milk, eggs, bread
- eraseText                   # up to 50 chars; eraseText: 100 is the maximum
- assertVisible:
    id: note_row_.*
- assertNotVisible:
    id: loading_indicator
- extendedWaitUntil:
    visible:
      id: notes_list
    timeout: 20000
- waitForAnimationToEnd:
    timeout: 3000             # succeeds anyway when the timeout is reached
- scrollUntilVisible:
    element:
      id: note_row_42
- back                        # Android back; iOS has no system back
```

Check exact parameters for any other command with the MCP `cheat_sheet` tool or the command's page
under `docs.maestro.dev/reference/commands-available/`. Scroll `speed` must be 0-100 since 2.12.

## One flow, two platforms

- `appId: ${APP_ID}` in every flow and subflow header. Pass `-e APP_ID=...` per run, or the `env`
  input on the Cloud action. Variable names are case-sensitive.
- Read the Android id from `applicationId` plus any build-type `applicationIdSuffix` (a debug build
  is often `com.example.app.debug`). Read the iOS id from `PRODUCT_BUNDLE_IDENTIFIER` of the app
  target and configuration you install.
- Platform-only steps:

  ```yaml
  - runFlow:
      when:
        platform: iOS
      file: subflows/allow_photos_ios.yaml
  ```

- Do not branch on platform for something the app should do the same way on both. A branch there
  hides a parity bug; fix the app (`mobile-platform-parity` covers this).
- Android `back` has no iOS equivalent. Give the in-app back button an id (`editor_back_button`) and
  tap it on both platforms.

## Subflows and parameters

```yaml
# .maestro/subflows/add_note.yaml
appId: ${APP_ID}
---
- tapOn:
    id: add_note_button
- tapOn:
    id: editor_title_field
- inputText: ${TITLE}
- tapOn:
    id: save_note_button
```

```yaml
# caller
- runFlow:
    file: subflows/add_note.yaml
    env:
      TITLE: Groceries
```

- `${NAME || "default"}` gives a default when the parameter is missing.
- Constants in a subflow's `env` override the parent's parameters of the same name.
- Shell variables named `MAESTRO_*` are readable in flows (CLI only). Pass secrets that way or with
  `-e`; never commit them in YAML.
- CLI parameters are strings.

## Flake control

| Symptom | Cause | Fix |
|---|---|---|
| First assert times out on CI only | Cold start plus emulator boot exceeds ~7 s | `extendedWaitUntil` on the first screen; raise `MAESTRO_DRIVER_STARTUP_TIMEOUT` if the driver itself times out |
| Tap lands but nothing happens | Tapped during a transition | `waitForAnimationToEnd` after navigation, or `retryTapIfNoChange: true` on that tap |
| Next field not found while typing | Keyboard covers it | Tap the next field by id; scroll to it; on iOS avoid `hideKeyboard` |
| Typing fails on an iOS password field | iOS Password AutoFill blocks secure fields on the simulator | Use a test build without the autofill hint, or seed the session through `launchApp` `arguments` |
| Non-ASCII text fails on Android | Needs Maestro 2.7+ and a focused field | Pin 2.13.x and tap the field first |
| Passes alone, fails in the suite | Flows share data or order | `clearState: true` in every flow; create data inside the flow |
| Passes on Android, fails on iOS | Id missing from the iOS tree | Check `inspect_screen` on iOS; fix the tag, not the flow |
| Random failures on a busy runner | Animations, CPU contention | Disable animations on the emulator (the emulator action's `disable-animations: true`); one device per shard |

- `retry` takes `maxRetries` 0-3. Wrap one unstable step, never the whole flow; a retried flow
  hides real app bugs.
- Run the suite three times before calling it stable, and report the counts.
- Parallel runs: `maestro test --shards=<n>` (or `--shard-split` / `--shard-all`) across connected
  devices. `MAESTRO_SHARD_INDEX` is available inside flows.

## Reading a failure

- Since 2.7 each run writes a per-flow bundle: a screenshot before every step, the view hierarchy on
  failure, device logs and crash or ANR reports. `--test-output-dir <dir>` puts it somewhere CI can
  upload; `--debug-output <dir>` moves the debug log.
- `--format JUNIT --output report.xml` (or `HTML`) produces a report for CI.
- When a selector fails, open the failure hierarchy first. If the id is absent there, the problem is
  in the app's tags, not in the flow.
