#!/usr/bin/env bash
# Broken starting point: commonMain imports android.content.Context.
set -euo pipefail
P=shared/src/commonMain/kotlin/com/example/shared/cache
mkdir -p "$P" shared/src/androidMain/kotlin/com/example/shared shared/src/iosMain/kotlin/com/example/shared
cat > "$P/CacheDir.kt" <<'KT'
package com.example.shared.cache

import android.content.Context

class CacheDir(private val context: Context) {
    fun path(): String = context.cacheDir.absolutePath + "/images"
}
KT
cat > "$P/ImageCache.kt" <<'KT'
package com.example.shared.cache

class ImageCache(private val cacheDir: CacheDir) {
    fun fileFor(key: String): String = cacheDir.path() + "/" + key.hashCode().toString(16)
}
KT
cat > shared/src/androidMain/kotlin/com/example/shared/AndroidModule.kt <<'KT'
package com.example.shared

import android.content.Context
import com.example.shared.cache.CacheDir
import com.example.shared.cache.ImageCache

fun createImageCache(context: Context): ImageCache = ImageCache(CacheDir(context))
KT
cat > shared/src/iosMain/kotlin/com/example/shared/Platform.ios.kt <<'KT'
package com.example.shared

fun platformName(): String = "iOS"
KT
