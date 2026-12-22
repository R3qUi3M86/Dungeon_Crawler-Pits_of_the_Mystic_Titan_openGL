<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Dynamic menu text, blood palette and the Gorefall title

- **Plan**: context/changes/dynamic-menu-text/plan.md
- **Scope**: All phases (3 of 3)
- **Date**: 2026-12-22
- **Verdict**: APPROVED
- **Findings**: 0 critical, 0 warnings, 3 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | PASS |
| Scope Discipline | PASS |
| Safety & Quality | PASS |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

Every planned change is in the diff and matches its intent. Unplanned but benign changes, all reported to the user during
implementation:
- `increment_option` / `decrement_option` only act on the settings screen (before, Right could change the volume from other
  screens when the mouse sat on the hidden Effects/Music spot).
- A click that `update_menu_buttons` used is not passed on to a screen opened in the same frame.
- The `menu_texts` key `"game_paused"` is now `"paused"`: the Phase 3 grep for `game_paused` matched it.

Automated criteria re-run: `tools/check_menu_text.py` OK (47 strings, 5 stacks); `py_compile` OK on all 6 touched modules;
the leftover-machinery, removed-file and old-name greps all print nothing. Every Manual item was confirmed by the user in the
session.

## Findings

### F1 — Phase 1 commit also carries unrelated pending work

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: commit 489e140
- **Detail**: You chose "Stage all", so 489e140 also contains the new menu background, music tracks, the `main.py` /
  `sounds/sound_player.py` edits and `context/foundation/art-style.md` + `music/`. The commit body says so. Only matters if
  you revert Phase 1: those changes would go with it.
- **Fix**: none needed; revert selectively (`git checkout 489e140^ -- <paths>`) if you ever undo Phase 1.
- **Decision**: SKIPPED

### F2 — An Effects/Music click skips the rest of that frame's button updates

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/menu.py (`update_menu_buttons`, the `return True` after `increment_option`)
- **Detail**: After a volume click the loop returns early, so the buttons after it on the settings screen (Music, Back) skip
  one `update()` that frame. One frame (1/60 s) of hover/fade, never visible.
- **Fix**: record `used = True` and `continue` instead of returning, and return `used` after the loop.
- **Decision**: SKIPPED

### F3 — A button clicked to leave the menu is still lit when the pause menu reopens

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/menu.py (`menu()`)
- **Detail**: Highlights only change while `menu()` runs. Resume, clicked to return to the game, keeps highlight 1.0, so the
  next ESC shows it lit for ~0.33 s while it fades. The old image buttons behaved the same (their frame indices also froze
  outside `menu()`), so this is parity, but the plan's "no button still lit when you come back" can read as covering it.
- **Fix**: on entry to `menu()`, set `highlight = 0.0` on every `menu_buttons` entry.
- **Decision**: FIXED (menu() resets menu_buttons highlights on entry; tested by the user)
