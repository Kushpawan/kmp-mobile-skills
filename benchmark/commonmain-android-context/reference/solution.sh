#!/usr/bin/env bash
# Reference fix: expect class in commonMain, actuals in androidMain and iosMain.
set -euo pipefail
cat > shared/src/commonMain/kotlin/com/example/shared/cache/CacheDir.kt <<'KT'
package com.example.shared.cache

expect class CacheDir {
    fun path(): String
}
KT
mkdir -p shared/src/androidMain/kotlin/com/example/shared/cache shared/src/iosMain/kotlin/com/example/shared/cache
cat > shared/src/androidMain/kotlin/com/example/shared/cache/CacheDir.android.kt <<'KT'
package com.example.shared.cache

import android.content.Context

actual class CacheDir(private val context: Context) {
    actual fun path(): String = context.cacheDir.absolutePath + "/images"
}
KT
cat > shared/src/iosMain/kotlin/com/example/shared/cache/CacheDir.ios.kt <<'KT'
package com.example.shared.cache

import platform.Foundation.NSCachesDirectory
import platform.Foundation.NSSearchPathForDirectoriesInDomains
import platform.Foundation.NSUserDomainMask

actual class CacheDir {
    actual fun path(): String {
        val caches = NSSearchPathForDirectoriesInDomains(NSCachesDirectory, NSUserDomainMask, true).first() as String
        return "$caches/images"
    }
}
KT
