# Run Loop with Permadeath Implementation Plan

## Overview

Give a run a real end. When the hero dies, the run is over: the body lingers, the screen fades to a results screen that shows the run's score and the top-5 best runs, and the player can start a new run or go back to the main menu. Winning (placing the Lich eye) goes through the same results screen with the victory text and a win bonus. New Game opens a map-select screen (Floor 1–4 or the test map); only runs started on Floor 1 enter the saved top-5. All new text is rendered from `fonts/ComicRunes.ttf` with a GUI-shader effect that imitates the look of the existing pre-made text images.

This is roadmap slice S-01 (`context/foundation/roadmap.md`, milestone M-1 Roguelite mode, scope anchor MS-01). It also removes the nested game loops the roadmap flags as a risk (Baseline: Level flow).

## Current State Analysis

- **Nested loops.** `start_new_game` (`main.py:412-430`) and `start_next_level` (`main.py:432-444`) each end by calling `main_game_loop()`, which never returns. Every new floor and every new game from the ESC menu (`main.py:277-282`, and the win path `main.py:367-374`) starts another loop inside the running one, so the call stack grows for the whole session.
- **HUD bug on the same path.** `start_next_level` assigns `gui_manager = GuiManager(...)` without `global gui_manager` (`main.py:440`), so from floor 2 on `draw_gui` and `update_gui` use the floor-1 manager while `cutscene_manager` / `entity_manager` push narrator text and pickups to the new one.
- **Death does nothing.** `Hero.take_damage` (`entities/characters/player.py:828-843`) sets `is_living=False` and `is_dying`/`is_overkilled`; the animations set `is_dead=True` when they finish (`player.py:445-458`). Nothing reads it; only debug **P** (`main.py:233-242`) revives.
- **No score.** The "scores" menu (`utilities/menu.py:274-276`, `scores_menu`) draws the static victory image `images/menu/scores.png` ("You have defeated the Iron Lich ... Thank you for playing this demo!") and is shown only after a win (`main.py:367-374`). Gold lives in `hero.currency[GOLD_COINS]` (`player.py:191`, filled at `utilities/entity_manager.py:1062-1063`). Kills and floors are not counted anywhere.
- **Monster deaths have two entry points.** `Monster.take_damage` (`entities/characters/monster.py:771-802`) sets `is_living=False` on the first lethal hit (dying or overkill branch). `Monster.start_lava_sink` (`monster.py:956-968`) sets `is_living=False` for a monster knocked into lava. The win cutscene kills every monster left through `take_damage` (`utilities/cutscene_manager.py:122-125`).
- **Start map.** `start_new_game` loads the debug `level_painter.test_map` (`main.py:422`); `start_next_level` finds the next floor with `levels.index(level_layout)` (`main.py:435`). The test map has no exit tile (`N`), so it can't reach that lookup. Music track = floor index (`play_music(0)` on start, `play_music(next_level_index)` on travel; `-1` is the menu track).
- **Menu engine.** `menu.menu()` is its own loop that returns only when the player enters/resumes a game (`entering_game` after the fade, `menu.py:687-691`). State is a set of module booleans (`main_menu`, `settings_menu`, `pause_menu`, `yes_or_no_menu`, `scores_menu`, `in_game`). Buttons are pre-made image sequences (10 glow frames) wrapped by `GL_wraper` (`utilities/opengl_menu_wraper.py`); mouse x is shifted so 0 is screen centre (`menu.py:679-680`). There is no text rendering in the menu.
- **GUI shader.** `fragment_src2` (`utilities/shader.py:555-635`) picks an effect by `effect_params[0]` (1 = texture overlay, 2 = HP bar). `GL_wraper` only enables attributes 0–5 and sends 12 floats per instance, so `effect_params` (attribute 6) reads as 0 for menu quads.
- **Timing.** `t_ctrl.dt` is scaled by hit-stop (`utilities/t_ctrl.py:13`) and is not reset after the pause menu, so it can't be used as a run clock.
- **Testing.** No test suite; the user play-tests every change (memory: never run the game or smoke runs to verify). Pure modules that import nothing game-related (like `utilities/run_stats.py`) can be checked headlessly with a one-off script.

