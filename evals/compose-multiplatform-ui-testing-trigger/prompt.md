---
max_turns: 6
allowed_tools: [Read, Glob, Grep, Skill]
tags: [trigger]
---

Our notes screens live in shared/src/commonMain (Compose Multiplatform 1.13, Koin, Android-KMP library plugin). I want UI tests in commonTest that check the empty state shows when there are no notes, that tapping a row opens it, and that typing a title and pressing save calls the repository and closes the editor. We already tag the composables (notes_list, note_row_<id>, empty_state, editor_title_field, save_note_button). The tests must run on the iOS simulator and on an Android emulator. Can you set that up and write them?
