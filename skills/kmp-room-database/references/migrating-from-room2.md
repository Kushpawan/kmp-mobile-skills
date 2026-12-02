# Migrating a KMP project from Room 2.8 to Room 3

Room 3.0.0 (1 Jul 2026) moved Room to a new package, `androidx.room3`, so it can sit beside Room 2.x
on the classpath — for example when a library such as WorkManager still depends on `androidx.room`.
Your own database code moves in one change; transitive Room 2 dependencies can stay.

## Contents

1. [What Google says about effort](#1-what-google-says-about-effort)
2. [What changes](#2-what-changes)
3. [Blockers to clear first](#3-blockers-to-clear-first)
4. [Order of work](#4-order-of-work)
5. [Staying on Room 2.8](#5-staying-on-room-28)

## 1. What Google says about effort

The Room 3.0.0 release notes say that if Room was already used in a KMP project, migrating "is
simpler as it mostly involves updating import references"; otherwise the Android-only-to-KMP
migration (SupportSQLite to SQLite driver, blocking DAOs to `suspend`, LiveData and RxJava to
`Flow`) applies first. That guide is the second half of
<https://developer.android.com/kotlin/multiplatform/room>.

So the effort depends on where the project starts:

| Starting point | Work |
|---|---|
| Room 2.7/2.8 KMP, `setDriver(...)` already set, DAOs `suspend`/`Flow` | Mostly imports, coordinates, plugin and the renames in section 2 |
| Room 2.x on Android with `SupportSQLiteDatabase`, blocking DAOs, LiveData or RxJava | The Room KMP migration first, then this one |

## 2. What changes

| Area | Room 2.8 (`androidx.room`) | Room 3 (`androidx.room3`) |
|---|---|---|
| Package | `androidx.room.*`, `androidx.room.migration.*` | `androidx.room3.*`, `androidx.room3.migration.*` |
| Artifacts | `androidx.room:room-runtime`, `room-compiler`, `room-testing`, `room-paging`, `room-sqlite-wrapper` | `androidx.room3:room3-runtime`, `room3-compiler`, `room3-testing`, `room3-paging`, `room3-sqlite-wrapper` |
| Gradle plugin | `androidx.room`, `room { schemaDirectory(...) }` | `androidx.room3`, `room3 { schemaDirectory(...) }` (required) |
| Processor | KSP, KAPT or Java AP; Java or Kotlin codegen | KSP only; Kotlin codegen only (KSP still reads Java sources) |
| SQLite access | `SupportSQLite*` or a `SQLiteDriver` | `SQLiteDriver` mandatory. On Android, `room3-sqlite-wrapper`'s `RoomDatabase.getSupportWrapper()` bridges remaining `SupportSQLiteDatabase` code |
| Threading | `setQueryExecutor` (Android) or `setQueryCoroutineContext` | `setQueryCoroutineContext` only; no `Executor` |
| DAO functions | Blocking allowed in `androidMain` | `suspend`, `Flow`, or a registered DAO return type |
| Column converters | `@TypeConverter`, `@TypeConverters`, `@ProvidedTypeConverter`, `addTypeConverter` | `@ColumnTypeConverter`, `@ColumnTypeConverters`, `@ProvidedColumnTypeConverter`, `addColumnTypeConverter` |
| Paging, LiveData, RxJava, Guava | Built in per artifact | Register a DAO return type converter: `PagingSourceDaoReturnTypeConverter` (`room3-paging`), `LiveDataDaoReturnTypeConverter` (`room3-livedata`), `RxDaoReturnTypeConverters` (`room3-rxjava3`), `GuavaDaoReturnTypeConverter` (`room3-guava`) via `@DaoReturnTypeConverters(...)` on the `@Dao` or `@Database` |
| Migrations and callbacks | `Migration.migrate(connection)`, `onPostMigrate`, `Callback.onCreate/onOpen` non-suspend in common code | All `suspend`, taking `SQLiteConnection` |
| Invalidation | `InvalidationTracker.Observer`, `addObserver`, `removeObserver` | `invalidationTracker.createFlow(vararg tables, emitInitialState = true)` |
| Transactions | `runInTransaction`, `withTransaction` (Android), `useWriterConnection { it.immediateTransaction { } }` | `withWriteTransaction { }`, `withReadTransaction { }`, `useWriterConnection` / `useReaderConnection` |
| Raw cursor queries | `query(...)` returning a `Cursor` | `useReaderConnection { it.usePrepared(sql) { stmt -> ... } }` |
| `clearAllTables()` | Blocking, Android | `suspend`, common |
| Builders | `Context` required on Android | `Room.databaseBuilder` / `inMemoryDatabaseBuilder` overloads without `Context` |
| R8 / ProGuard | `-keep class * extends androidx.room.RoomDatabase { <init>(); }` | `-keep class * extends androidx.room3.RoomDatabase { <init>(); }` |
| Targets | 2.8.5 publishes `iosX64`, `macosX64`, `tvosX64`, `watchosX64` | No `X64` Apple targets; `watchosArm32` removed in 3.1.0-alpha04; adds `js` and `wasmJs` |

New in Room 3 and optional: `@Fts5`, `@Entity(withoutRowId = true)`, composite keys in
`@Relation`, default parameter values in query result classes, and custom DAO return types.

## 3. Blockers to clear first

- **`iosX64()` (or any other `X64` Apple target) declared.** Google Maven has no `iosx64` variant of
  `room3-runtime`, and `androidx.sqlite:sqlite-bundled` stops publishing `iosx64` after 2.6.2.
  Remove the target (Intel simulators) before the upgrade.
- **KAPT or `annotationProcessor` for Room.** Switch the module to KSP first, with one `ksp<Target>`
  line per target.
- **No driver.** Add `setDriver(BundledSQLiteDriver())` while still on Room 2.8 and ship that alone
  if you want to separate the risks — the driver change and the package change are independent.
- **Kotlin version.** Room 3.1.0-alpha03 and later "require kotlinc 2.2"; the 3.0.x notes state no
  minimum. Check the release notes for the version you pick.
- **Blocking DAO functions, LiveData, RxJava in `androidMain`.** Convert them (or register the
  matching return type converter) first.

## 4. Order of work

Keep the database file and the schema version unchanged; this is a library migration, not a schema
change.

1. **Baseline.** Note the current `@Database(version = ...)`, confirm every version's JSON is
   committed under `schemas/`, and keep an installable build of the last Room 2 release.
2. **Catalog and plugin.** Add the `room3` version and `androidx-room3-*` libraries, replace the
   `androidx.room` plugin alias with `androidx.room3`, rename `room { }` to `room3 { }` (same
   `schemaDirectory`), and point every `ksp<Target>` line at `room3-compiler`. Remove the
   `androidx.room` entries the module no longer uses.
3. **Imports.** Replace the package in the module's sources and ProGuard files:

   ```bash
   grep -rlE "androidx\.room\." --include=*.kt --include=*.kts --include=*.pro . \
     | xargs perl -pi -e 's/\bandroidx\.room\./androidx.room3./g'
   ```

   `androidx.sqlite.*` imports stay as they are.
4. **Renames.** `@TypeConverter` to `@ColumnTypeConverter`, `@TypeConverters` to
   `@ColumnTypeConverters`, `@ProvidedTypeConverter` to `@ProvidedColumnTypeConverter`,
   `addTypeConverter` to `addColumnTypeConverter`.
5. **Suspend APIs.** Add `suspend` to `Migration.migrate`, `AutoMigrationSpec.onPostMigrate` and
   `RoomDatabase.Callback` overrides. Replace `runInTransaction` with `withWriteTransaction`,
   invalidation observers with `invalidationTracker.createFlow(...)`, and `clearAllTables()` calls
   from non-suspend code.
6. **Return types.** Register `@DaoReturnTypeConverters(...)` wherever a DAO returns `PagingSource`,
   `LiveData`, RxJava or Guava types, and add the matching `room3-*` artifact.
7. **SupportSQLite leftovers (Android).** Move them to driver APIs, or bridge temporarily with
   `room3-sqlite-wrapper` and `getSupportWrapper()`.
8. **Build and test.** Compile every target, run DAO and migration tests, then run the upgrade check:
   install the last Room 2 build, create data, install the Room 3 build over it, and confirm the data
   is intact and no migration error is thrown. Google's notes do not discuss on-disk compatibility
   between Room 2 and Room 3 files, so this check is the evidence.
9. **Confirm nothing is left:** `grep -rn "androidx\.room\." --include=*.kt .` returns only lines you
   meant to keep (none in the database module).

## 5. Staying on Room 2.8

For a project that is not upgrading yet, keep its Room 2 setup and write new code in the same
idiom. The workflow in `SKILL.md` applies with these Room 2 names:

```toml
# gradle/libs.versions.toml — keep the versions the catalog already pins
[libraries]
androidx-room-runtime = { module = "androidx.room:room-runtime", version.ref = "room" }
androidx-room-compiler = { module = "androidx.room:room-compiler", version.ref = "room" }
androidx-sqlite-bundled = { module = "androidx.sqlite:sqlite-bundled", version.ref = "sqlite" }

[plugins]
androidx-room = { id = "androidx.room", version.ref = "room" }
```

```kotlin
// shared/build.gradle.kts
plugins {
    alias(libs.plugins.ksp)
    alias(libs.plugins.androidx.room)
}
room {
    schemaDirectory("$projectDir/schemas")
}
dependencies {
    add("kspAndroid", libs.androidx.room.compiler)
    add("kspIosArm64", libs.androidx.room.compiler)
    add("kspIosSimulatorArm64", libs.androidx.room.compiler)
}
```

- Imports come from `androidx.room.*`; converters use `@TypeConverter` / `@TypeConverters`.
- Without `setDriver(...)`, Room 2 on Android runs in SupportSQLite "compatibility mode" (Google's
  KMP page). Keep `setDriver(BundledSQLiteDriver())` in the common factory so every platform uses
  the same SQLite and the later move to Room 3 is smaller.
- In common code `Migration.migrate(connection: SQLiteConnection)` and
  `AutoMigrationSpec.onPostMigrate(connection)` are **not** `suspend`; use `androidx.sqlite.execSQL`.
- Cross-DAO writes: `database.useWriterConnection { it.immediateTransaction { ... } }`.
  `withTransaction { }` from `room-ktx` is Android-only and does not compile in `commonMain`.
- DAO functions compiled for non-Android targets must be `suspend` or return `Flow`.
- Room 2.8 raised the Android `minSdk` to 23. The latest 2.x release on Google Maven is 2.8.5.