## Desired End State

- `main()` runs one outer loop: start a run → play it → when a new run is requested, start the next one. Floor travel loads the next map in place. No function starts `main_game_loop()` from inside another.
- A run tracks: start map, floor reached, floors cleared, kills per monster type, gold (read from the hero at the end), real play time and outcome (death / win). Leaving a run through ESC → Leave Game abandons it: nothing is saved.
- **Score** = floors cleared × 1000 + kills × weight (Ettin 10, Dark Bishop 25, Iron Lich 500, any other type 10) + gold + 5000 on a win. Time is shown and saved, not scored. "Floors cleared" counts each floor left through its exit, plus the floor on which the game is won.
- **Death flow**: the hero's death/overkill animation finishes → the body lingers ~2 s with the world running and player input off → fade out → results screen "You have fallen".
- **Win flow**: the existing win sequence (monsters overkilled, projectiles destroyed, fade) → results screen with the victory image and "+5000 victory".
- **Results screen**: this run's score and breakdown (floor reached, floors cleared, kills, gold, time), the top-5 table with this run highlighted (or "not in top 5"), or "Practice run – not saved" when the run didn't start on Floor 1; buttons **New run** (same start map, straight into the game) and **Main menu**.
- **Top-5** is saved to `scores.json` in the repo root (gitignored), survives relaunches, and a missing or corrupt file means an empty table and a console warning, never a crash.
- **Map select**: New Game on the main menu opens a screen with Floor 1, Floor 2, Floor 3, Floor 4, Test map (default selection Floor 1) next to the top-5 table, and Back. Choosing one starts the run on that map; the choice is remembered for New run and for the next visit.
- All new text (screen titles, numbers, tables, text buttons) is ComicRunes rendered through a new GUI-shader effect: steel-blue vertical gradient, bevel, dark outline and drop shadow, with a hover highlight that brightens toward the cyan of the hovered image buttons.
- The smoke run (`PITS_SMOKE`) still skips the menu and starts on the test map.

### Key Discoveries:

- `menu.menu()` only ever returns to start or resume play (`menu.py:687-691`), so if `main_game_loop()` returns whenever a menu call came back with `settings.starting_new_game`, every route (main menu New Game, results New run, Leave → main menu → New Game) funnels into the outer loop.
- Per-monster "already counted" flag gives exactly-once kill counting across both death entry points and the win auto-kill; the user chose to count all of them (player damage, lava, summoned minions, win auto-kill).
- `GL_wraper` owns its VAO, so adding attribute 6 there doesn't affect `gui_renderer`'s in-game quads; zeros keep effect 0 = today's behaviour for every existing menu quad.
- `glDeleteTextures(1, [wrapper.textures])` + `get_texture(surface)` is the existing pattern for re-texturing a menu quad (`menu.py:295-296`); dynamic text follows it.
- The victory image is 723×590, too tall to share the 720-px screen height with a results panel, so the results screen uses two columns.

## What We're NOT Doing

