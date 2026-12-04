#!/usr/bin/env bash
# Broken starting point: the iOS actual keeps tokens in NSUserDefaults.
set -euo pipefail
C=shared/src/commonMain/kotlin/com/example/app/auth
I=shared/src/iosMain/kotlin/com/example/app/auth
mkdir -p $C $I
cat > $C/TokenStore.kt <<'KT'
package com.example.app.auth

expect class TokenStore {
    fun saveRefreshToken(token: String)
    fun refreshToken(): String?
    fun clear()
}
KT
cat > $I/TokenStore.ios.kt <<'KT'
package com.example.app.auth

import platform.Foundation.NSUserDefaults

actual class TokenStore {
    private val defaults = NSUserDefaults.standardUserDefaults

    actual fun saveRefreshToken(token: String) {
        defaults.setObject(token, forKey = KEY)
    }

    actual fun refreshToken(): String? = defaults.stringForKey(KEY)

    actual fun clear() {
        defaults.removeObjectForKey(KEY)
    }

    private companion object {
        const val KEY = "refresh_token"
    }
}
KT
