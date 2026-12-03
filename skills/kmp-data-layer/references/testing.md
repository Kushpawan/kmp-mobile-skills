# Testing the data layer with MockEngine

Run the **real** client factory over a `MockEngine`, so each test covers content negotiation, the
base URL, `expectSuccess`, the shared `AppJson` and (where installed) auth exactly as production
configures them. Use hand-written fakes for repositories; MockK does not run on Kotlin/Native.

## Contents

1. [Shared fixtures](#1-shared-fixtures)
2. [API tests](#2-api-tests)
3. [Error-boundary tests](#3-error-boundary-tests)
4. [Bearer refresh tests](#4-bearer-refresh-tests)

## 1. Shared fixtures

```kotlin
// commonTest — core/network/TestClients.kt
internal val jsonHeaders = headersOf(HttpHeaders.ContentType, ContentType.Application.Json.toString())
internal val testConfig = NetworkConfig(baseUrl = "https://api.example.com/v1/", isDebug = false, userAgent = "test")

/** The production factory over a MockEngine: same Json, base URL, expectSuccess and plugins. */
internal fun testClient(handler: MockRequestHandler): HttpClient =
    createHttpClient(engine = MockEngine(handler), config = testConfig, httpLogger = {})
```

## 2. API tests

```kotlin
// commonTest — notes/data/remote/KtorNotesApiTest.kt
class KtorNotesApiTest {

    @Test
    fun should_sendCursorAndParsePage_when_cursorGiven() = runTest {
        var captured: HttpRequestData? = null
        val api = KtorNotesApi(testClient { request ->
            captured = request
            respond("""{"items":[{"id":"n1","title":"A","unknown":1}],"next_cursor":null}""", headers = jsonHeaders)
        })

        val page = api.getNotes(cursor = "c2")

        assertEquals("/v1/notes", captured?.url?.encodedPath)
        assertEquals("c2", captured?.url?.parameters?.get("cursor"))
        assertEquals("n1", page.items?.single()?.id)
    }

    @Test
    fun should_throwClientRequestException_when_serverReturns404() = runTest {
        val api = KtorNotesApi(testClient { respondError(HttpStatusCode.NotFound) })

        assertFailsWith<ClientRequestException> { api.getNotes(cursor = null) }
    }
}
```

The `"unknown":1` field proves `ignoreUnknownKeys` is on in the production `Json`.

## 3. Error-boundary tests

```kotlin
// commonTest — core/network/SafeApiCallTest.kt
@OptIn(ExperimentalCoroutinesApi::class)   // runCurrent / advanceUntilIdle
class SafeApiCallTest {

    @Test
    fun should_returnNotFound_when_serverReturns404() = runTest {
        val client = testClient { respondError(HttpStatusCode.NotFound) }

        val result = safeApiCall(StandardTestDispatcher(testScheduler)) { client.get("notes/n1").body<NoteDto>() }

        assertEquals(ApiResult.Failure(DataError.NotFound), result)
    }

    @Test
    fun should_returnNoConnection_when_engineThrowsIOException() = runTest {
        val client = testClient { throw IOException("offline") }

        val result = safeApiCall(StandardTestDispatcher(testScheduler)) { client.get("notes").body<NotesPageDto>() }

        assertEquals(ApiResult.Failure(DataError.NoConnection), result)
    }

    @Test
    fun should_returnSerialization_when_bodyIsNotJson() = runTest {
        val client = testClient { respond("<html>", headers = jsonHeaders) }

        val result = safeApiCall(StandardTestDispatcher(testScheduler)) { client.get("notes").body<NotesPageDto>() }

        assertEquals(ApiResult.Failure(DataError.Serialization), result)
    }

    @Test
    fun should_propagateCancellation_when_callerIsCancelled() = runTest {
        var result: ApiResult<Unit>? = null
        val job = launch { result = safeApiCall<Unit>(StandardTestDispatcher(testScheduler)) { awaitCancellation() } }
        runCurrent()

        job.cancel()
        advanceUntilIdle()

        assertTrue(job.isCancelled)
        assertNull(result)
    }
}
```

Keep the serialization test asserting the `DataError`, not an exception class: which class
surfaces differs between kotlinx.serialization 1.12.x (wraps decoding failures in
`JsonDecodingException`) and 1.13.0 (reverted). Add one mapper test per
drop rule and per fallback, in plain `commonTest` with no client at all.

## 4. Bearer refresh tests


Refresh-and-retry through the real factory and `installBearerAuth`, with hand-written fakes:

```kotlin
// commonTest — core/network/BearerAuthTest.kt
class InMemorySessionTokenStore(private var tokens: SessionTokens?) : SessionTokenStore {
    override suspend fun read() = tokens
    override suspend fun write(tokens: SessionTokens) { this.tokens = tokens }
    override suspend fun clear() { tokens = null }
}

class BearerAuthTest {

    @Test
    fun should_refreshOnceAndRetry_when_accessTokenExpired() = runTest {
        val store = InMemorySessionTokenStore(SessionTokens("old", "r1"))
        var refreshCalls = 0
        val refresher = TokenRefresher { refreshCalls++; SessionTokens("new", "r2") }
        val client = createHttpClient(
            engine = MockEngine { request ->
                if (request.headers[HttpHeaders.Authorization] == "Bearer new") {
                    respond("""{"items":[]}""", headers = jsonHeaders)
                } else {
                    respondError(HttpStatusCode.Unauthorized)
                }
            },
            config = testConfig,
            httpLogger = {},
        ) {
            installBearerAuth("api.example.com", store, refresher, onSessionExpired = {})
        }

        KtorNotesApi(client).getNotes(cursor = null)

        assertEquals(1, refreshCalls)
        assertEquals("new", store.read()?.accessToken)
    }

    @Test
    fun should_clearSessionAndNotify_when_refreshRejected() = runTest {
        val store = InMemorySessionTokenStore(SessionTokens("old", "r1"))
        var expired = false
        val client = createHttpClient(
            engine = MockEngine { respondError(HttpStatusCode.Unauthorized) },
            config = testConfig,
            httpLogger = {},
        ) {
            installBearerAuth("api.example.com", store, { null }, onSessionExpired = { expired = true })
        }

        assertFailsWith<ClientRequestException> { KtorNotesApi(client).getNotes(cursor = null) }
        assertTrue(expired)
        assertNull(store.read())
    }
}
```

With a single auth provider, Ktor refreshes on a 401 even when the response has no
`WWW-Authenticate` header. With several providers it needs the header to choose one.
