#!/usr/bin/env bash
# Broken starting point: the key is only an INFOPLIST_KEY_ build setting, which Xcode ignores.
set -euo pipefail
mkdir -p iosApp/iosApp iosApp/iosApp.xcodeproj
cat > crash.txt <<'TXT'
Exception Type:  EXC_CRASH (SIGABRT)
Exception Codes: 0x0000000000000000, 0x0000000000000000
Termination Reason: SIGNAL 6 Abort trap: 6

Thread 7 Crashed:: Dispatch queue: com.apple.root.default-qos
0   libsystem_kernel.dylib        __pthread_kill + 8
1   libsystem_pthread.dylib       pthread_kill + 268
2   libsystem_c.dylib             abort + 128
3   Shared                        konan::abort() + 12
4   Shared                        kfun:kotlin.native.internal#terminateWithUnhandledException(kotlin.Throwable){} + 112
5   Shared                        kfun:kotlin.native.internal#processUnhandledException(kotlin.Throwable){} + 220
6   Shared                        kfun:androidx.compose.ui.uikit.PlistSanityCheck#performIfNeeded(){} + 640
7   Shared                        kfun:androidx.compose.ui.window.ComposeContainer.$viewDidAppear$lambda$0 + 92
8   libdispatch.dylib             _dispatch_call_block_and_release + 32
9   libdispatch.dylib             _dispatch_client_callout + 20
TXT
cat > iosApp/iosApp/Info.plist <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>UILaunchScreen</key>
	<dict/>
</dict>
</plist>
PLIST
cat > iosApp/iosApp.xcodeproj/project.pbxproj <<'PBX'
// Excerpt: the app target's Debug and Release build settings.
		7A1F00012C0000000000D001 /* Debug */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				GENERATE_INFOPLIST_FILE = YES;
				INFOPLIST_FILE = iosApp/Info.plist;
				INFOPLIST_KEY_CADisableMinimumFrameDurationOnPhone = YES;
				IPHONEOS_DEPLOYMENT_TARGET = 18.5;
				PRODUCT_BUNDLE_IDENTIFIER = com.example.app;
			};
			name = Debug;
		};
		7A1F00012C0000000000D002 /* Release */ = {
			isa = XCBuildConfiguration;
			buildSettings = {
				GENERATE_INFOPLIST_FILE = YES;
				INFOPLIST_FILE = iosApp/Info.plist;
				INFOPLIST_KEY_CADisableMinimumFrameDurationOnPhone = YES;
				IPHONEOS_DEPLOYMENT_TARGET = 18.5;
				PRODUCT_BUNDLE_IDENTIFIER = com.example.app;
			};
			name = Release;
		};
PBX
