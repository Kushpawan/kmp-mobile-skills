# Library version notes (December 2026)

What changed in the data-layer libraries that affects KMP client code, and what to do on an older
version. Read the project's versions in `gradle/libs.versions.toml` first. Apply a workaround
rather than upgrading a library as a side effect of another task; upgrade only when asked.

## Contents

1. [Current versions](#1-current-versions)
2. [Ktor client 3.6](#2-ktor-client-36)
3. [kotlinx.serialization 1.12 and 1.13](#3-kotlinxserialization-112-and-113)
4. [kotlinx.coroutines 1.11](#4-kotlinxcoroutines-111)
5. [kotlinx-datetime 0.7 and 0.8](#5-kotlinx-datetime-07-and-08)
6. [Sources](#6-sources)

## 1. Current versions

| Library | Latest stable on 3 Dec 2026 |
|---|---|
| Ktor | 3.6.2 (25 Nov 2026) |
| kotlinx.serialization | 1.13.0 (10 Nov 2026) |
| kotlinx.coroutines | 1.11.0 |
| kotlinx-datetime | 0.8.0 (7 May 2026) |
| Room | 3.0.x (`androidx.room3`); Room 2.8 (`androidx.room`) in existing apps |

## 2. Ktor client 3.6

| Issue | Fixed in | Effect on older Ktor | If you stay on it |
|---|---|---|---|
| [KTOR-9834](https://youtrack.jetbrains.com/issue/KTOR-9834) | 3.6.0 | Building an `HttpClient` on Android eagerly initialises SLF4J, whose provider lookup reads the APK; an ANR was reported when the client was built on the main thread at start-up | Build the client lazily and off the main thread, or set the `slf4j.provider` system property before Ktor first logs (SLF4J 2.x) |
| [KTOR-9891](https://youtrack.jetbrains.com/issue/KTOR-9891) | 3.6.0 | CIO on Kotlin/Native collapses above about 50 concurrent connections (lock contention; reported against the CIO server) | Use the Darwin engine on iOS |
| [KTOR-9827](https://youtrack.jetbrains.com/issue/KTOR-9827) | 3.6.0 | An `Authorization` header you set on a request marked with `markAsRefreshTokenRequest()` is removed by the bearer provider | Refresh through a plain client, or make `sendWithoutRequest` return `false` for the refresh path |
| KTOR-9817 | 3.6.0 | Darwin `CertificatePinner` over-releases Core Foundation references | Upgrade before shipping pinning on iOS |
| KTOR-9773 | 3.6.0 | OkHttp: cancelling a request can close the response body on the Android main thread | Upgrade |
| KTOR-9930 | 3.6.2 | 3.6.0 and 3.6.1 `ktor-serialization-kotlinx` expose `kotlinx-datetime:0.8.0-0.6.x-compat` as an API dependency; exporting kotlinx-datetime from an iOS framework then fails `linkReleaseFrameworkIosArm64` ("Following dependencies exported in the releaseFramework binary are not specified as API-dependencies") | Stay on 3.5.x or move to 3.6.2 |
| KTOR-9905 | 3.6.2 | The client can carry `Cookie` and other sensitive headers to a different host when following a redirect | Set `followRedirects = false` on clients that carry credentials, if the API never redirects across hosts |

## 3. kotlinx.serialization 1.12 and 1.13

- **1.12.0** (19 Oct 2026): JSON decoding wraps exceptions that are not already a
  `SerializationException` — for example an `IllegalArgumentException` from a DTO's
  `init { require(...) }` block or from a custom serializer — in `JsonDecodingException`, a
  subclass of the public `kotlinx.serialization.json.JsonException` (itself a
  `SerializationException`), with the JSON path and input. `MissingFieldException` is not wrapped;
  its message gains the JSON path.
- **1.13.0** (10 Nov 2026) reverts that wrapping ("the impact of the change was underestimated").
- So **name the version when triaging**. On 1.12.x a failure thrown inside a DTO arrives as
  `JsonDecodingException`; on 1.13.0 and on 1.11 and earlier it arrives as the original exception
  (for example `IllegalArgumentException`), which a mapping that only knows
  `SerializationException` reports as an unknown error. Through `body()`, check whether Ktor
  wrapped it in `JsonConvertException` (a `ContentConvertException`).
- Make the flip irrelevant: no validation in DTO `init` blocks or custom serializers — DTOs stay
  nullable and the mapper validates — and catch `SerializationException` plus Ktor's
  `ContentConvertException` rather than a version-specific subclass.
- 1.12.0 also limits JSON nesting depth (a deeply nested document fails with
  `JsonDecodingException` instead of a stack overflow) and stabilises `JsonNamingStrategy`,
  `ContextualSerializer` and the `kotlin.time.Instant` and `kotlin.uuid.Uuid` serializers.

## 4. kotlinx.coroutines 1.11

- **`CoroutineDispatcher` as a context key is deprecated.** Replace
  `coroutineContext[CoroutineDispatcher]` with `coroutineContext[ContinuationInterceptor]`. Better still, inject a
  `DispatcherProvider` and never inspect the current dispatcher.
- **`shareIn` / `stateIn` with R8.** Before 1.11.0, an R8 optimisation could let the coroutine that
  runs `shareIn` / `stateIn` be garbage-collected (kotlinx.coroutines #4646): a repository flow
  stops updating in minified release builds only. Upgrade to 1.11.0; if you cannot, read #4646 for
  the affected pattern and test the minified release build, not just debug.
- **Passing a `Job` to a builder** (`scope.launch(Job()) { }`) is now marked deprecated by lint
  functions; it detaches the coroutine from its parent and breaks structured concurrency.
- 1.11.0 also fixes `flowOn` with `ThreadContextElement` and a `SharedFlow` invalid state when a
  subscriber and an emitter are cancelled together.

## 5. kotlinx-datetime 0.7 and 0.8

- 0.7.0 removed `kotlinx.datetime.Instant` and `Clock` in favour of `kotlin.time.Instant` and
  `kotlin.time.Clock`; 0.7.1 added type aliases to ease migration; 0.8.0 ships the old classes only
  in a separate compatibility artifact (`0.8.0-0.6.x-compat`).
- Use `kotlin.time.Instant` in DTOs and domain models. Its serializers live in
  kotlinx.serialization (1.9.0+), not in kotlinx-datetime.
- 0.8.0 adds non-throwing `parseOrNull` extensions for datetime entities — useful in mappers that
  must not fail a whole response on one bad date.
- 0.8.0 deprecates `TimeZone` serialization: store and send the zone id string instead.

## 6. Sources

- Ktor: <https://github.com/ktorio/ktor/blob/main/CHANGELOG.md>
- kotlinx.serialization: <https://github.com/Kotlin/kotlinx.serialization/blob/master/CHANGELOG.md>
- kotlinx.coroutines: <https://github.com/Kotlin/kotlinx.coroutines/blob/master/CHANGES.md>
- kotlinx-datetime: <https://github.com/Kotlin/kotlinx-datetime/releases>
