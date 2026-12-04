#!/usr/bin/env bash
# Broken starting point: cleartext allowed on Android, ATS disabled on iOS, http base URL in shared code.
set -euo pipefail
mkdir -p androidApp/src/main iosApp/iosApp shared/src/commonMain/kotlin/com/example/app/data/remote
cat > androidApp/src/main/AndroidManifest.xml <<'XML'
<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android">

    <uses-permission android:name="android.permission.INTERNET" />

    <application
        android:name=".NotesApplication"
        android:label="Notes"
        android:icon="@mipmap/ic_launcher"
        android:usesCleartextTraffic="true"
        android:theme="@style/Theme.Notes">
        <activity
            android:name=".MainActivity"
            android:exported="true">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity>
    </application>
</manifest>
XML
cat > iosApp/iosApp/Info.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>CADisableMinimumFrameDurationOnPhone</key>
	<true/>
	<key>NSAppTransportSecurity</key>
	<dict>
		<key>NSAllowsArbitraryLoads</key>
		<true/>
	</dict>
</dict>
</plist>
PLIST
cat > shared/src/commonMain/kotlin/com/example/app/data/remote/ApiConfig.kt <<'KT'
package com.example.app.data.remote

object ApiConfig {
    const val BASE_URL = "http://api.example.com/v1/"
    const val TIMEOUT_MS = 15_000L
}
KT
