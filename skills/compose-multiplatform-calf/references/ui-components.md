# Calf UI components

Contents: [Imports](#imports) · [Controls](#controls) · [Alert dialog](#alert-dialog) ·
[Bottom sheet](#bottom-sheet) · [Date and time](#date-and-time) · [Drop-down menu](#drop-down-menu) ·
[Scaffold and bars](#scaffold-and-bars) · [Icons](#icons)

Parameters marked **1.0.0** do not exist in 0.14.0 or older.

## Imports

Each component has its own package under `com.mohamedrejeb.calf.ui`:

| Package | Contents |
|---|---|
| `.button` | `AdaptiveButton`, `AdaptiveIconButton`, `LiquidGlassButtonDefaults` |
| `.toggle`, `.slider`, `.progress` | `AdaptiveSwitch`, `AdaptiveSlider`, `AdaptiveCircularProgressIndicator` |
| `.dialog`, `.dialog.uikit` | `AdaptiveAlertDialog`; `AlertDialogIosActionStyle`, `AlertDialogIosStyle`, `AlertDialogIosAction` |
| `.sheet` | `AdaptiveBottomSheet`, `rememberAdaptiveSheetState` |
| `.datepicker`, `.timepicker` | date and time pickers, their states, `DateBounds` |
| `.dropdown` | `AdaptiveDropDown`, `AdaptiveDropDownItem`, `AdaptiveDropDownSection` |
| `.navigation` | `AdaptiveScaffold`, `AdaptiveTopBar`, `AdaptiveNavigationBar`, `UIKitUIBarButtonItem`, `UIKitUITabBarItem` |
| `.toolbar`, `.gesture`, `.uikit` | `AdaptiveToolbar`, `Modifier.adaptiveClickable`, `UIKitImage` |
| `com.mohamedrejeb.calf.sf.symbols` | `SFSymbol` |

## Controls

`AdaptiveButton`, `AdaptiveIconButton`, `AdaptiveSwitch` and `AdaptiveSlider` take the same main
parameters as their Material 3 counterparts, so replacing one is usually a rename.

| Parameter | iOS |
|---|---|
| `colors` on buttons | Used: container and content colours tint the Cupertino or Liquid Glass button |
| `liquidGlassColors` | iOS 26+ only; overrides `colors` there |
| `shape`, `elevation`, `border`, `contentPadding` | Ignored |
| `colors` on `AdaptiveSwitch` | Used below iOS 26, ignored on 26+ |

`Modifier.adaptiveClickable(shape = …) { }` is a ripple on Android and a press effect on iOS. Long
press and double tap are **1.0.0**.

## Alert dialog

`AdaptiveAlertDialog` is a `UIAlertController` on iOS. Compose it only while it is visible.

- `dismissText = null` shows one button. `onDismiss` still fires for back and outside taps on Android.
- `iosDismissButtonStyle` defaults to `Destructive`. Set `Cancel` for an ordinary cancel button.
- `iosDialogStyle = AlertDialogIosStyle.ActionSheet` slides up from the bottom.
- iOS fixes the set of buttons when the dialog is presented; a later change shows the next time.
- For custom Material content, iOS text fields or more than two buttons, use
  `AdaptiveBasicAlertDialog(iosProperties = rememberAlertDialogIosProperties(…), materialContent = { })`.
  `materialContent` is not shown on iOS, so put the same information in `iosProperties`.

## Bottom sheet

The caller opts in to `ExperimentalMaterial3Api`.

```kotlin
val scope = rememberCoroutineScope()
val sheetState = rememberAdaptiveSheetState(skipPartiallyExpanded = false)

if (uiState.isFilterOpen) {
    AdaptiveBottomSheet(
        onDismissRequest = { viewModel.onFilterDismissed() },
        adaptiveSheetState = sheetState,
    ) {
        FilterContent(
            modifier = Modifier.verticalScroll(rememberScrollState()).padding(16.dp),
            onApply = {
                scope.launch { sheetState.hide() }.invokeOnCompletion {
                    if (!sheetState.isVisible) viewModel.onFilterDismissed()
                }
            },
        )
    }
}
```

- On iOS `PartiallyExpanded` is the medium detent and `Expanded` the large one.
- The iOS sheet is the system one: `dragHandle` only decides whether the grabber shows, and `null`
  hides it.
- Do not pad the content with Compose `WindowInsets` on iOS; they describe the window, not the sheet.
- The content must bring its own padding and scrolling.
- `sheetGesturesEnabled = false` (**1.0.0**) blocks the swipe, so always give the sheet a close button.

## Date and time

The date state holds **UTC midnight of the selected day** in milliseconds:

```kotlin
val state = rememberAdaptiveDatePickerState(
    initialSelectedDateMillis = dueDate.atStartOfDayIn(TimeZone.UTC).toEpochMilliseconds(),
    selectableDates = DateBounds(minDateMillis = today.atStartOfDayIn(TimeZone.UTC).toEpochMilliseconds()), // 0.14.0+
)
LaunchedEffect(state.selectedDateMillis) {
    state.selectedDateMillis?.let { millis ->
        onDateChanged(Instant.fromEpochMilliseconds(millis).toLocalDateTime(TimeZone.UTC).date)
    }
}
AdaptiveDatePicker(state = state)
```

- `initialUIKitDisplayMode = UIKitDisplayMode.Wheels` shows wheels in place of the calendar on iOS.
- `DateBounds` is inclusive. Join it to another rule with the infix `and`, for example to skip weekends.
- `AdaptiveCompactDatePicker` is a field that opens the picker. Localise `materialConfirmText`,
  `materialDismissText` and `materialPlaceholder`: the defaults are English.
- `rememberAdaptiveTimePickerState(initialHour, initialMinute, is24Hour)`: `hour` is always 0–23. The
  iOS wheels follow the device's own 12/24-hour setting whatever `is24Hour` says.

## Drop-down menu

`AdaptiveDropDown` is an extension on `BoxScope`: put it in a `Box` with its anchor. `iosItems` (or
`iosSections`) is the iOS menu and `materialContent` is the Android one, so build both from one list:

```kotlin
Box {
    AdaptiveIconButton(onClick = { expanded = true }) { Icon(Icons.Default.MoreVert, stringResource(Res.string.more)) }
    AdaptiveDropDown(
        expanded = expanded,
        onDismissRequest = { expanded = false },
        iosItems = actions.map { action ->
            AdaptiveDropDownItem(
                title = action.label,
                isDestructive = action.isDestructive,
                onClick = { expanded = false; action.run() },
            )
        },
        materialContent = {
            actions.forEach { action ->
                DropdownMenuItem(text = { Text(action.label) }, onClick = { expanded = false; action.run() })
            }
        },
    )
}
```

For a menu on a top bar button, use `UIKitUIBarButtonItem.withMenu(image, menuItems)` in
`iosTrailingItems`, and a `DropdownMenu` in `actions`.

## Scaffold and bars

Native iOS bars are UIKit views that Compose never measures. Put them in an `AdaptiveScaffold` and
apply the `PaddingValues` it passes to `content`; a Material `Scaffold` does not know their height.

```kotlin
AdaptiveScaffold(
    topBar = {
        AdaptiveTopBar(
            title = { Text(title) },
            navigationIcon = { BackIconButton(onBack) },
            iosTitle = title,
            iosLeadingItems = listOf(
                UIKitUIBarButtonItem.image(UIKitImage.SystemName(SFSymbol.chevronLeft), onClick = onBack),
            ),
        )
    },
) { padding -> NoteList(contentPadding = padding) }
```

- `AdaptiveNavigationBar` takes `iosItems`, `iosSelectedIndex` and `iosOnItemSelected` for iOS, and
  `NavigationBarItem`s in `content` for Android. Drive both from the same selected index.
- On their own, these bars are drawn per screen, so they slide with the page during a transition. The
  bar host in 1.0.0 fixes that: see `navigation-and-foldables.md` in this folder.
- Give image items a `label` (**1.0.0**) so VoiceOver can name them. `UIKitUIBarButtonItem.back` has the
  English label "Back" by default: pass a localised one.

## Icons

- `SFSymbol.houseFill` is only a **name**, for `UIKitImage.SystemName(…)`. It draws nothing on Android.
  Dots become camel case: `square.and.arrow.up` is `SFSymbol.squareAndArrowUp`.
- `CupertinoIcon(CupertinoIcons.houseFill, contentDescription = …)` from `calf-cupertino-icons` draws
  from a bundled font on every platform.
- Apple's licence limits SF Symbols to Apple platforms. Do not export them as images for Android.
