# Fix patterns — Android (`androidMain` and the Android host app)

Android halves of the fixes the lens asks for. Adapt names to the project. Package root
`com.example.app`. Behaviour notes cite the Android 16 and 17 behaviour-change pages; check the
project's `targetSdk` before applying a target-gated rule.

## Contents

1. [Token storage](#1-token-storage)
2. [Network security config: cleartext, user CAs, pinning, CT and ECH](#2-network-security-config-cleartext-user-cas-pinning-ct-and-ech)
3. [Backups](#3-backups)
4. [Screenshots, Recents and content capture](#4-screenshots-recents-and-content-capture)
5. [Clipboard](#5-clipboard)
6. [Intents: redirection, PendingIntent, URI grants, background launches](#6-intents-redirection-pendingintent-uri-grants-background-launches)
7. [Native libraries and SMS one-time codes](#7-native-libraries-and-sms-one-time-codes)
8. [Debug tooling that cannot ship](#8-debug-tooling-that-cannot-ship)

## 1. Token storage

Implement the shared `SecureStore` with an AES-256-GCM key generated inside the Android Keystore and
ciphertext in a dedicated, backup-excluded DataStore file — the `kmp-secure-storage` skill has the
full implementation. A fix must have these properties:

- One app-wide Keystore key (or a small fixed set), **never a key per record or per user item**.
  Android 17 caps Keystore keys per app (50,000 when targeting API 37); key creation past the cap
  fails with `KeyStoreException`.
- Encryption failure throws; it never falls back to plaintext. Decryption failure deletes the value
  and reads as signed out.
- No new code on `EncryptedSharedPreferences` / `MasterKey` (deprecated).

## 2. Network security config: cleartext, user CAs, pinning, CT and ECH

`res/xml/network_security_config.xml`, referenced by `android:networkSecurityConfig` on
`<application>`. It applies to the platform TLS stack, which includes OkHttp and Ktor's OkHttp and
Android engines.

```xml
<network-security-config>
    <base-config cleartextTrafficPermitted="false" />

    <!-- Optional pinning: a backup pin and an expiration, so a rotation cannot lock users out. -->
    <domain-config>
        <domain includeSubdomains="true">api.example.com</domain>
        <pin-set expiration="2027-06-30">
            <pin digest="SHA-256">primarySpkiHashBase64=</pin>
            <pin digest="SHA-256">backupSpkiHashBase64=</pin>
        </pin-set>
    </domain-config>

    <!-- Lets a proxy's user-installed CA work in debug builds only. -->
    <debug-overrides>
        <trust-anchors>
            <certificates src="user" />
        </trust-anchors>
    </debug-overrides>
</network-security-config>
```

- **Cleartext.** Android 17 announces that `android:usesCleartextTraffic` will be deprecated. With
  `minSdk` 24 or higher, remove the attribute and allow cleartext only per domain in this file; below
  24, keep both.
- **Certificate transparency** is on by default for apps targeting Android 17 (opt-in on 16). A
  `<certificateTransparency enabled="false"/>` on a production domain is a finding.
- **ECH** (Encrypted Client Hello) is used for apps targeting Android 17 when the networking library
  and server support it; `<domainEncryption mode="…"/>` in `base-config` or `domain-config` selects
  the mode. `mode="disabled"` on a production domain needs a stated reason.

## 3. Backups

Android 12+ (`android:dataExtractionRules`) and Android 11 and lower (`android:fullBackupContent`)
read different files; ship both while `minSdk` is below 31.

```xml
<!-- res/xml/data_extraction_rules.xml -->
<data-extraction-rules>
    <cloud-backup>
        <exclude domain="file" path="datastore/secure_store.preferences_pb" />
        <exclude domain="database" path="app.db" />
    </cloud-backup>
    <device-transfer>
        <exclude domain="file" path="datastore/secure_store.preferences_pb" />
        <exclude domain="database" path="app.db" />
    </device-transfer>
</data-extraction-rules>
```

`res/xml/backup_rules.xml` takes the same `<exclude>` lines inside `<full-backup-content>`.
Keystore keys are never backed up, so restored ciphertext cannot be decrypted — exclude it, and
handle the decrypt failure anyway.

## 4. Screenshots, Recents and content capture

`FLAG_SECURE` is per window. In a single-activity Compose app, set it while the sensitive screen is
shown and clear it after. Dialogs and popups are separate windows.

```kotlin
// androidMain
@Composable
fun SecureWindowEffect() {
    val window = LocalContext.current.findActivity()?.window ?: return
    DisposableEffect(window) {
        window.addFlags(WindowManager.LayoutParams.FLAG_SECURE)
        onDispose { window.clearFlags(WindowManager.LayoutParams.FLAG_SECURE) }
    }
}

private tailrec fun Context.findActivity(): Activity? = when (this) {
    is Activity -> this
    is ContextWrapper -> baseContext.findActivity()
    else -> null
}

// A dialog on that screen needs its own policy:
Dialog(onDismissRequest = onDismiss, properties = DialogProperties(securePolicy = SecureFlagPolicy.SecureOn)) { /* … */ }
```

- If two secure screens can be on screen at once, count them before clearing the flag.
  `Activity.setRecentsScreenshotEnabled(false)` (API 33+) hides only the Recents thumbnail.
- For apps targeting Android 17, `ContentCaptureManager.setContentCaptureEnabled(false)` no longer
  disables content capture (on-device AI reading the screen). `FLAG_SECURE` is the replacement.

## 5. Clipboard

```kotlin
// Hides the preview in keyboards and the clipboard UI (constant needs compileSdk 33+;
// below that use the string "android.content.extra.IS_SENSITIVE").
val clip = ClipData.newPlainText("one-time code", code).apply {
    description.extras = PersistableBundle().apply {
        putBoolean(ClipDescription.EXTRA_IS_SENSITIVE, true)
    }
}
clipboardManager.setPrimaryClip(clip)
```

## 6. Intents: redirection, PendingIntent, URI grants, background launches

**Forwarding an intent from extras.** Prefer not to. When unavoidable, sanitize it with
`IntentSanitizer` (`androidx.core`) so only the expected component, extras and no URI-grant flags
survive:

```kotlin
val nested = IntentCompat.getParcelableExtra(intent, "next", Intent::class.java) ?: return
val safe = IntentSanitizer.Builder()
    .allowComponent(ComponentName(this, NoteDetailActivity::class.java))
    .allowExtra("note_id", String::class.java)
    .build()
    .sanitizeByFiltering(nested)          // drops anything not allowed, including grant flags
startActivity(safe)
```

Android 16 hardens nested-intent launches by default. `Intent.removeLaunchSecurityProtection()` opts
a nested intent out; treat every call as a finding that needs a written reason.

**PendingIntent.** Wrap an explicit intent and make it immutable; use `FLAG_MUTABLE` only when the
receiver must fill in fields (inline reply), and then still with an explicit intent.

```kotlin
val intent = Intent(context, ReminderReceiver::class.java).putExtra("note_id", noteId)
val pending = PendingIntent.getBroadcast(
    context, noteId.hashCode(), intent,
    PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT,
)
```

**Internal communication** uses explicit intents (`setClass` / `setPackage`); never send tokens or
user data in an implicit intent or an unrestricted broadcast.

**Shared content URIs.** Android 18 stops granting URI permissions implicitly for `ACTION_SEND`,
`ACTION_SEND_MULTIPLE` and `ACTION_IMAGE_CAPTURE`. Grant them explicitly now, and find the old
pattern with `StrictMode.VmPolicy.Builder().detectImplicitUriPermissionGrant()`:

```kotlin
val share = Intent(Intent.ACTION_SEND).apply {
    type = "image/png"
    putExtra(Intent.EXTRA_STREAM, fileProviderUri)
    addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)   // plus FLAG_GRANT_WRITE_URI_PERMISSION for ACTION_IMAGE_CAPTURE
}
```

**Background activity launches.** Android 17 extends background-activity-launch restrictions to
`IntentSender`. Replace `MODE_BACKGROUND_ACTIVITY_START_ALLOWED` with
`ActivityOptions.MODE_BACKGROUND_ACTIVITY_START_ALLOW_IF_VISIBLE` in
`setPendingIntentBackgroundActivityStartMode(...)` / `setPendingIntentCreatorBackgroundActivityStartMode(...)`.

## 7. Native libraries and SMS one-time codes

- **`System.load()`**: apps targeting Android 17 must load native files that are read-only, or get
  `UnsatisfiedLinkError`. Better: do not download native code at all; ship it in the APK and use
  `System.loadLibrary()`.
- **SMS codes**: Android 17 withholds OTP SMS for three hours from apps that are not the intended
  recipient (WebOTP format for all apps; standard SMS too when targeting 17). Replace
  `READ_SMS` / `SMS_RECEIVED` parsing with the SMS Retriever or SMS User Consent API, and drop the
  SMS permissions.

## 8. Debug tooling that cannot ship

```toml
# gradle/libs.versions.toml — chucker = "..." under [versions], pinned to the current release
chucker = { module = "com.github.chuckerteam.chucker:library", version.ref = "chucker" }
chucker-noop = { module = "com.github.chuckerteam.chucker:library-no-op", version.ref = "chucker" }
```

```kotlin
// composeApp/build.gradle.kts
dependencies {
    debugImplementation(libs.chucker)
    releaseImplementation(libs.chucker.noop)   // same API, does nothing — release cannot inspect traffic
}
```

Developer screens (environment picker, feature unlocks, fake data) live in `src/debug/`, so the
release APK does not contain them at all.