- No score multipliers or a time bonus; time is display-only (user decision).
- No saving for runs started on Floor 2+, the test map, or abandoned through Leave Game.
- No permanent unlocks / carry-over between runs (roadmap Parked; Open Question 2).
- No new image art: new buttons and text are rendered from the font.
- No change to the pause menu's buttons, settings screen or the existing image buttons.
- No run seeds, no randomized spawns (S-02), no between-floor screen (S-03).
- No starting kit for runs started on later floors: a practice run on Floor 3 starts with a fresh hero (practice is not saved anyway).
- Ties in the top-5: a new run enters the table only if it beats the 5th score strictly; equal scores keep the older run first. (Planner's choice; trivial to flip.)

## Implementation Approach

Build bottom-up so each phase is playable: first make the run loop flat and give it state and a score (console summary, back to main menu), then add the text renderer, then the results screen that uses it, then the map-select screen. Score rules and the scores file are pure modules so their rules can be checked headlessly without opening the window.

## Critical Implementation Details

- **State sequencing (death vs. floor travel).** A hero killed by a projectile during the fade to the next floor must not arrive on the next floor dead. When the fade reaches black and the hero is not living, cancel the travel (stay on the current floor) and let the death sequence run; the run ends on the floor being left, which does not count as cleared.
- **Death vs. win.** Once `menu.game_won` is set the death sequence is never started (all monsters are overkilled and projectiles destroyed right after). If the hero is already dying the puzzle cannot be used (`use_puzzle` must require a living hero).
- **Debug P during the linger.** Reviving before the fade starts cancels the death sequence; once the fade has started, the run ends. Input blocking: once the run-ending fade has started, ESC and gameplay keys are ignored (same guard style as `moving_to_next_level`).
- **Run clock.** Add the real duration of each game-loop frame (perf_counter), capping a single frame at 0.25 s, so time spent in the pause menu (which runs inside one frame) adds at most 0.25 s.

## Phase 1: Flat run loop, run state and score

### Overview

Remove the nested loops, fix the HUD manager on later floors, track the run, end it on death, compute the score and save Floor-1 runs to the top-5 file. Until Phase 3, the end of a run prints a summary to the console and returns to the main menu.

### Changes Required:

#### 1. Run state module

**File**: `utilities/run_state.py` (new, pure: imports nothing game-related)

**Intent**: Hold the current run's numbers and the start-map choice in one place that `main`, `monster` and `menu` can read without import cycles or opening the window.

**Contract**: module globals + functions:
- `START_MAPS = [0, 1, 2, 3, "test"]` (floor indices into `level_painter.levels`, or the test map); `selected_start` (persists across runs, default `0`).
- `start_run(start)`: resets the run: `start`, `floor_index` (`-1` for the test map; any display of "floor reached" shows "Test map" for such a run, never "Floor 0"), `floors_cleared=0`, `kills` (dict name → count), `time_s=0.0`, `outcome=None`.
- `record_kill(monster_name)`, `floor_cleared()` (increments `floors_cleared` and `floor_index`), `add_time(seconds)`, `end_run(outcome, gold)` → returns a summary dict `{score, floors_cleared, floor_reached, kills_total, kills, gold, time_s, won, start, date}` using `high_scores.compute_score`.
- `is_ranked()` → True only when the run started on Floor 1 (`start == 0`).

#### 2. Score and top-5 file

**File**: `utilities/high_scores.py` (new, pure)

**Intent**: The score formula and the persistent top-5 table.

**Contract**:
- `KILL_WEIGHTS = {"ettin": 10, "dark bishop": 25, "iron lich": 500}`, default 10; `FLOOR_POINTS = 1000`; `WIN_BONUS = 5000`. Use the same strings as `ETTIN`/`DARK_BISHOP`/`IRON_LICH` in `utilities/constants.py` (copied as literals: `constants` does `from settings import *`, which opens the window, so it must not be imported here).
- `compute_score(floors_cleared, kills, gold, won) -> int`.
- `SCORES_PATH = "scores.json"`, `TOP_N = 5`; `load() -> list[dict]` (missing file → `[]`; unreadable/invalid JSON or wrong shape → `[]` + one console warning); `submit(summary) -> rank or None` inserts by score descending (a new entry goes after existing equal scores), keeps 5, writes the file, returns the 1-based rank or `None` if it didn't make the table. A write failure prints a warning and still returns the rank.

**File**: `.gitignore` — add `scores.json`.

#### 3. Kill counting

**File**: `entities/characters/monster.py`

**Intent**: Count each monster exactly once, at the first moment it stops living, whatever killed it.

**Contract**: `self.kill_counted = False` in `__init__`; a small method that, when not yet counted, sets the flag and calls `run_state.record_kill(self.NAME)`. Call it in `take_damage` where the lethal branch sets `is_living = False` (covers dying, overkill and the win auto-kill) and in `start_lava_sink`.

#### 4. Flat loop, floor travel and run end

**File**: `main.py`

**Intent**: One outer loop; floors load in place; death and win end the run through one function.

**Contract**:
- `main()`: prepare GL and wrappers; menu unless smoke; then `while True: start_new_game(); main_game_loop()`.
- `start_new_game()`: no longer calls `main_game_loop()`. Starts the run with `run_state.start_run(...)` (smoke run → `"test"`, otherwise `run_state.selected_start`), loads `level_painter.levels[i]` or `test_map`, plays music for that floor (test map: track 0), resets the end-of-run state below.
- `start_next_level()`: `global gui_manager`; `run_state.floor_cleared()`; next map from `run_state.floor_index` (not `levels.index`); no `main_game_loop()` call.
- `main_game_loop()`: returns at the end of a frame when a restart was requested (a module flag set wherever `menu.menu()` returns with `settings.starting_new_game`: the ESC handler and the end-of-run path). Adds capped frame time to `run_state` each frame.
- New `check_hero_death()` called next to `check_win_conditions()`: linger timer (~2 s, `t_ctrl.dt`-based like `game_won_delay`) after `hero.is_dead`, then fade out; on fade-in call `end_run(DEATH)`. Skipped while `menu.game_won`. Reset if the hero is living again before the fade (debug P).
- `check_win_conditions()`: on fade-in call `end_run(WIN)` instead of opening `scores_menu` directly.
- `end_run(outcome)`: `summary = run_state.end_run(outcome, hero gold)`; `rank = high_scores.submit(summary)` only if `run_state.is_ranked()`; print a one-line summary (Phase 1); set menu state to main menu out of game (`pause_menu=False`, `in_game=False`, `main_menu=True`), play menu music, `menu.menu()`, request restart.
- `check_next_level_travel()`: when the fade reaches black and the hero is not living, cancel the travel instead of loading (see Critical Implementation Details).
- Block ESC/gameplay keys once the run-ending fade has started.

**File**: `utilities/entity_manager.py` — `use_puzzle` requires `hero.is_living`.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile main.py utilities/run_state.py utilities/high_scores.py entities/characters/monster.py utilities/entity_manager.py`
- A headless one-off script (not committed) importing only `utilities.run_state` and `utilities.high_scores` confirms: score for 2 floors, kills {ettin: 3, dark bishop: 1, iron lich: 1}, 40 gold, win = 2000+30+25+500+40+5000 = 7595; an unknown monster type weighs 10; submitting 6 runs keeps the best 5 in order; an equal score goes after the existing one; a 6th-place run returns `None`; a corrupt `scores.json` (in a temp dir) loads as `[]` without raising; `is_ranked()` is False for start 2 and `"test"`.
- No `main_game_loop()` call remains outside `main()`: `grep -n "main_game_loop()" main.py` shows only the definition and the call in `main()`.

#### Manual Verification:

- New Game starts on Floor 1 (not the test map).
- Walk through all exits to Floor 4: each floor loads, narrator text and pickups show on the HUD on later floors, the boss bar appears on Floor 4.
- Die: the body stays ~2 s, the screen fades, the console prints the summary (floors, kills, gold, time, score), the main menu appears; New Game starts a fresh hero on Floor 1.
- Die 5+ times in a session: no slowdown or recursion error; `scores.json` holds the best 5; relaunch keeps them.
- Press P during the linger: the hero revives and the fade doesn't start.
- ESC → Leave Game mid-run: nothing is saved.
- Win (test path or full run): the existing win sequence ends in a console summary with the +5000 bonus and the main menu.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Runic text rendering

### Overview

Render arbitrary strings with ComicRunes and style them on the GPU so they match the existing text images; provide text buttons with a hover highlight.

### Changes Required:

#### 1. GUI shader text effect

**File**: `utilities/shader.py` (`fragment_src2`)

**Intent**: Effect 3 turns a white-on-transparent glyph texture into the steel-blue runic look of `title.png` / the button images.

**Contract**: `effect_params = [3, highlight, 0, 0]`. Using the glyph alpha as a mask, sampled with a texel step from `textureSize(s_texture, 0)`:
- fill = vertical gradient over the quad (pale blue-grey at the top → darker steel teal at the bottom);
- bevel = lighten where alpha rises toward the upper-left, darken toward the lower-right;
- outline = near-black where the pixel is transparent but a neighbour within ~2 px is opaque;
- drop shadow = darkened alpha offset ~3 px down-right, under the outline;
- `highlight` (0..1) blends the fill toward the bright cyan of the hovered button frames.
Effects 0–2 unchanged.

#### 2. Effect params on menu quads

**File**: `utilities/opengl_menu_wraper.py`

**Intent**: Let a `GL_wraper` send `effect_params` (attribute 6).

**Contract**: `draw_object(depth, alpha=1.0, switcher=0, effect=(0,0,0,0))`; the instance buffer grows to 16 floats (stride 64) with attribute 6 at offset 48 and divisor 1; existing callers send zeros.

#### 3. Text helper

**File**: `utilities/runic_text.py` (new)

**Intent**: A string → GL quad with padding for outline/shadow, and a clickable text button.

**Contract**:
- `RunicText(text, size, center)` (center in menu coordinates, x relative to screen centre like `menu.py` rects): renders `fonts/ComicRunes.ttf` in white with transparent padding of at least outline reach + shadow offset + 2 px (textures use `GL_REPEAT` + linear filtering, `texture_loader.py:15-21`, so edge samples would otherwise wrap to the opposite side; alternatively clamp the sample UVs in the effect), wraps it in a `GL_wraper`; `set_text(text)` re-renders only when the text changed and deletes the old texture; `draw(depth, highlight=0.0)` draws with effect 3. Fonts cached per size.
- `RunicButton(text, size, center)`: a `RunicText` plus `rect` hit-testing, an animated `highlight` (rises/falls like `animate_button`), the menu select sound on hover-in and a `selected` flag for keyboard navigation.

**File**: `utilities/menu.py` — temporary sample: draw one `RunicText` and one `RunicButton` on the main menu so the look can be judged (removed in Phase 3).

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/shader.py utilities/opengl_menu_wraper.py utilities/runic_text.py utilities/menu.py`

#### Manual Verification:

- The game starts (the shader compiles) and the existing menu screens, buttons, sliders, cursor and fade look unchanged.
- The sample text reads as the same family as the title and button images (gradient, bevel, outline, shadow); the sample button brightens on hover and plays the select sound.
- The in-game HUD looks unchanged.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Results screen

### Overview

Replace the console summary and the old static scores screen with a results screen for death and win.

### Changes Required:

#### 1. Results menu state

**File**: `utilities/menu.py`

**Intent**: A `results_menu` state that shows a run summary and the top-5, with New run / Main menu.

**Contract**:
- `show_results(summary, rank, ranked)` stores what to show and switches state (`results_menu=True`, other states off, `in_game=False`); it builds/updates the `RunicText`s.
- Layout, two columns: left = headline (death: large "You have fallen"; win: the existing victory image `scores_text_w`, scaled to fit the column); right = this run (Score, Floor reached, Floors cleared, Kills, Gold, Time as m:ss, "+5000 victory" on a win), then "Best runs" with up to 5 lines (score, floor, time) and the new run's line highlighted, or "Not in top 5", or "Practice run – not saved" when not ranked.
- Buttons `RunicButton` "New run" → reuse the `NEW_GAME_BUTTON` branch of `enter_selected_option` (`settings.starting_new_game=True`, music fade, fade out, `game_won=False`, `in_game=True`, `entering_game=True`); "Main menu" → `main_menu=True`, menu music. Mouse hover/click, UP/DOWN + RETURN, ESC = Main menu.
- The `entering_game` exit of `menu()` (`menu.py:687-691`) also clears `results_menu` (and `map_select_menu` in Phase 4), so only `pause_menu` is set when play starts.
- The headline shows "Test map" instead of a floor number when the run started on the test map (`start == "test"`).
- Build the screen's `RunicText`s/`RunicButton`s once (first use) and update them with `set_text()` on later results; never create new ones per run (each `GL_wraper` allocates a VAO/VBOs that are never freed).
- Remove `scores_menu` and its draw/back handling; remove the Phase 2 sample.

**File**: `main.py` — `end_run` calls `menu.show_results(...)` instead of printing and opening the main menu (keep a one-line console print).

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/menu.py main.py`
- `grep -n "scores_menu" utilities/menu.py main.py` finds nothing.

#### Manual Verification:

- Death → linger → fade → "You have fallen" with correct numbers (compare kills/gold with what was picked up and killed).
- A top-5 run is highlighted at its rank; a weak run shows "Not in top 5".
- New run starts a fresh run immediately; Main menu returns to the main menu with menu music; ESC does the same as Main menu.
- Win shows the victory image, "+5000 victory" and a score that includes it.
- Hover and keyboard selection on both buttons work and sound like the other menus.
- Win → New run: the new run plays normally (keys work, no second win sequence) and ESC shows the normal pause menu.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Map-select screen

### Overview

New Game opens a screen to choose the start map, showing the top-5 next to it.

### Changes Required:

#### 1. Map-select menu state

**File**: `utilities/menu.py`

**Intent**: A `map_select_menu` state between the main menu and the game.

**Contract**:
- Main menu New Game → `map_select_menu=True` (no fade yet), keyboard selection preset to `run_state.selected_start`.
- Left column: title "Choose your descent" (or similar), `RunicButton`s "Floor 1", "Floor 2", "Floor 3", "Floor 4", "Test map" mapped to `run_state.START_MAPS`; the current choice is marked. Choosing one sets `run_state.selected_start` and starts the game exactly like today's New Game (music fade, `settings.starting_new_game`, fade out). Below: "Only Floor 1 runs are ranked".
- Right column: "Best runs" from `high_scores.load()` (or "No runs yet").
- Back (reuse the existing image back button) or ESC → main menu. UP/DOWN/RETURN navigation.
- Results-screen New run keeps using `run_state.selected_start`.
- The `entering_game` exit of `menu()` also clears `map_select_menu`; the screen's text objects are built once and reused, like the results screen.

**File**: `main.py` — `start_new_game` already reads `run_state.selected_start` (Phase 1); the smoke run still forces the test map.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/menu.py main.py`

#### Manual Verification:

- New Game → map select → Floor 1 plays as before; Floor 3 starts on level 3 with level-3 music; Floor 4 plays the boss cutscene when you reach it; Test map loads the debug map.
- A death on a Floor 3 start shows "Practice run – not saved" and `scores.json` is unchanged.
- New run after a Floor 3 start begins on Floor 3 again; returning to map select shows Floor 3 as the current choice.
- Back / ESC return to the main menu; the top-5 shown matches the results screen.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

- No test suite. The pure modules (`run_state`, `high_scores`) are checked with a one-off headless script (Phase 1 Automated): score arithmetic, default kill weight, top-5 ordering and tie rule, corrupt-file handling, ranked/practice rule.

### Integration Tests:

- None automated; the user play-tests (no game launches or smoke runs by the agent).

### Manual Testing Steps:

1. Full run Floor 1 → 4 and win: every floor loads, HUD works on later floors, victory results include +5000, run enters the top-5.
2. Die on Floor 1 several times in a row: no slowdown, results correct each time, New run is instant.
3. Die during the fade to the next floor (let a projectile hit while entering the exit): the hero stays on the current floor and the run ends there.
4. P during the linger cancels the death; ESC → Leave Game saves nothing.
5. Delete / corrupt `scores.json`: the game starts, shows "No runs yet", the next ranked run recreates the file.
6. Practice starts (Floor 2–4, test map) never change `scores.json`.

## Performance Considerations

Text textures are re-rendered only when a string changes (screen open), not per frame. The game loop adds one perf_counter read per frame. Removing nested loops removes the growing call stack.

## Migration Notes

`scores.json` is new and gitignored; no existing data. The old `scores_menu` path is replaced by the results screen; the victory image is reused there.

## References

- Roadmap item: `context/foundation/roadmap.md` (S-01, MS-01; Baseline: Level flow, Death / game over, Score)
- Prior foundation: `context/archive/2026-12-04-tunable-run-stats/plan.md` (pure-module + headless-check pattern, `utilities/run_stats.py`)
- Loop/flow: `main.py:346-374`, `main.py:412-498`; menu engine `utilities/menu.py:595-880`
- Deaths: `entities/characters/player.py:445-458`, `:828-843`; `entities/characters/monster.py:771-802`, `:956-968`; `utilities/cutscene_manager.py:122-125`
- GUI shader: `utilities/shader.py:500-635`; menu quad wrapper `utilities/opengl_menu_wraper.py`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Flat run loop, run state and score

#### Automated

- [x] 1.1 Touched files compile — 9d69f1b
- [x] 1.2 Headless score / top-5 / ranked-rule check passes — 9d69f1b
- [x] 1.3 No nested main_game_loop() call remains — 9d69f1b

#### Manual

- [x] 1.4 New Game starts on Floor 1 — 9d69f1b
- [x] 1.5 Floors 1→4 load in place with a working HUD and boss bar — 9d69f1b
- [x] 1.6 Death lingers, fades, prints the summary and returns to the main menu — 9d69f1b
- [x] 1.7 Repeated deaths: no slowdown; top-5 saved and kept across relaunch — 9d69f1b
- [x] 1.8 P during the linger cancels the death — 9d69f1b
- [x] 1.9 Leave Game saves nothing — 9d69f1b
- [x] 1.10 Win ends in a summary with the +5000 bonus — 9d69f1b

### Phase 2: Runic text rendering

#### Automated

- [x] 2.1 Touched files compile — b30dc9a

#### Manual

- [x] 2.2 Shader compiles; existing menus, cursor and fade unchanged — b30dc9a
- [x] 2.3 Sample text matches the runic image style; sample button hover works — b30dc9a
- [x] 2.4 In-game HUD unchanged — b30dc9a

### Phase 3: Results screen

#### Automated

- [x] 3.1 Touched files compile — a9c67fa
- [x] 3.2 Old scores_menu path removed — a9c67fa

#### Manual

- [x] 3.3 Death results screen shows correct numbers — a9c67fa
- [x] 3.4 Top-5 highlight / "Not in top 5" shown correctly — a9c67fa
- [x] 3.5 New run, Main menu and ESC behave as specified — a9c67fa
- [x] 3.6 Win shows the victory image and bonus — a9c67fa
- [x] 3.7 Button hover and keyboard navigation work — a9c67fa
- [x] 3.8 Win → New run plays normally and ESC shows the pause menu — a9c67fa

### Phase 4: Map-select screen

#### Automated

- [x] 4.1 Touched files compile — aed7854

#### Manual

- [x] 4.2 Each start map loads correctly (music, boss cutscene, test map) — aed7854
- [x] 4.3 Practice runs are not saved — aed7854
- [x] 4.4 New run and map select remember the chosen start — aed7854
- [x] 4.5 Back / ESC and the top-5 display work — aed7854
