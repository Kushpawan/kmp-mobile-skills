# Kotlin exceptions on iOS — depth

Contents

1. Kotlin frames and how Kotlin exceptions crash on iOS
2. Capturing Kotlin stacks: unhandled-exception hook and CrashKiOS

## 1. Kotlin frames and how Kotlin exceptions crash on iOS

**Kotlin symbols** start with `kfun:`, followed by the package, class, function and signature, for
example:

```text
kfun:com.example.app.notes.NotesRepository#find(kotlin.String){}com.example.app.notes.Note?    member
kfun:com.example.app.notes#toDomain__at__com.example.app.notes.NoteDto(){}com.example.app.notes.Note   extension
kfun:com.example.app.notes.NotesRepository#load#suspend(kotlin.String;kotlin.coroutines.Continuation<com.example.app.notes.Note>){}kotlin.Any?   suspend
```

`nm` and some tools show a leading underscore (`_kfun:`). The exact mangling varies between Kotlin
versions; the package and class always map to a source file. The same names work as LLDB
breakpoints (`b kfun:…`).

**How a Kotlin exception becomes a crash.** An exception that reaches the edge of Kotlin code
uncaught goes to the Kotlin/Native unhandled-exception path: the installed hook runs if there is
one; otherwise the runtime prints `Uncaught Kotlin exception: …` with the Kotlin stack and calls
`abort()`. The report shows `EXC_CRASH (SIGABRT)`. Edges include:

- **A Swift/ObjC call into Kotlin that throws.** Swift has checked errors; Kotlin does not. Only
  exceptions that are instances (or subclasses) of the classes in the function's `@Throws` list
  become an `NSError` / Swift `throws`. Every other exception reaching Swift is unhandled and
  terminates the program.
  - Non-`suspend` function **without** `@Throws`: no Kotlin exception propagates — any throw
    crashes.
  - `suspend` function **without** `@Throws`: only `CancellationException` propagates (as
    `NSError`); anything else crashes.
- **A coroutine root with no handler.** On Kotlin/Native, an exception that escapes a `launch` with
  no `CoroutineExceptionHandler` ends in `processUnhandledException`: the hook runs if set,
  otherwise the app terminates. On Android the same code crashes with a JVM trace through the
  thread's uncaught-exception handler — same bug, different evidence.
- **Top-level `main()` or a `Worker` boundary.**

Because the crash happens where control leaves Kotlin, Apple's crashed-thread backtrace often ends
at the **Swift→Kotlin call site** with `abort()` above it, not at the `throw`. Get the throw site
from the console output, or capture it with a hook (section 2).

**Fix patterns:**

```kotlin
// commonMain — a Swift-facing API that never lets an exception escape.
class NotesFacade(private val repository: NotesRepository) {
    suspend fun loadNote(id: String): NoteResult = try {
        NoteResult.Loaded(repository.load(id))
    } catch (e: CancellationException) {
        throw e                       // must propagate; Swift sees it as an NSError
    } catch (e: NoteNotFoundException) {
        NoteResult.NotFound(id)
    }
}

// Alternative when Swift should use do/catch: declare exactly what can be thrown.
@Throws(NoteNotFoundException::class, CancellationException::class)
suspend fun loadNoteOrThrow(id: String): Note = repository.load(id)
```

Anything not listed still crashes, so `@Throws` is a contract to keep in sync with the
implementation — a result type is harder to get wrong.

## 2. Capturing Kotlin stacks: unhandled-exception hook and CrashKiOS

Crash reporters on iOS record the threads at the moment of the crash, which for Kotlin is the
abort, not the throw. To get the Kotlin stack:

**Your own hook** (Kotlin/Native, `kotlin.native` package, experimental API):

```kotlin
// iosMain — call once at app start, before any Kotlin work runs.
@OptIn(ExperimentalNativeApi::class)
fun installUnhandledExceptionReporting(report: (Throwable) -> Unit) {
    setUnhandledExceptionHook { throwable ->
        report(throwable)                          // log / record as fatal with your reporter
        terminateWithUnhandledException(throwable) // keep the default "crash" behaviour
    }
}
```

`setUnhandledExceptionHook` returns the previous hook, and a new one replaces it. Decide which
component owns the hook — your code or the crash-reporter integration — and install it once. End a
terminating hook with `terminateWithUnhandledException`; a hook that returns normally lets
`processUnhandledException` return, so the app keeps running in whatever state the failure left.

**CrashKiOS** ([touchlab/CrashKiOS](https://github.com/touchlab/CrashKiOS)) records Kotlin crashes
and non-fatals in Firebase Crashlytics or Bugsnag with symbolicated Kotlin frames:

```toml
# gradle/libs.versions.toml — use the latest CrashKiOS release
[versions]
crashkios = "x.y.z"

[libraries]
crashkios-crashlytics = { module = "co.touchlab.crashkios:crashlytics", version.ref = "crashkios" }
crashkios-bugsnag = { module = "co.touchlab.crashkios:bugsnag", version.ref = "crashkios" }
```

```kotlin
// shared/build.gradle.kts — commonMain.dependencies { implementation(libs.crashkios.crashlytics) }

// iosMain — called from the iOS app's startup code, after the Crashlytics SDK is configured.
fun startCrashReporting() {
    enableCrashlytics()                       // switch from no-op to the real implementation
    setCrashlyticsUnhandledExceptionHook()    // record uncaught Kotlin exceptions
}
```

- The iOS app still adds the Crashlytics (or Bugsnag) SDK itself.
- **Dynamic framework:** apply the `co.touchlab.crashkios.crashlyticslink` (or `…bugsnaglink`)
  Gradle plugin to fix undefined-symbol link errors, and add a build phase that uploads the Kotlin
  framework's dSYM with Crashlytics' `upload-symbols`. Static frameworks need neither.
- Bugsnag uses `startBugsnag(config)` and `enableBugsnag()` instead.
