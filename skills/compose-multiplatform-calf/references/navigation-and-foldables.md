# Calf navigation, bar host and foldables (1.0.0 only)

Contents: [Choose a path](#choose-a-path) · [Bar host](#bar-host) · [calf-navigation](#calf-navigation) ·
[List-detail](#list-detail) · [Foldables](#foldables)

None of this is published for Calf 0.14.0 or older, and all of it is experimental. It needs Compose
Multiplatform 1.13.

## Choose a path

| Need | Plain navigation, Material bars | + bar host | `calf-navigation` |
|---|---|---|---|
| Change to an existing app | none | one line in `iosMain` | rewrite of the navigation graph |
| Shared elements, custom transitions | yes | yes | no |
| iOS bars stay in place during a push | no native bars | yes | yes |
| Title follows the back swipe | no | no | yes |
| System push, pop and edge swipe | no | no | yes |
| `UISplitViewController` on iPad and iPhone Duo | no | no | yes |

For an app that already has a `NavHost` or a `NavDisplay`, start with the bar host. Choose
`calf-navigation` for a new app that should feel native on iOS first.

## Bar host

```kotlin
// iosMain: replaces ComposeUIViewController { App() }
@OptIn(ExperimentalCalfUiApi::class)
fun MainViewController(): UIViewController = AdaptiveBarHostUIViewController { App() }
```

- Every screen needs an `AdaptiveScaffold`. A screen without one does not take over the bars, so the
  previous screen's bars stay.
- The hosted bar has no back button. Put `UIKitUIBarButtonItem.back(onClick = onBack)` first in
  `iosLeadingItems`.
- More than five tabs fall back to a standalone tab bar.
- A Compose `Dialog` or `Popup` does not cover the hosted bars. Use `AdaptiveAlertDialog` or
  `AdaptiveBottomSheet`.
- Calf's docs call the hosted navigation bar and toolbar stable. The hosted tab bar, the collapsing
  large title and bars in two panes are experimental.

## calf-navigation

It wraps Navigation 3: you own the back stack, and iOS shows it in a `UINavigationController`.

```kotlin
@Serializable data object Notes : NavKey
@Serializable data class NoteDetail(val id: String) : NavKey

private val navConfig = SavedStateConfiguration {
    serializersModule = SerializersModule {
        polymorphic(NavKey::class) {
            subclass(Notes::class)
            subclass(NoteDetail::class)
        }
    }
}

@OptIn(ExperimentalCalfNavigationApi::class)
@Composable
fun AppNavigation() {
    // Without a configuration the stack is lost on Android recreation and process death.
    val backStack = rememberAdaptiveNavBackStack(Notes, configuration = navConfig)
    val notesTitle = stringResource(Res.string.notes)
    val detailTitle = stringResource(Res.string.note)

    AdaptiveNavDisplay(backStack) { key ->
        when (key) {
            is Notes -> adaptiveNavEntry(
                key = key,
                title = { Text(notesTitle) },
                iosTitle = notesTitle,
                largeTitle = true,
            ) { padding -> NotesScreen(padding, onOpen = { backStack.add(NoteDetail(it)) }) }

            is NoteDetail -> adaptiveNavEntry(
                key = key,
                title = { Text(detailTitle) },
                navigationIcon = { BackIconButton { backStack.removeLastOrNull() } }, // Android only
                iosTitle = detailTitle,
            ) { padding -> NoteDetailScreen(key.id, padding) }

            else -> error("Unknown key: $key")
        }
    }
}
```

- Make the display the root of the screen, inside the theme. Do not nest it in another `Scaffold` with
  bars. On iOS each entry is painted with `colorScheme.background`.
- Use the `padding` as `contentPadding` on a lazy list. For a scrolling column put it **inside** the
  scroll: `Modifier.verticalScroll(state).padding(padding)`.
- `onBack` and `entryDecorators` do nothing on iOS. Code that must run on back (save, confirm) cannot
  live there. Set `iosGestureEnabled = false` on that entry and handle its own bar button.
- Tabs: `rememberAdaptiveTabState(…)`, `AdaptiveTabDisplay` and `adaptiveTab(…)`. Each tab keeps its
  stack. `tabBarShown = false` hides the tab bar for an entry.
- Navigate inside a tab with `state.backStackOf(tab)`. A `state.backStack` captured while the entry is
  built can be another tab's stack on iOS.
- Not supported: modal presentation and deep links. Parse the link yourself and edit the back stack.

## List-detail

Pass `listDetail = rememberAdaptiveListDetailSettings()`, give the list entry
`paneRole = AdaptivePaneRole.List(detailPlaceholder = { … })` and the detail
`paneRole = AdaptivePaneRole.Detail`. Open items with `backStack.selectDetail(list = Notes, detail = NoteDetail(id))`;
`add` would grow the stack on every tap while two panes are shown. A deep link must put the list below
the detail.

On plain Navigation 3, use `rememberCalfListDetailSceneStrategy()` from `calf-foldable-navigation3` in
place of the Material strategy, which does not see the fold on iOS.

## Foldables

```kotlin
val foldState = rememberFoldState()
val panes = foldState.calculatePanes(LocalWindowInfo.current.containerSize.toSize())
if (panes.count == 2) TwoPaneNotes(panes) else SinglePaneNotes()
```

- `foldState.posture` is `NoFold`, `Closed`, `HalfOpen` or `Flat`. Lay out from the posture, not from
  the hinge angle, which changes on every frame.
- Fold regions on iPhone Duo need iOS 27.1 and an app **built with Xcode 27.1 or later**. With an older
  Xcode `calculatePanes` returns one pane.
- `rememberCalfWindowAdaptiveInfo()` fills in the window posture that Material 3 adaptive leaves empty
  on iOS.
- Keep `WindowSizeClass` for breakpoints; Calf does not replace it.
