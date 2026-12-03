# Navigation 3 in Compose Multiplatform

For a new navigation graph, or a project that already uses Navigation 3. Do not add it next to an
existing navigation-compose `NavHost`. API names below were checked against
`org.jetbrains.androidx.navigation3:navigation3-ui` 1.2.0 and androidx `navigation3-runtime` 1.2.0
(the versions in Compose Multiplatform 1.13); re-check them if the project uses another release.

Contents

1. [Dependencies](#1-dependencies)
2. [Keys and saved-state configuration](#2-keys-and-saved-state-configuration)
3. [Root display](#3-root-display)
4. [Feature entries](#4-feature-entries)
5. [Session gate](#5-session-gate)
6. [Tabs with one back stack each](#6-tabs-with-one-back-stack-each)
7. [Back handling and results](#7-back-handling-and-results)
8. [Checks](#8-checks)

## 1. Dependencies

Take each version from the "Libraries" table of the project's Compose Multiplatform CHANGELOG
(Compose Multiplatform 1.13: Navigation3 1.2.0, Lifecycle 2.11.0).

```toml
[versions]
jetbrains-navigation3 = "<version>"
jetbrains-lifecycle = "<version>"

[libraries]
jetbrains-navigation3-ui = { module = "org.jetbrains.androidx.navigation3:navigation3-ui", version.ref = "jetbrains-navigation3" }
jetbrains-lifecycle-viewmodel-navigation3 = { module = "org.jetbrains.androidx.lifecycle:lifecycle-viewmodel-navigation3", version.ref = "jetbrains-lifecycle" }
```

```kotlin
commonMain.dependencies {
    implementation(libs.jetbrains.navigation3.ui)                  // brings navigation3-runtime
    implementation(libs.jetbrains.lifecycle.viewmodel.navigation3) // per-entry ViewModel stores
}
```

The kotlinx.serialization Gradle plugin must be applied to every module that declares keys.

## 2. Keys and saved-state configuration

```kotlin
package com.example.app.notes.navigation

@Serializable sealed interface NotesKey : NavKey
@Serializable data object NotesListKey : NotesKey
@Serializable data class NoteDetailKey(val noteId: String) : NotesKey     // ids, never objects
@Serializable data class NoteEditorKey(val noteId: String? = null) : NotesKey
```

On Android, `rememberNavBackStack(NotesListKey)` can serialize keys by reflection; iOS cannot. Register
every key for polymorphic serialization once, in the app module, and always use the overload that
takes the configuration:

```kotlin
package com.example.app.navigation

val appNavConfig = SavedStateConfiguration {               // androidx.savedstate.serialization
    serializersModule = SerializersModule {
        polymorphic(NavKey::class) {
            subclassesOfSealed<NotesKey>()                 // one line per feature's sealed key type
            subclassesOfSealed<AuthKey>()
        }
    }
}
```

`rememberNavBackStack(configuration, …)` throws if the configuration has no `NavKey` polymorphic
module, so a missing setup fails on the first run on any platform instead of only on iOS.

## 3. Root display

```kotlin
@Composable
fun NotesNavRoot() {
    val backStack = rememberNavBackStack(appNavConfig, NotesListKey)
    NavDisplay(
        backStack = backStack,
        onBack = { backStack.removeLastOrNull() },
        entryDecorators = listOf(
            rememberSaveableStateHolderNavEntryDecorator(),   // rememberSaveable state per entry
            rememberViewModelStoreNavEntryDecorator(),        // koinViewModel() scoped to the entry
        ),
        entryProvider = entryProvider {
            notesEntries(backStack)
        },
    )
}
```

- `NavDisplay` turns Android back (including predictive back) and the iOS swipe into `onBack`.
- Passing `entryDecorators` replaces the default list, so keep the saveable-state decorator in it.
- Leave `transitionSpec` / `popTransitionSpec` at their defaults unless the design needs custom ones,
  then test the iOS swipe and Android predictive back by hand.

## 4. Feature entries

Each feature contributes entries through an extension on the entry-provider scope, the Navigation 3
equivalent of `fun NavGraphBuilder.notesGraph(...)`:

```kotlin
fun EntryProviderScope<NavKey>.notesEntries(backStack: MutableList<NavKey>) {
    entry<NotesListKey> {
        NotesListScreen(onOpenNote = { id -> backStack.add(NoteDetailKey(id)) })
    }
    entry<NoteDetailKey> { key ->
        NoteDetailScreen(
            viewModel = koinViewModel(parameters = { parametersOf(key.noteId) }),
            onBack = { backStack.removeLastOrNull() },
        )
    }
}
```

- Screens still receive lambdas; only the shell and these entry blocks touch `backStack`.
- An unknown key reaches `entryProvider`'s `fallback`, which throws by default. Unknown input
  (deep links) must be rejected before it becomes a key.
- With Koin, Google's `navigation-3` skill has a `modular-koin` recipe for registering entries per
  feature module; JetBrains' multiplatform port of the recipes is
  [terrakok/nav3-recipes](https://github.com/terrakok/nav3-recipes).

## 5. Session gate

The back stack is a plain list, so the gate is a branch on shell state, not a graph:

```kotlin
@Composable
fun AppRoot(shell: AppShellViewModel = koinViewModel()) {
    val session by shell.state.collectAsStateWithLifecycle()
    when (session.phase) {
        SessionPhase.Unknown -> Unit                    // keep the OS splash up meanwhile
        SessionPhase.SignedOut -> AuthNavRoot(onSignedIn = shell::onSignedIn)
        SessionPhase.SignedIn -> MainTabs()
    }
}
```

- Each branch owns its own `rememberNavBackStack(...)`. Leaving a branch drops that stack, which is
  what sign-out and session expiry need.
- A pending deep link is held by the shell ViewModel and appended to the signed-in stack once
  `SignedIn` is reached (matching is linked from step 10 of the skill).
- The rule from the navigation-compose shell still applies: transitions come from shell state or
  one-shot effects, never from a `LaunchedEffect` that rewrites a restored stack.

## 6. Tabs with one back stack each

- Keep one back stack per tab (`rememberNavBackStack(appNavConfig, tab.rootKey)` for each tab, in a
  fixed order) and the selected tab in `rememberSaveable`.
- Switching tabs must not drop the other tabs' saved state or ViewModels. Follow the
  `multiplestacks` recipe in [android/nav3-recipes](https://github.com/android/nav3-recipes) (and its
  multiplatform port above) for how decorators are kept per tab, instead of swapping the list passed to
  one `NavDisplay` by hand.
- Re-selecting the current tab pops that tab's stack to its root.
- Back on a tab root that is not the first tab: switch to the first tab, or exit — pick one and
  apply it on both platforms.

## 7. Back handling and results

- Interception (unsaved changes) uses the same `NavigationBackHandler` from
  `org.jetbrains.androidx.navigationevent:navigationevent-compose` as with navigation-compose; the
  handler composed last and enabled wins over `NavDisplay`'s own pop.
- Results: prefer the data layer or a shared ViewModel, as in step 9 of the skill. Navigation3 1.2
  also adds a Result API (`ResultEventBus`, `ResultEventBusNavEntryDecorator`, `ResultEffect`); check
  its API reference before using it, and use it only for one-shot UI results.

## 8. Checks

- Grep: no `NavHost(` and `NavDisplay(` in the same hierarchy; every `rememberNavBackStack(` call
  passes the configuration.
- Push every key type at least once on the iOS simulator. A key class not covered by the
  `SavedStateConfiguration` fails with a kotlinx.serialization error when the stack is saved.
- Android 16 device or emulator, `targetSdk` 36+: predictive back gesture shows the previous entry and
  the unsaved-changes guard still intercepts it.
