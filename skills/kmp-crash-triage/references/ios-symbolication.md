# iOS crash reports and symbolication — depth

Contents

1. Where crash reports live
2. Reading a report: `.crash` text and `.ips` JSON
3. Symbolicating, and finding the right dSYM

## 1. Where crash reports live

| Situation | Where |
|---|---|
| TestFlight and App Store users | Xcode Organizer → Crashes (symbolicated when dSYMs were included at upload). TestFlight users share crashes automatically. |
| A device you can connect | Xcode's device window (Devices and Simulators, or the device hub in newer Xcode) → device logs / crash reports |
| A device you cannot connect | On the device: Settings → Privacy & Security → Analytics & Improvements → Analytics Data. App crashes are named `<AppBinaryName>_<DateTime>`; memory kills `JetsamEvent_<DateTime>`. Share the file. |
| Simulator | `~/Library/Logs/DiagnosticReports/` on the Mac |
| While debugging | Xcode intercepts the crash and **no report is written**. Debug → Detach (or `detach` in LLDB) to let the app finish crashing. |
| Third-party reporter | Crashlytics, Bugsnag, Sentry dashboards — only as good as the dSYMs uploaded to them |
| In-app | MetricKit `MXCrashDiagnostic` / `MXHangDiagnostic` payloads, delivered on a later launch |

**MetricKit is a watch item.** At WWDC26 Apple said MetricKit is being rebuilt with a Swift-first
API, that much of the existing API is marked to be deprecated, and mentioned new Crash Report
Extensions. Keep existing `MXCrashDiagnostic` collection working, but check Apple's current
MetricKit documentation before writing new crash-collection code against it.

Also capture the Xcode console or device log around the crash: Kotlin/Native prints
`Uncaught Kotlin exception: <class>: <message>` followed by the Kotlin stack before aborting.

## 2. Reading a report: `.crash` text and `.ips` JSON

Since iOS 15 / macOS 12, crash reports are `.ips` files: **two JSON objects**. Line 1 is metadata
(`bug_type` `309` means a crash report); the rest is the report. Xcode and Console render it as the
familiar text layout.

Key fields in the report object:

| Field | Meaning |
|---|---|
| `exception.type`, `exception.signal` | e.g. `EXC_CRASH` / `SIGABRT`, `EXC_BAD_ACCESS` / `SIGSEGV` |
| `termination` | who terminated the process and why (watchdog codes appear here) |
| `faultingThread` | index into `threads` of the crashed thread |
| `threads[].frames[]` | `imageIndex` (into `usedImages`), `imageOffset`, `symbol` when symbolicated |
| `usedImages[]` | `name`, `uuid`, `base` (load address), `arch` |
| `lastExceptionBacktrace` | backtrace of an Objective-C / C++ language exception, when there was one |
| `asi` | application-specific information strings |

**JSON numbers are decimal.** Runtime address = `base + imageOffset`; convert to hex before passing
to `atos`. A stdlib-only helper that prints the faulting thread in `atos`-ready form:

```python
# Run with: python3 -I ips_frames.py MyApp-2025-01-01-120000.ips
import json, sys

with open(sys.argv[1]) as f:
    header = json.loads(f.readline())
    report = json.loads(f.read())

if str(header.get("bug_type")) != "309":
    sys.exit(f"not a crash report (bug_type={header.get('bug_type')})")

images = report["usedImages"]
for i, frame in enumerate(report["threads"][report["faultingThread"]]["frames"]):
    image = images[frame["imageIndex"]]
    base = image["base"]
    print(f'{i:3} {image.get("name", "?"):28} uuid={image.get("uuid", "?")} '
          f'load=0x{base:x} addr=0x{base + frame["imageOffset"]:x} {frame.get("symbol", "")}')
```

## 3. Symbolicating, and finding the right dSYM

**Match the UUID first.** Every binary image in the report has a build UUID. The dSYM must have
the same one:

```bash
dwarfdump --uuid MyApp.app.dSYM                     # app (and any static Kotlin framework inside it)
dwarfdump --uuid Shared.framework.dSYM              # dynamic Kotlin framework
mdfind "com_apple_xcode_dsym_uuids == <UUID>"       # find a dSYM on this Mac by UUID
```

Archived builds keep dSYMs inside the `.xcarchive` (`dSYMs/`) under
`~/Library/Developer/Xcode/Archives/`.

**Where the Kotlin code's symbols are:**

- **Dynamic framework** — Kotlin code is its own image in the report (e.g. `Shared`). Kotlin/Native
  produces `<Name>.framework.dSYM` next to release frameworks by default, e.g.
  `shared/build/bin/iosArm64/releaseFramework/Shared.framework.dSYM`. It must be uploaded to the
  crash reporter **in addition to** the app's dSYM.
- **Static framework** — Kotlin code is linked into the app executable, so its frames belong to the
  app image and resolve through the app's dSYM. Confirm by checking that `atos` returns a `kfun:`
  name for one of those frames.

**Tools, from least to most manual:**

```bash
# 1. Open the .ips / .crash in Xcode, or use the Organizer — symbolicates with dSYMs it can find.
# 2. LLDB-based, whole report:
xcrun crashlog MyApp-2025-01-01-120000.ips
# 3. Apple's script for JSON reports (path inside Xcode.app):
#    Contents/SharedFrameworks/CoreSymbolicationDT.framework/Resources/CrashSymbolicator.py
#    It needs every dSYM the report references; see `python3 CrashSymbolicator.py --help`.
python3 CrashSymbolicator.py MyApp.ips -d MyApp.app.dSYM -o symbolicated.ips
# 4. Single addresses. Point -o at the DWARF file inside the dSYM bundle, not the bundle itself.
atos -arch arm64 -o Shared.framework.dSYM/Contents/Resources/DWARF/Shared \
  -l 0x104a6c000 -i 0x104b1f2a8
```

`-i` expands inlined frames; `-dedup` expands `<deduplicated_symbol>` frames from release builds.
OS framework frames need the device symbols for that OS version, which Xcode downloads when the
device is connected.

**Optional tool:** [Axiom `axsym`](https://github.com/CharlesWiltgen/Axiom/blob/main/docs/reference/axsym-ref.md)
(MIT, linked not bundled) symbolicates `.ips`, MetricKit and legacy `.crash` reports with automatic
dSYM discovery. It covers the Swift side; still check that a dynamic Kotlin framework's own dSYM is
found and that its frames come back as `kfun:` names.
