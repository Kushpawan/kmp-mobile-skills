# C9. Toolchain readiness: commands and criteria

Checked 2026-12-03 against the [AGP roadmap](https://developer.android.com/build/releases/gradle-plugin-roadmap),
[What's new in Kotlin 2.5.0](https://kotlinlang.org/docs/whatsnew25.html) and the Compose
November 2026 release notes. On 2026-12-27 the roadmap gave AGP 10 no date
("to be determined because AGP 10.0 depends on Gradle 10"); phrase findings as "when AGP 10 ships".

Set `M` to the module directory, as for the other checks. The skill's `scripts/module_scan.py`
covers every signal below in one read-only pass and prints JSON (`findings[]` with `category`,
`signal`, `severity_hint`, `file`, `line`). Without Python, the equivalent greps:

```bash
grep -nE '^\s*android\.(newDsl|newDsl\.optOut|builtInKotlin)\s*=' gradle.properties
grep -rnE 'applicationVariants|libraryVariants|testVariants|unitTestVariants|variantFilter|com\.android\.build\.api\.transform' \
  --include='*.gradle.kts' --include='*.kt' . | grep -v /build/
grep -rlE 'androidTarget *[({]' --include='build.gradle.kts' . | grep -v /build/ \
  | xargs grep -lE 'com\.android\.(library|application)|plugins\.android\.?(library|application)'
grep -rnE '(macosX64|tvosX64|watchosX64|watchosArm32|iosX64) *\(' --include='*.gradle.kts' . | grep -v /build/
grep -rnE 'KOTLIN_2_[01]\b|StrongSkipping|IntrinsicRemember|swiftExport *\{' --include='*.gradle.kts' . | grep -v /build/
grep -rnE 'native\.cocoapods|cocoapods *\{' --include='*.gradle.kts' --include='*.toml' . | grep -v /build/
grep -rnE 'compose\.material([^3A-Za-z0-9_]|$)|compose\.material:material"' --include='*.gradle.kts' --include='*.toml' . | grep -v /build/
grep -rnE '^import androidx\.compose\.material\.' "$M/src" | grep -v 'material\.icons\.'
```

Then confirm AGP 10 behaviour with the build (read-only: properties on the command line):

```bash
./gradlew :<module>:compileAndroidMain -Pandroid.newDsl=true -Pandroid.builtInKotlin=true --warning-mode all
```

| Finding | Severity |
|---|---|
| Build fails, or warns about the DSL or built-in Kotlin, with the AGP 10 flags on | High |
| `android.newDsl=false`, `android.newDsl.optOut=...` or `android.builtInKotlin=false` in `gradle.properties` (AGP 10 removes these opt-outs) | High |
| Legacy variant API (`applicationVariants`, `libraryVariants`, `testVariants`, `unitTestVariants`, `variantFilter`) or the Transform API in build scripts or convention plugins | High |
| A third-party Gradle plugin that fails with `ClassCastException: ... cannot be cast to class BaseExtension` under the new DSL | High; list the plugin and whether it has an AGP 10-ready release |
| `androidTarget` with `com.android.library` or `com.android.application` in one KMP module — Kotlin 2.5.0 deprecates this for every AGP version | High (library modules move to `com.android.kotlin.multiplatform.library` and `android {}`) |
| `macosX64`, `tvosX64`, `watchosX64` or `watchosArm32` declared | Critical on Kotlin 2.5.0 (compiler error); High before it (blocks the bump) |
| Language or API version 2.0 or 2.1 | Critical on Kotlin 2.5.0 (unsupported); High before it |
| `StrongSkipping` or `IntrinsicRemember` Compose compiler feature flags | Critical on Kotlin 2.4.0+ (error since 2.4.0, removed in 2.5.0); High before it |
| `iosX64` declared | Medium; not a Kotlin 2.5.0 error, but Compose Multiplatform 1.11+ and Room 3 publish no x86_64 Apple artifacts. Ask before recommending removal |
| Old `swiftExport { }` block | Medium; replaced by `export { swift { } }` in Kotlin 2.5.0 |
| CocoaPods Gradle plugin (`kotlin("native.cocoapods")`) | Medium; legacy now that SwiftPM import is Beta, and Swift export does not support it |
| Compose Material 2 (`compose.material`, `androidx.compose.material:material`, non-icon `androidx.compose.material.*` imports) | Medium; Google deprecated the library in the November 2026 Compose release |

Fix order and the remaining AGP 10 greps (SDK path accessors, third-party plugins) belong to the
`kmp-toolchain-upgrade` skill; reference it in the finding's Fix column.
