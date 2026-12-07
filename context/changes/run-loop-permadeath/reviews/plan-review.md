<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Run Loop with Permadeath

- **Plan**: context/changes/run-loop-permadeath/plan.md
- **Mode**: Deep (claims verified inline against the code)
- **Date**: 2026-12-07
- **Verdict**: SOUND
- **Findings**: 0 critical, 1 warning, 2 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | WARNING |

## Grounding
7/7 paths ✓, 5/5 symbols ✓, brief↔plan ✓, Progress↔Phases ✓. Verified: `menu.menu()` only returns to start or resume a game (`menu.py:687-691`); the menu draws with `gui_shader` (`shader.py:712`, `main.py:394`); `GL_wraper` gives each quad its own VAO; music tracks 0–3 = floors (`sound_player.py:36`); Iron Lich dies through `Monster.take_damage`.

## Findings

### F1 — New screen flags and game_won not cleared when a run starts

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 (results New run) / Phase 4 (map select)
- **Detail**: The `entering_game` exit of `menu()` only clears `main_menu` (`menu.py:687-691`), so `results_menu` / `map_select_menu` would stay True next to `pause_menu`. `menu.game_won` is reset only by NEW_GAME/BACK (`menu.py:626`, `:633`), so New run after a win would start with `game_won=True`.
- **Fix**: Entering the game clears the new flags; New run reuses the NEW_GAME branch; add a "win → New run → ESC" manual check.
- **Decision**: FIXED

### F2 — "Floor reached" undefined for the test map

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 1 run_state / Phase 3 results layout
- **Detail**: `floor_index = -1` for the test map would show as "Floor 0".
- **Fix**: Show "Test map" when `start == "test"`.
- **Decision**: FIXED

### F3 — Text quads: reuse objects, and keep the outline inside the padding

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 2 runic_text / Phase 3 show_results
- **Detail**: `GL_wraper` VAO/VBOs are never freed, so new text objects per results screen leak buffers; `get_texture` uses `GL_REPEAT` + linear filtering (`texture_loader.py:15-21`), so edge samples wrap around.
- **Fix**: Build text objects once and update them with `set_text()`; padding ≥ outline + shadow + 2 px, or clamp the sample UVs.
- **Decision**: FIXED
