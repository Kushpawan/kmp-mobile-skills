# Room KMP migrations and tests

APIs shown are Room 3 (`androidx.room3`). Room 2.7/2.8 (`androidx.room`) differences are called out
where they matter.

## Contents

1. [Before the first release](#1-before-the-first-release)
2. [Auto-migrations](#2-auto-migrations)
3. [Manual migrations](#3-manual-migrations)
4. [Destructive fallback](#4-destructive-fallback)
5. [DAO tests](#5-dao-tests)
6. [Migration tests](#6-migration-tests)
7. [Faking the database in repository tests](#7-faking-the-database-in-repository-tests)

## 1. Before the first release

Until a build with the database reaches users, you may change the schema in place at `version = 1`
— nobody has an old file. From the first release on, every change bumps `version` and ships with a
migration. Decide which phase you are in from the release tags, not from memory; a single internal
beta that reached testers counts as a release.

Changing the schema without bumping the version fails at open with
`Room cannot verify the data integrity`.

## 2. Auto-migrations

Room generates the migration from the exported schemas of both versions. They must be in
`schemas/` (from `room3 { schemaDirectory(...) }`; Room 2: `room { }`) and committed.

```kotlin
@Database(
    entities = [NoteEntity::class, TagEntity::class],
    version = 3,
    autoMigrations = [
        AutoMigration(from = 1, to = 2),                                   // added a column with defaultValue
        AutoMigration(from = 2, to = 3, spec = AppMigrations.Spec2To3::class),
    ],
)
@ConstructedBy(AppDatabaseConstructor::class)
abstract class AppDatabase : RoomDatabase() { /* DAOs */ }
```

Renames and deletions are ambiguous, so Room needs a spec:

```kotlin
// commonMain — core/database/AppMigrations.kt
import androidx.room3.DeleteColumn
import androidx.room3.RenameColumn
import androidx.room3.migration.AutoMigrationSpec
import androidx.room3.migration.Migration
import androidx.sqlite.SQLiteConnection
import androidx.sqlite.execSQL

object AppMigrations {

    @RenameColumn(tableName = "notes", fromColumnName = "body", toColumnName = "content")
    @DeleteColumn(tableName = "notes", columnName = "legacy_flags")
    class Spec2To3 : AutoMigrationSpec {
        override suspend fun onPostMigrate(connection: SQLiteConnection) {
            // optional data fix-up after the generated SQL ran
        }
    }

    val MIGRATION_3_4 = object : Migration(3, 4) {
        override suspend fun migrate(connection: SQLiteConnection) {
            // Full literal SQL — never build it from constants that may change later.
            connection.execSQL("ALTER TABLE notes ADD COLUMN author TEXT")
            connection.execSQL("UPDATE notes SET author = 'unknown' WHERE author IS NULL")
        }
    }

    val ALL: Array<Migration> = arrayOf(MIGRATION_3_4)
}
```

`@RenameTable` and `@DeleteTable` work the same way. If a manual and an auto-migration cover the
same versions, Room uses the manual one. Room 3.1.0-alpha01 and later also accept a Kotlin
`object` as an `AutoMigrationSpec`.

## 3. Manual migrations

- Room 3: `migrate` and `onPostMigrate` are `suspend` and take a `SQLiteConnection`. For Android +
  iOS (+ JVM) code, `androidx.sqlite.execSQL` works inside them.
- A project that also targets **web** must use the suspend helpers from `androidx.sqlite:sqlite-async`
  (package `androidx.sqlite.async`, which includes `executeSQL`); check that artifact's API reference
  for the exact imports.
- Room 2.7/2.8 in common code: the same shape without `suspend`, imports from `androidx.room.*`. The
  `SupportSQLiteDatabase` overload is Android-only.
- Adding a `NOT NULL` column needs a `DEFAULT` in the SQL and the same `defaultValue` in
  `@ColumnInfo`, or Room's post-migration validation fails with `Migration didn't properly handle`.
- Copy-table migrations (create new, copy, drop old, rename) are needed for changes SQLite's
  `ALTER TABLE` cannot express. Recreate the table's indices afterwards.
- Register: `builder.addMigrations(*AppMigrations.ALL)`.

## 4. Destructive fallback

```kotlin
builder.fallbackToDestructiveMigration(dropAllTables = true)          // any missing path wipes data
builder.fallbackToDestructiveMigrationOnDowngrade(dropAllTables = true) // only on downgrade
builder.fallbackToDestructiveMigrationFrom(dropAllTables = true, 1, 2)  // only from listed versions
```

Allowed for a pure cache the app can refetch. Not allowed for tables holding pending offline writes
or anything the user created — the wipe is silent. In Room 3 `dropAllTables` defaults to `true`;
pass it anyway so the intent is visible.

## 5. DAO tests

Run DAO tests against a real in-memory database with the bundled driver, on the iOS simulator (and
on a `jvm()` target if the project has one). Room 3's `Room.inMemoryDatabaseBuilder<T>()` needs no
`Context`; Room 2 on Android needs one, so use an instrumented test there.

```kotlin
// iosTest — core/database/NoteDaoTest.kt
import androidx.room3.Room
import androidx.sqlite.driver.bundled.BundledSQLiteDriver

class NoteDaoTest {

    private lateinit var database: AppDatabase
    private lateinit var dao: NoteDao

    @BeforeTest
    fun setUp() {
        database = Room.inMemoryDatabaseBuilder<AppDatabase>()
            .setDriver(BundledSQLiteDriver())
            .build()
        dao = database.noteDao()
    }

    @AfterTest
    fun tearDown() {
        database.close()
    }

    @Test
    fun should_emitNewestFirst_when_notesUpserted() = runTest {
        dao.upsertAll(listOf(note(id = "a", updatedAt = 1), note(id = "b", updatedAt = 2)))

        assertEquals(listOf("b", "a"), dao.observeAll().first().map { it.id })
    }

    @Test
    fun should_replaceAllRows_when_replaceAllCalled() = runTest {
        dao.upsertAll(listOf(note(id = "old", updatedAt = 1)))

        dao.replaceAll(listOf(note(id = "new", updatedAt = 2)))

        assertEquals(listOf("new"), dao.observeAll().first().map { it.id })
    }

    private fun note(id: String, updatedAt: Long) =
        NoteEntity(id = id, title = "t", body = "b", updatedAtEpochMillis = updatedAt)
}
```

- DAO suspend functions run on Room's query context, not the test dispatcher. Await them directly;
  `advanceUntilIdle()` does not wait for Room.
- Room 3.0.2+ throws `IllegalStateException` for suspending queries after `close()` — close only in
  `@AfterTest`.
- To assert a sequence of `Flow` emissions use Turbine if the project has it; otherwise collect into
  a list in a `backgroundScope` job.

## 6. Migration tests

`MigrationTestHelper` from `androidx.room3:room3-testing` creates the database at an old version,
runs migrations, and validates the result against the exported JSON. In Room 3 `createDatabase`
and `runMigrationsAndValidate` are `suspend` and return a `SQLiteConnection`. The constructor
differs per platform:

| Platform | Constructor (first parameters) |
|---|---|
| Android instrumented | `MigrationTestHelper(instrumentation, file, driver, databaseClass)` — a JUnit rule |
| JVM | `MigrationTestHelper(schemaDirectoryPath: Path, databasePath: Path, driver, databaseClass)` |
| Native (iOS) | `MigrationTestHelper(schemaDirectoryPath: String, fileName: String, driver, databaseClass)` |

All three also take optional `databaseFactory` and `autoMigrationSpecs` (instances for
`@ProvidedAutoMigrationSpec` specs).

```kotlin
// androidInstrumentedTest — core/database/MigrationTest.kt
@RunWith(AndroidJUnit4::class)
class MigrationTest {
    private val instrumentation = InstrumentationRegistry.getInstrumentation()

    @get:Rule
    val helper = MigrationTestHelper(
        instrumentation = instrumentation,
        file = instrumentation.targetContext.getDatabasePath("migration-test.db"),
        driver = BundledSQLiteDriver(),
        databaseClass = AppDatabase::class,
    )

    @Test
    fun should_keepRows_when_migrating3To4() = runTest {
        val v3 = helper.createDatabase(3)
        v3.execSQL("INSERT INTO notes (id, title, content, updated_at, is_pinned) VALUES ('a', 't', 'c', 1, 0)")
        v3.close()

        val v4 = helper.runMigrationsAndValidate(4, listOf(AppMigrations.MIGRATION_3_4))
        val author = v4.prepare("SELECT author FROM notes WHERE id = 'a'").use { it.step(); it.getText(0) }

        assertEquals("unknown", author)
        v4.close()
    }
}
```

- The driver must open a **file** database; an in-memory driver makes the helper meaningless.
- On JVM and iOS, `schemaDirectoryPath` must point at the exported `schemas/` directory as the test
  process sees it. How to pass that path into a simulator test is project-specific; check the
  helper's KDoc before relying on it.
- Room 2.x uses `androidx.room:room-testing`, whose constructors and return types differ by version
  (older ones take `(instrumentation, databaseClass)` and return a `SupportSQLiteDatabase`). Match
  the API your version's reference shows.

Also keep one test that opens the **latest** database over a version-1 file with every migration
registered — it catches a gap in the chain.

## 7. Faking the database in repository tests

Repository tests should not need SQLite. Put a small interface between the repository and the DAO
when the repository logic is worth testing on its own:

```kotlin
// commonMain
interface NoteStore {
    fun observeAll(): Flow<List<NoteEntity>>
    suspend fun replaceAll(notes: List<NoteEntity>)
}

class RoomNoteStore(private val noteDao: NoteDao) : NoteStore {
    override fun observeAll() = noteDao.observeAll()
    override suspend fun replaceAll(notes: List<NoteEntity>) = noteDao.replaceAll(notes)
}

// commonTest
class InMemoryNoteStore : NoteStore {
    private val rows = MutableStateFlow<List<NoteEntity>>(emptyList())
    override fun observeAll(): Flow<List<NoteEntity>> = rows.map { list -> list.sortedByDescending { it.updatedAtEpochMillis } }
    override suspend fun replaceAll(notes: List<NoteEntity>) { rows.update { notes } }
}
```

Keep the fake's behaviour (ordering, replace semantics) identical to the DAO's — the DAO test in
section 5 is what proves the real one matches.
