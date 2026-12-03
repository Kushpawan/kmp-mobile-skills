# Fix patterns — shared Kotlin (`commonMain`)

Fixes that live in shared code and apply to both platforms. Adapt names, DI and logging to the
project — these show the shape, not a library to copy. Package root `com.example.app`. Platform
halves are in `fix-patterns-android.md` and `fix-patterns-ios.md` next to this file.

## Contents

1. [Token storage behind one interface](#1-token-storage-behind-one-interface)
2. [A debug flag both platforms set at build time](#2-a-debug-flag-both-platforms-set-at-build-time)
3. [HTTP logging and auth headers](#3-http-logging-and-auth-headers)
4. [Deep link and universal link validation](#4-deep-link-and-universal-link-validation)
5. [Logout wipe checklist](#5-logout-wipe-checklist)
6. [AI and LLM features](#6-ai-and-llm-features)

## 1. Token storage behind one interface

Common code depends on an interface; each platform implements it with its keystore (Android
Keystore, iOS Keychain). The `kmp-secure-storage` skill has the complete implementations, failure
handling and migration; use it when the fix is "move tokens out of plain storage".

```kotlin
// commonMain — com/example/app/session/SecureStore.kt
interface SecureStore {
    suspend fun read(key: String): String?          // null = absent; throws when temporarily unreadable
    suspend fun write(key: String, value: String)   // throws instead of storing plaintext
    suspend fun delete(key: String)
    suspend fun clear()
}
```

The fix is complete only when every token read and write goes through it, the old plain copy is
migrated and deleted, and logout calls `clear()` (section 5).

## 2. A debug flag both platforms set at build time

iOS has no `BuildConfig`. Let each host app tell shared code which build it is, at startup, from a
compile-time value. Never read "debug" from remote config or a stored setting.

```kotlin
// commonMain
data class AppBuildInfo(val isDebug: Boolean)

fun initKoin(buildInfo: AppBuildInfo, secureStore: SecureStore) {
    startKoin { modules(appModule(buildInfo, secureStore)) }
}
```

```kotlin
// Android host — Application.onCreate(); BuildConfig of the *app* module, not a library's
initKoin(AppBuildInfo(isDebug = BuildConfig.DEBUG), AndroidSecureStore(this))
```

```swift
// iOS host — App init. Objective-C reserves the `init` prefix, so `initKoin` is exported as `doInitKoin`.
#if DEBUG
let isDebug = true
#else
let isDebug = false
#endif
KoinKt.doInitKoin(buildInfo: AppBuildInfo(isDebug: isDebug), secureStore: KeychainSecureStore())
```

## 3. HTTP logging and auth headers

```kotlin
HttpClient(engine) {
    install(Logging) {
        logger = object : Logger {
            override fun log(message: String) = appLogger.d(message)   // the project's logger
        }
        level = if (buildInfo.isDebug) LogLevel.HEADERS else LogLevel.NONE
        sanitizeHeader { name -> name == HttpHeaders.Authorization || name == HttpHeaders.Cookie }
    }
    install(Auth) {
        bearer {
            loadTokens { tokenStore.read()?.let { BearerTokens(it.accessToken, it.refreshToken) } }
            refreshTokens { refreshSession(oldTokens) }                 // project-specific
            sendWithoutRequest { request -> request.url.host == API_HOST }
        }
    }
}
```

Use a separate client without the `Auth` plugin for presigned storage URLs, CDNs and other hosts, so
the access token can never be attached to them. With OkHttp, the equivalent is
`HttpLoggingInterceptor().apply { redactHeader("Authorization") }` and an interceptor that checks
`request.url.host` before adding the header.

## 4. Deep link and universal link validation

Android App Links and iOS universal links arrive as URLs on both platforms. Parse them once, in
shared code, into a closed set of routes; the platform handlers only pass the URL in. Anything that
does not parse is dropped, never "best-effort" navigated.

```kotlin
// commonMain — com/example/app/navigation/DeepLinkParser.kt
sealed interface DeepLinkRoute {
    data class Note(val id: String) : DeepLinkRoute
    data object NoteList : DeepLinkRoute
}

private val NOTE_ID = Regex("^[A-Za-z0-9_-]{1,64}$")

fun parseDeepLink(raw: String): DeepLinkRoute? {
    val url = runCatching { Url(raw) }.getOrNull() ?: return null         // io.ktor.http.Url
    if (url.protocol != URLProtocol.HTTPS || url.host != "app.example.com") return null
    val parts = url.encodedPath.trim('/').split('/')
    return when {
        parts == listOf("notes") -> DeepLinkRoute.NoteList
        parts.size == 2 && parts[0] == "notes" && NOTE_ID.matches(parts[1]) -> DeepLinkRoute.Note(parts[1])
        else -> null
    }
}
```

- A route never carries a URL to load, a file path or an action to run. State-changing actions
  (delete, pay, change email, log out) open a confirmation screen; they never execute from the link.
- The server still authorises every id a link carries; the parser only stops malformed input.
- Custom schemes (`example://`) can be claimed by any app. Use verified links (Android
  `autoVerify` + Digital Asset Links, iOS associated domains) for anything sensitive, and PKCE for
  OAuth redirects.

## 5. Logout wipe checklist

Logout is one function in shared code that every sign-out path calls (user action, refresh failure,
remote revocation, account deletion). It clears, in this order, and reports failures instead of
skipping them:

1. Cancel in-flight work that would write user data after the wipe (sync jobs, uploads).
2. Tokens and secrets — `SecureStore.clear()` on both platforms.
3. Databases — every table, or delete the file and recreate it.
4. Preferences and DataStore files that hold user data.
5. Files and caches — downloads, image caches, HTTP caches, exported documents, App Group containers.
6. WebView state — Android `CookieManager.getInstance().removeAllCookies(null)` and
   `WebStorage.getInstance().deleteAllData()`; iOS `WKWebsiteDataStore.default().removeData(...)`.
7. Scheduled work — WorkManager jobs, alarms, pending local notifications, background tasks.
8. In-memory state — singletons, caches, ViewModels scoped to the session, LLM conversation history.
9. Third-party identities — analytics and crash-reporter user id and properties reset.

Test it: sign in, use every feature that stores data, sign out, sign in as a different user, and
check nothing from the first user appears.

## 6. AI and LLM features

Treat the model as an untrusted component: its input can be attacker-written (a shared note, a web
page, an email it summarises) and its output is data, never instructions or code.

```kotlin
// commonMain — com/example/app/assistant/AssistantGuard.kt
class AssistantGuard(private val redactor: SensitiveDataRedactor) {

    /** User or third-party text goes inside a delimited block the system prompt says to treat as data. */
    fun wrapUntrusted(text: String): String =
        "<untrusted_content>\n" + text.replace("<", "&lt;") + "\n</untrusted_content>"

    /** Scan model output before display, storage or any tool call. */
    fun checkOutput(output: String): String = redactor.redact(output)   // tokens, keys, card numbers, emails
}

/** Tools the model may call: narrow, single-purpose, and confirmed by the user when they change state. */
sealed interface AssistantTool {
    data class FindNote(val title: String) : AssistantTool                   // read-only, one record
    data class DeleteNote(val id: String) : AssistantTool                    // needs confirmation
}
```

- **No secrets in prompts or the binary.** A cloud model's API key is a server secret: call the model
  through your backend (or a proxy that issues short-lived per-user tokens), never with a key shipped
  in the app.
- **Least data, least privilege.** Send the model only the fields the task needs; do not hand it the
  whole database, contact list or file system. Never request a platform permission only to feed an LLM.
- **Human in the loop.** Every state-changing tool call (delete, send, pay, change settings) goes
  through a confirmation dialog in the UI and is authorised again by the server.
- **Output handling.** Escape model output before rendering it in a WebView; never `eval`, load as a
  URL, or pass it to a shell, SQL or file path.
- **Conversation data is user data.** Store it like other sensitive data, keep it out of logs and crash
  reports, and wipe it on logout.
- **On-device models** are part of the supply chain: download them only over TLS from your own
  origin, verify a hash or signature before loading, and keep them in private storage.
