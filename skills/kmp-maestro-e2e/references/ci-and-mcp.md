# Maestro MCP, pinned installs and CI

- [Maestro MCP server](#maestro-mcp-server)
- [Pinned CLI install](#pinned-cli-install)
- [GitHub Actions, self-hosted](#github-actions-self-hosted)
- [Maestro Cloud](#maestro-cloud)
- [CI environment variables](#ci-environment-variables)

Versions checked on 3 Dec 2026: Maestro CLI 2.13.0 (GitHub release `cli-2.13.0`, 27 Nov 2026),
`mobile-dev-inc/action-maestro-cloud` v3.1.0, `ReactiveCircus/android-emulator-runner` v2.38.0,
`actions/upload-artifact` v7. Re-check the releases pages before you bump a pin.

## Maestro MCP server

The server ships inside the Maestro CLI and runs over stdio with `maestro mcp`. Nothing else is
installed.

```bash
claude mcp add maestro -- maestro mcp          # Claude Code (add --scope project to share it)
```

Other agents: a stdio server with command `maestro` and argument `mcp`. If the agent starts from a
minimal shell (Claude Desktop, some IDEs), give the full path to `maestro` and set `JAVA_HOME`.

Tools listed in the official docs:

| Tool | Use it to |
|---|---|
| `list_devices` | List local Android emulators, iOS simulators and Chromium targets |
| `inspect_screen` | Get the current view hierarchy as compact JSON. Call before targeting elements and after every UI change |
| `take_screenshot` | Capture the screen when the hierarchy is ambiguous |
| `run` | Run exactly one of: inline `yaml`, a list of `files`, or a `dir` with `include_tags` / `exclude_tags`. Validates syntax as part of the call |
| `cheat_sheet` | Get the Maestro command and syntax cheat sheet. Works without Cloud login |
| `list_cloud_devices` | List valid `{ device_model, device_os }` pairs on Maestro Cloud |
| `run_on_cloud` | Submit flows and an app binary to Maestro Cloud; optional `priority` (`low`, `normal`, `high`); returns Cloud `warnings` since 2.13 |
| `get_cloud_run_status` | Poll a Cloud run until it is `SUCCESS`, `ERROR`, `CANCELED` or `WARNING` |
| `open_maestro_viewer` | Return the URL of Maestro Viewer, which mirrors the device and the commands being run |

The 2.7.0 changelog also announces a `describe_cloud_run` tool. Trust the tool list your installed
server reports over this table. The three Cloud tools need `maestro login` or `MAESTRO_CLOUD_API_KEY`.

Agent loop for a new flow:

1. `list_devices`; pick the booted emulator or simulator. Install the debug build first (Maestro does
   not build or install the app).
2. `run` with inline YAML: `appId: <id>` / `---` / `- launchApp`.
3. `inspect_screen`. Copy ids from the output; never guess them from the Kotlin source alone.
4. Add a few steps, `run` them inline, `inspect_screen` again. Repeat to the end of the journey.
5. Write the steps to `.maestro/<journey>.yaml` with `appId: ${APP_ID}`.
6. `run` with `files` on the second platform. A failure here usually means a missing id on that
   platform, not a flow bug.

## Pinned CLI install

Pin the CLI in CI. An unpinned install changes behaviour between runs; 2.13.0 alone changed
`check-syntax` exit codes. The release zip contains `maestro/bin/maestro`.

```bash
# Linux or macOS runner. Bump both values together, from the release's checksums_sha256.txt.
MAESTRO_VERSION=2.13.0
MAESTRO_SHA256=ccc536679ed35e3a84b7e9e5c364f2371204c291fb331fec8c00e3e496dda5ff
curl -fsSL -o maestro.zip \
  "https://github.com/mobile-dev-inc/Maestro/releases/download/cli-${MAESTRO_VERSION}/maestro.zip"
echo "${MAESTRO_SHA256}  maestro.zip" | shasum -a 256 -c -     # sha256sum -c - also works on Linux
unzip -q maestro.zip -d "$HOME/maestro-cli"
echo "$HOME/maestro-cli/maestro/bin" >> "$GITHUB_PATH"        # or export PATH locally
```

The zip is about 350 MB. Cache it with `actions/cache` keyed on `MAESTRO_VERSION` if download time
matters. On macOS the Homebrew tap (`mobile-dev-inc/tap/maestro`) is fine for laptops, but it
installs the tap's current release, so check `maestro --version` afterwards.

## GitHub Actions, self-hosted

Run Android on Linux and iOS on macOS, in parallel. Runner labels and Xcode pinning for the iOS job
come from `kmp-ci-github-actions`; do not duplicate them here.

```yaml
# .github/workflows/e2e.yml (excerpt)
jobs:
  android-e2e:
    runs-on: ubuntu-latest
    timeout-minutes: 45
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: '17'
      - uses: gradle/actions/setup-gradle@v6
      - name: Enable KVM group perms
        run: |
          echo 'KERNEL=="kvm", GROUP="kvm", MODE="0666", OPTIONS+="static_node=kvm"' | sudo tee /etc/udev/rules.d/99-kvm4all.rules
          sudo udevadm control --reload-rules
          sudo udevadm trigger --name-match=kvm
      - name: Install Maestro (pinned)
        run: |   # the script from "Pinned CLI install"
          ...
      - run: ./gradlew :androidApp:assembleDebug
      - uses: reactivecircus/android-emulator-runner@v2.38.0
        with:
          api-level: 35
          arch: x86_64
          disable-animations: true
          # one line joined with &&, so a failed install stops the run
          script: adb install -r androidApp/build/outputs/apk/debug/androidApp-debug.apk && maestro --platform android test -e APP_ID=com.example.app --format JUNIT --output build/maestro/android.xml --test-output-dir build/maestro/android .maestro/
      - if: always()
        uses: actions/upload-artifact@v7
        with:
          name: maestro-android
          path: build/maestro/android*

  ios-e2e:
    runs-on: macos-26            # pick the label for your Kotlin/Xcode pair (kmp-ci-github-actions)
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-java@v6
        with:
          distribution: temurin
          java-version: '17'
      - uses: gradle/actions/setup-gradle@v6
      - name: Install Maestro (pinned)
        run: |
          ...
      - name: Build for the simulator
        run: |
          xcodebuild -project iosApp/iosApp.xcodeproj -scheme iosApp -configuration Debug \
            -sdk iphonesimulator -destination 'generic/platform=iOS Simulator' \
            -derivedDataPath build/ios build
      - name: Boot a simulator and install
        run: |
          xcrun simctl list devices available            # choose a name this image has
          xcrun simctl boot "iPhone 17" || true
          xcrun simctl bootstatus "iPhone 17" -b
          xcrun simctl install booted build/ios/Build/Products/Debug-iphonesimulator/iosApp.app
      - name: Run flows
        env:
          MAESTRO_DRIVER_STARTUP_TIMEOUT: '180000'
        run: maestro --platform ios test -e APP_ID=com.example.app.ios --format JUNIT --output build/maestro/ios.xml --test-output-dir build/maestro/ios .maestro/
      - if: always()
        uses: actions/upload-artifact@v7
        with:
          name: maestro-ios
          path: build/maestro/ios*
```

Adjust module names, APK path, scheme, app name and simulator name to what Step 0 found. Keep
`timeout-minutes` so a hung simulator does not burn a macOS runner for six hours.

The uploaded folder holds screenshots, view hierarchies and logs, and anyone who can read the repository's
Actions runs can download it. Use a throwaway test account and test data, and set a short `retention-days`.

## Maestro Cloud

Use it when macOS minutes or device variety are the bottleneck. It needs a Maestro Cloud plan,
an API key and a project id stored as repository secrets. Every run uploads the app binary and the
`.maestro/` folder to Maestro's servers, so ask the user first and upload a build with no production keys.

```yaml
- uses: mobile-dev-inc/action-maestro-cloud@v3.1.0
  with:
    api-key: ${{ secrets.MAESTRO_API_KEY }}
    project-id: ${{ secrets.MAESTRO_PROJECT_ID }}
    app-file: androidApp/build/outputs/apk/debug/androidApp-debug.apk   # iOS: a zip of the simulator .app
    workspace: .maestro
    env: |
      APP_ID=com.example.app
    maestro-cli-version: 2.13.0
    device-os: android-34          # values from `maestro list-cloud-devices`
```

- The docs page still shows `@v2.0.2`; the latest release is v3.1.0. Read its `action.yml` for the
  inputs your pin supports.
- Cloud honours `platform.android.disableAnimations` and `platform.ios.disableAnimations` in
  `config.yaml`; local runs ignore them.
- From the CLI: `maestro cloud --app-file <apk|zip> --flows .maestro/ -e APP_ID=...`, with
  `--device-model` / `--device-os` and `--priority low|normal|high` (2.12+).

## CI environment variables

| Variable | Purpose |
|---|---|
| `MAESTRO_DRIVER_STARTUP_TIMEOUT` | Milliseconds to wait for the driver. Docs give defaults of 15000 (Android) and 120000 (iOS); raise on slow runners |
| `MAESTRO_CLOUD_API_KEY` | Cloud authentication for `maestro cloud` and the MCP Cloud tools |
| `MAESTRO_CLI_NO_ANALYTICS` | `true` turns off analytics |
| `MAESTRO_DISABLE_UPDATE_CHECK` | `true` stops the new-version check |
| `MAESTRO_*` (any other) | Readable inside flows; use for secrets instead of committing them |
