# HttpClient factory for Kotlin Multiplatform

One factory in `commonMain` builds every client the app uses. Platform code only chooses the engine.
APIs below are Ktor client 3.x (3.6.2 is current on 3 Dec 2026) and kotlinx.serialization 1.7+
(1.13.0 current). Bearer auth plugs into the factory's `configureAuth` parameter.

## Contents

1. [Dependencies](#1-dependencies)
2. [One shared Json](#2-one-shared-json)
3. [Engines per platform](#3-engines-per-platform)
4. [The factory](#4-the-factory)
5. [Timeouts](#5-timeouts)
6. [Logging without leaking secrets](#6-logging-without-leaking-secrets)
7. [Certificate pinning](#7-certificate-pinning)

## 1. Dependencies

`gradle/libs.versions.toml` — keep the Ktor 3.x version the catalog already pins:

```toml
[libraries]
ktor-client-core = { module = "io.ktor:ktor-client-core", version.ref = "ktor" }
ktor-client-content-negotiation = { module = "io.ktor:ktor-client-content-negotiation", version.ref = "ktor" }
ktor-serialization-kotlinx-json = { module = "io.ktor:ktor-serialization-kotlinx-json", version.ref = "ktor" }
ktor-client-logging = { module = "io.ktor:ktor-client-logging", version.ref = "ktor" }
ktor-client-auth = { module = "io.ktor:ktor-client-auth", version.ref = "ktor" }
ktor-client-okhttp = { module = "io.ktor:ktor-client-okhttp", version.ref = "ktor" }
ktor-client-darwin = { module = "io.ktor:ktor-client-darwin", version.ref = "ktor" }
ktor-client-mock = { module = "io.ktor:ktor-client-mock", version.ref = "ktor" }

[plugins]
kotlinSerialization = { id = "org.jetbrains.kotlin.plugin.serialization", version.ref = "kotlin" }
```

`shared/build.gradle.kts`:

```kotlin
plugins {
    alias(libs.plugins.kotlinSerialization)
}

kotlin {
    sourceSets {
        commonMain.dependencies {
            implementation(libs.ktor.client.core)
            implementation(libs.ktor.client.content.negotiation)
            implementation(libs.ktor.serialization.kotlinx.json)
            implementation(libs.ktor.client.logging)
            implementation(libs.ktor.client.auth)
        }
        androidMain.dependencies { implementation(libs.ktor.client.okhttp) }
        iosMain.dependencies { implementation(libs.ktor.client.darwin) }
        commonTest.dependencies { implementation(libs.ktor.client.mock) }
    }
}
```

## 2. One shared Json

```kotlin
// commonMain — core/network/AppJson.kt
val AppJson: Json = Json {
    ignoreUnknownKeys = true   // a field added server-side must not break installed apps
    explicitNulls = false      // encode: omit null properties; decode: absent nullable property is null
    // isLenient stays false: accepting malformed JSON hides server bugs
    // coerceInputValues = true would turn null / unknown enum values into the property default
}
```

Use `AppJson` in the client and in every serialization test. A test with its own `Json` proves nothing
about production.

Time and ids: use `kotlin.time.Instant` (ISO-8601 string serializer built into
kotlinx.serialization 1.9.0+, stable since 1.12.0) and `kotlin.uuid.Uuid` (serializer stable since
1.12.0); `kotlinx.datetime.Instant` is deprecated. A malformed value fails the **whole** response,
so decode them directly only when the contract is strict — otherwise keep a `String?` and parse in
the mapper.

## 3. Engines per platform

```kotlin
// commonMain — core/network/PlatformHttpEngine.kt
expect fun platformHttpEngine(): HttpClientEngine

// androidMain — core/network/PlatformHttpEngine.android.kt
actual fun platformHttpEngine(): HttpClientEngine = OkHttp.create()

// iosMain — core/network/PlatformHttpEngine.ios.kt
actual fun platformHttpEngine(): HttpClientEngine = Darwin.create()
```

Engine-specific tuning goes in the `create { }` block, for example
`OkHttp.create { config { retryOnConnectionFailure(true) } }`. Two clients may share one engine
instance; a client does not close an engine it was given.

## 4. The factory

```kotlin
// commonMain — core/network/HttpClientFactory.kt
import io.ktor.client.HttpClient
import io.ktor.client.HttpClientConfig
import io.ktor.client.engine.HttpClientEngine
import io.ktor.client.plugins.HttpTimeout
import io.ktor.client.plugins.contentnegotiation.ContentNegotiation
import io.ktor.client.plugins.defaultRequest
import io.ktor.client.plugins.logging.LogLevel
import io.ktor.client.plugins.logging.Logger
import io.ktor.client.plugins.logging.Logging
import io.ktor.client.request.header
import io.ktor.http.HttpHeaders
import io.ktor.serialization.kotlinx.json.json

data class NetworkConfig(
    val baseUrl: String,       // must end with "/" — e.g. "https://api.example.com/v1/"
    val isDebug: Boolean,
    val userAgent: String,
)

/** Bridges Ktor's logging to the project's logger (Kermit, Napier, …), never to println. */
fun interface HttpLogger {
    fun log(message: String)
}

private val SensitiveHeaders = listOf(HttpHeaders.Authorization, HttpHeaders.Cookie, HttpHeaders.SetCookie)

fun createHttpClient(
    engine: HttpClientEngine,
    config: NetworkConfig,
    httpLogger: HttpLogger,
    configureAuth: (HttpClientConfig<*>.() -> Unit)? = null,
): HttpClient = HttpClient(engine) {
    // Non-2xx throws ResponseException (ClientRequestException for 4xx, ServerResponseException for 5xx)
    // instead of trying to parse an error body as the success type.
    expectSuccess = true

    install(ContentNegotiation) { json(AppJson) }

    install(HttpTimeout) {
        requestTimeoutMillis = 30_000
        socketTimeoutMillis = 30_000
        connectTimeoutMillis = 15_000                // the Darwin engine ignores this one
    }

    install(Logging) {
        logger = object : Logger {
            override fun log(message: String) = httpLogger.log(message)
        }
        level = if (config.isDebug) LogLevel.HEADERS else LogLevel.NONE
        sanitizeHeader { name -> SensitiveHeaders.any { it.equals(name, ignoreCase = true) } }
    }

    configureAuth?.invoke(this)

    defaultRequest {
        url(config.baseUrl)
        header(HttpHeaders.UserAgent, config.userAgent)
    }
}
```

The client is a long-lived singleton. Do not create or `close()` one per request.

## 5. Timeouts

- Per request: `client.post("uploads") { timeout { requestTimeoutMillis = 120_000 } }`.
- `HttpRequestTimeoutException`, `ConnectTimeoutException` and `SocketTimeoutException` all extend
  `kotlinx.io.IOException`, as does the Darwin engine's `DarwinHttpRequestException`. Map them
  in one place — the repository's error boundary — and check the timeout types before `IOException`.
- The Darwin engine supports request and socket timeouts but not connect timeouts.
- Budgets that are too tight on cellular networks produce fast-looking failures that sync retry
  loops then amplify. Choose values from measured latency on real devices, not from Wi-Fi.

## 6. Logging without leaking secrets

- `LogLevel.NONE`, `INFO`, `HEADERS`, `BODY`, `ALL`. `sanitizeHeader { }` replaces matching header
  values with `***`. **Bodies are never sanitised** — login and refresh responses carry tokens in
  the body. Keep `BODY`/`ALL` out of release builds.
- In debug, `filter { request -> !request.url.encodedPath.startsWith("/v1/auth") }` keeps auth
  traffic out of the log while other calls log at a higher level (`encodedPath` on the request's
  `URLBuilder` needs `import io.ktor.http.encodedPath`).
- Bind `HttpLogger` to the project's logger. Kermit: `HttpLogger { Logger.withTag("HTTP").d { it } }`.
  Napier: `HttpLogger { Napier.d(it, tag = "HTTP") }`. `println` and `NSLog` bypass any redaction the
  logger does.
- On-device network inspectors belong in debug-only dependencies, compiled out of release — not
  hidden behind a runtime flag.

## 7. Certificate pinning

Only pin when your threat model needs it, and pin at least two keys (current and backup) or a
certificate rotation bricks every installed app. On iOS, pin with Ktor 3.6.0 or later: earlier
Darwin `CertificatePinner` builds over-release Core Foundation references (KTOR-9817).

```kotlin
// androidMain
OkHttp.create {
    config {
        certificatePinner(
            CertificatePinner.Builder()
                .add("api.example.com", "sha256/<current-key-hash>", "sha256/<backup-key-hash>")
                .build()
        )
    }
}

// iosMain — io.ktor.client.engine.darwin.certificates.CertificatePinner
Darwin.create {
    handleChallenge(
        CertificatePinner.Builder()
            .add("api.example.com", "sha256/<current-key-hash>", "sha256/<backup-key-hash>")
            .build()
    )
}
```
