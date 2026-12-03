# Bearer auth and token refresh

Ktor's `Auth` plugin with the `bearer` provider is the one place that attaches tokens, refreshes
them on a 401 and retries the request. Within one client it runs a single refresh at a time, so
concurrent 401s do not each spend the refresh token. APIs below are Ktor client 3.x; version notes
for 3.6 are in section 6.

## Contents

1. [Session contracts](#1-session-contracts)
2. [Installing bearer auth](#2-installing-bearer-auth)
3. [The refresh request](#3-the-refresh-request)
4. [Rules that prevent the classic bugs](#4-rules-that-prevent-the-classic-bugs)
5. [Two clients in DI](#5-two-clients-in-di)
6. [Ktor version notes](#6-ktor-version-notes)

## 1. Session contracts

Keep Ktor types out of your session interfaces so they stay testable and usable from Swift:

```kotlin
// commonMain — core/session/SessionContracts.kt
data class SessionTokens(val accessToken: String, val refreshToken: String) {
    override fun toString(): String = "SessionTokens(***)"   // the generated toString would print both tokens
}

interface SessionTokenStore {           // backed by secure storage — see kmp-secure-storage
    suspend fun read(): SessionTokens?
    suspend fun write(tokens: SessionTokens)
    suspend fun clear()
}

fun interface TokenRefresher {
    /** Returns null when the server rejects the refresh token. Throws on transport failure. */
    suspend fun refresh(refreshToken: String): SessionTokens?
}
```

## 2. Installing bearer auth

```kotlin
// commonMain — core/network/BearerAuth.kt
fun HttpClientConfig<*>.installBearerAuth(
    apiHost: String,
    tokenStore: SessionTokenStore,
    tokenRefresher: TokenRefresher,
    onSessionExpired: () -> Unit,
) {
    install(Auth) {
        bearer {
            loadTokens {
                tokenStore.read()?.let { BearerTokens(it.accessToken, it.refreshToken) }
            }
            refreshTokens {
                val stored = tokenStore.read() ?: return@refreshTokens null
                if (stored.accessToken != oldTokens?.accessToken) {
                    // Someone refreshed while this request was in flight: reuse, don't rotate twice.
                    return@refreshTokens BearerTokens(stored.accessToken, stored.refreshToken)
                }
                // Throws on a transport failure: the caller gets a network error and stays signed in.
                val fresh = tokenRefresher.refresh(stored.refreshToken)
                if (fresh == null) {                       // the server rejected the refresh token
                    tokenStore.clear()
                    onSessionExpired()
                    return@refreshTokens null              // the original 401 reaches the caller
                }
                tokenStore.write(fresh)
                BearerTokens(fresh.accessToken, fresh.refreshToken)
            }
            // The bearer provider attaches the token to every request by default.
            // Limit it to your API so tokens never reach CDNs or pre-signed upload URLs.
            sendWithoutRequest { request -> request.url.host == apiHost }
        }
    }
}
```

The `createHttpClient(engine, config, httpLogger, configureAuth)` factory takes this as its
`configureAuth` lambda.

## 3. The refresh request

The refresher calls the refresh endpoint with the **plain** client, so the refresh request cannot
trigger another refresh:

```kotlin
// commonMain — core/session/KtorTokenRefresher.kt
@Serializable
private data class RefreshRequestDto(@SerialName("refresh_token") val refreshToken: String)

@Serializable
private data class RefreshResponseDto(
    @SerialName("access_token") val accessToken: String? = null,
    @SerialName("refresh_token") val refreshToken: String? = null,
)

class KtorTokenRefresher(private val plainClient: HttpClient) : TokenRefresher {
    override suspend fun refresh(refreshToken: String): SessionTokens? = try {
        val dto: RefreshResponseDto = plainClient.post("auth/refresh") {
            contentType(ContentType.Application.Json)
            setBody(RefreshRequestDto(refreshToken))
        }.body()
        dto.accessToken?.let { access ->
            SessionTokens(accessToken = access, refreshToken = dto.refreshToken ?: refreshToken)
        }
    } catch (e: ClientRequestException) {
        // 400/401 from the refresh endpoint is a definitive "session over". Anything else propagates.
        if (e.response.status == HttpStatusCode.Unauthorized || e.response.status == HttpStatusCode.BadRequest) null
        else throw e
    }
}
```

`CancellationException` is not a `ClientRequestException`, so it propagates untouched.

Alternative with one client: inside `refreshTokens { }` call
`client.post("auth/refresh") { markAsRefreshTokenRequest(); setBody(...) }`. The marker excludes that
request from the auth retry mechanism. Before Ktor 3.6.0 the bearer provider also **removed an
`Authorization` header you set yourself** on a marked request (for example the Basic client
credentials an OAuth token endpoint expects) — see section 6.

## 4. Rules that prevent the classic bugs

- **Sign out only on a definitive rejection.** A timeout or offline error during refresh must not
  clear the session.
- **Token cache and logout.** With the default `cacheTokens = true` the provider keeps the loaded
  tokens in memory. On logout, after clearing the store, call
  `authenticatedClient.authProvider<BearerAuthProvider>()?.clearToken()` (recent Ktor 3 releases
  also offer `client.clearAuthTokens()`), or the old token keeps being sent. `cacheTokens = false`
  reads the store on every request instead — simpler, but a secure-store read per request.
- **Single-flight refresh.** Within one client Ktor serialises refreshes. The stale-token check
  above also covers several authenticated clients sharing one store; with more than one client,
  also guard `TokenRefresher.refresh` with a `Mutex` so a rotating refresh token is never spent
  twice. Never copy a 401-retry loop into individual repository methods.
- **Backends that signal expiry with another status** (for example 403): recent Ktor 3 releases
  offer `reAuthorizeOnResponse { response -> ... }` inside `install(Auth) { }`. Check that your
  Ktor version has it before relying on it.
- **Refresh failures are typed.** A transport failure during refresh reaches the repository as an
  `IOException` (mapped to `NoConnection`); a rejected refresh lets the original 401 through
  (mapped to `Unauthorized`), and `onSessionExpired` routes the app to sign-in once.

## 5. Two clients in DI

```kotlin
// commonMain — core/network/NetworkModule.kt (Koin)
val networkModule = module {
    single(named("plain")) {
        createHttpClient(engine = platformHttpEngine(), config = get(), httpLogger = get())
    }
    single<TokenRefresher> { KtorTokenRefresher(plainClient = get(named("plain"))) }
    single(named("authenticated")) {
        val config: NetworkConfig = get()
        val tokenStore: SessionTokenStore = get()
        val tokenRefresher: TokenRefresher = get()
        val sessionEvents: SessionEvents = get()       // resolve now, not inside a later callback
        createHttpClient(engine = platformHttpEngine(), config = config, httpLogger = get()) {
            installBearerAuth(
                apiHost = Url(config.baseUrl).host,
                tokenStore = tokenStore,
                tokenRefresher = tokenRefresher,
                onSessionExpired = sessionEvents::onSessionExpired,
            )
        }
    }
}
```

`NetworkConfig`, `HttpLogger` and `SessionEvents` (whatever the app uses to route to sign-in) are
provided by the app module. Feature code asks for `get(named("authenticated"))`.

## 6. Ktor version notes

From the [Ktor changelog](https://github.com/ktorio/ktor/blob/main/CHANGELOG.md). Read the
project's `ktor` version in `gradle/libs.versions.toml` first.

| Issue | Fixed in | Effect on older Ktor | If you cannot upgrade |
|---|---|---|---|
| [KTOR-9827](https://youtrack.jetbrains.com/issue/KTOR-9827) | 3.6.0 | An `Authorization` header you set on a request marked with `markAsRefreshTokenRequest()` is removed by the bearer provider | Send the refresh through the plain client (section 3), or make `sendWithoutRequest` return `false` for the refresh path |
| KTOR-9905 | 3.6.2 | The client can carry `Cookie` and other sensitive headers to a different host when it follows a redirect | Upgrade; if the API never redirects across hosts, set `followRedirects = false` on the authenticated client |
