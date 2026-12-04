#!/usr/bin/env bash
# Reference fix: a generic-password Keychain item, AfterFirstUnlockThisDeviceOnly.
set -euo pipefail
cat > shared/src/iosMain/kotlin/com/example/app/auth/TokenStore.ios.kt <<'KT'
package com.example.app.auth

import kotlinx.cinterop.ExperimentalForeignApi
import kotlinx.cinterop.alloc
import kotlinx.cinterop.memScoped
import kotlinx.cinterop.ptr
import kotlinx.cinterop.value
import platform.CoreFoundation.CFDictionaryRef
import platform.CoreFoundation.CFTypeRefVar
import platform.Foundation.NSData
import platform.Foundation.NSString
import platform.Foundation.NSUTF8StringEncoding
import platform.Foundation.create
import platform.Foundation.dataUsingEncoding
import platform.Security.SecItemAdd
import platform.Security.SecItemCopyMatching
import platform.Security.SecItemDelete
import platform.Security.kSecAttrAccessible
import platform.Security.kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
import platform.Security.kSecAttrAccount
import platform.Security.kSecAttrService
import platform.Security.kSecClass
import platform.Security.kSecClassGenericPassword
import platform.Security.kSecMatchLimit
import platform.Security.kSecMatchLimitOne
import platform.Security.kSecReturnData
import platform.Security.kSecValueData

@OptIn(ExperimentalForeignApi::class)
actual class TokenStore {
    actual fun saveRefreshToken(token: String) {
        clear()
        val data = (token as NSString).dataUsingEncoding(NSUTF8StringEncoding) ?: return
        SecItemAdd(query(kSecValueData to data, kSecAttrAccessible to kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly), null)
    }

    actual fun refreshToken(): String? = memScoped {
        val result = alloc<CFTypeRefVar>()
        val status = SecItemCopyMatching(query(kSecReturnData to true, kSecMatchLimit to kSecMatchLimitOne), result.ptr)
        if (status != 0) return null
        val data = result.value as? NSData ?: return null
        NSString.create(data = data, encoding = NSUTF8StringEncoding) as String?
    }

    actual fun clear() {
        SecItemDelete(query())
    }

    // keychainQuery() (CFDictionary bridging) is omitted: this file is a grading reference, not compiled.
    private fun query(vararg extra: Pair<Any?, Any?>): CFDictionaryRef? =
        keychainQuery(kSecClass to kSecClassGenericPassword, kSecAttrService to SERVICE, kSecAttrAccount to ACCOUNT, *extra)

    private companion object {
        const val SERVICE = "com.example.app.auth"
        const val ACCOUNT = "refresh_token"
    }
}
KT
