<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Run Loop with Permadeath

- **Plan**: context/changes/run-loop-permadeath/plan.md
- **Scope**: All phases (4 of 4)
- **Date**: 2026-12-07
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 5 warnings, 4 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | PASS |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

Automated checks re-run 2026-12-07: all touched files compile; headless score/top-5 check OK; `main_game_loop()` only defined and called from `main()`; no `scores_menu` left. All manual items were confirmed by the user per phase. Approved deviations verified working: reworked Phase 2 (runic_glyphs + bounded bevel shader), living-hero-only exit trigger, `start_new_run()` extraction.

## Findings

### F1 — UP/DOWN reversed on the map-select screen

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/menu.py (cycle_options_up / cycle_options_down, map_select_menu branches)
- **Detail**: Image-menu lists run bottom-to-top (`MAIN_MENU_BUTTONS = [QUIT, SETTINGS, NEW_GAME]`, images/menu/menu_images.py:234), so `cycle_options_up` uses index + 1. `map_buttons` run top-to-bottom, so UP moves Floor 1 → Floor 2 (down the screen) and DOWN wraps to Test map.
- **Fix**: Use index − 1 for UP and + 1 for DOWN in the map-select branches.
- **Decision**: FIXED

### F2 — Results screen: keyboard selection and mouse hover can light both buttons

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/menu.py:1058-1062
- **Detail**: Map select clears the keyboard selection when the mouse hovers a button; the results screen does not. UP (New run lit) then hover Main menu → both lit, RETURN still triggers New run.
- **Fix**: Clear the results keyboard selection when any results button is hovered, as map select does.
- **Decision**: FIXED

### F3 — Current map choice is not shown once the mouse hovers the list

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/menu.py (open_map_select / clear_map_selection)
- **Detail**: Plan: "the current choice is marked". The only mark is the keyboard `selected` glow, which hover clears; after moving the mouse nothing shows which map is remembered.
- **Fix**: Give the button of `run_state.selected_start` a permanent partial glow (highlight floor, e.g. 0.75) independent of keyboard/mouse selection.
- **Decision**: FIXED (current map keeps a 0.65 glow)

### F4 — A failed save still reports a rank

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/high_scores.py:47-52
- **Detail**: `submit()` prints the write error and still returns `index + 1`. `end_run` then reloads the old table and highlights row N (another run) with no status, as if saved.
- **Fix**: Return None when the write fails (the results screen then shows "Not in top 5"; the console already has the warning).
- **Decision**: FIXED

### F5 — Malformed score entries can crash the menu

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/high_scores.py `load()`; utilities/menu.py `format_table_row` / `format_time`
- **Detail**: `load()` validates only `score` (and accepts bool). A hand-edited entry with `"time_s": null` or a string raises in `int()` when map select or the results screen opens — uncaught, the game exits.
- **Fix**: In `load()`, keep only entries whose `score` and `time_s` are real numbers (not bool), and sort by score.
- **Decision**: FIXED

### F6 — Pausing during the death linger ends it instantly on resume

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: main.py (ESC handler in check_keyboard_events)
- **Detail**: Pre-existing: `t_ctrl.last_time` is not reset after the pause menu, so the first frame after Resume has a `dt` covering the whole pause. The linger (and the whole simulation) jumps forward; the linger now makes it visible.
- **Fix**: Reset `t_ctrl.last_time = pygame.time.get_ticks()` after `menu.menu()` returns in the ESC handler.
- **Decision**: FIXED

### F7 — Menu quads write into whatever array buffer is bound

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/opengl_menu_wraper.py:48 (draw_object)
- **Detail**: Pre-existing: `glBufferData(GL_ARRAY_BUFFER, …)` without binding `self.VBO[1]` first; drawing works, but the data lands in the last-bound buffer, which could be another renderer's instance VBO. More wrappers are drawn now.
- **Fix**: `glBindBuffer(GL_ARRAY_BUFFER, self.VBO[1])` before `glBufferData`.
- **Decision**: FIXED

### F8 — Scores file: non-atomic write, unreadable file silently replaced

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/high_scores.py `submit()`
- **Detail**: `open("w")` truncates first (a crash mid-write corrupts the file); an unreadable file loads as `[]` and the next ranked run overwrites it, losing old entries (console warning only).
- **Fix**: Write to `scores.json.tmp` and `os.replace`; copy an unreadable file to `scores.json.bak` before overwriting.
- **Decision**: SKIPPED

### F9 — Summoned minions make kills farmable

- **Severity**: OBSERVATION
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Scope Discipline
- **Location**: entities/characters/monster.py `count_kill`
- **Detail**: Counting summoned minions was the user's decision. The Iron Lich keeps summoning ettins/bishops (10/25 points each), so stalling the boss fight inflates the score.
- **Fix**: Leave as is and revisit with score tuning (S-03+), or cap/zero the weight of summoned monsters.
  - Strength: Keeps the decided behaviour; balance is a play-testing question.
  - Tradeoff: Farmable scores in the meantime.
  - Confidence: MED — depends on how long a stalled boss fight stays survivable.
  - Blind spot: Summon rate not measured.
- **Decision**: ACCEPTED (Fix A: revisit with score tuning, S-03+)
