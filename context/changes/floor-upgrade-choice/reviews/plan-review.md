<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Floor Upgrade Choice

- **Plan**: context/changes/floor-upgrade-choice/plan.md
- **Mode**: Deep
- **Date**: 2026-12-08
- **Verdict**: REVISE
- **Findings**: 1 critical, 3 warnings, 2 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | FAIL |

## Grounding
7/7 paths ✓, 9/9 symbols ✓, brief↔plan ✓, Progress↔Phases ✓

## Findings

### F1 — The upgrade screen follows the wrong exit pattern

- **Severity**: ❌ CRITICAL
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Plan Completeness
- **Location**: Phase 2 — Upgrade screen (menu.py) + floor transition hook (main.py)
- **Detail**: The results screen only leaves by starting a new run or going to the main menu. Reusing `menu()` mid-run has these traps:
  - `pause_menu` stays True during play (`menu.py:916`), so the pause screen draws over the cards and ESC RESUMEs without a pick (`:797`, `:865`).
  - Leaving with only `entering_game` set uses up the shared fade, so the next floor pops in with no fade-in.
  - The fade step is `int(5*t_ctrl.dt)` from the last game frame. `menu()` never refreshes dt. If that frame was in hit-stop, or the frame rate is above ~300 fps, the step is 0 and the menu hangs (`fade_overlay.py:26,41`).
  - The exit branch doesn't clear a new flag. `in_game` must stay True. `starting_new_game` stays True all run, so the ESC restart pattern must not be copied.
- **Fix**: Add to the Phase 2 contracts:
  - `show_upgrade_choice` clears pause/main/settings/yes_or_no and keeps `in_game` True.
  - ESC is ignored in this state.
  - The pick sets `upgrade_choice`, `fading_out = True` and `entering_game = True`; the exit branch clears `upgrade_menu`.
  - `offer_upgrade` calls `cancel_charge()`, `feedback.reset()` and sets `t_ctrl.dt = 1` before `menu.menu()`, then `pause_mouse_input()` after it; no `starting_new_game` check.
  - Add a manual check that the next floor fades in.
- **Decision**: FIXED (Fix in plan)

### F2 — Fleet dash and Long dash work against each other

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Card table + Phase 1 §2 (dash cooldown floor)
- **Detail**: With the floor rule duration + 0.2:
  - Long dash at cap (0.30) raises the floor to 0.50, so Fleet dash's second stack gives nothing, yet its text would still claim "0.5 → 0.4".
  - i-frame uptime grows from 60% to 70% with Long dash.
  - The tool copies the rule from player.py, so they can drift apart.
- **Fix A ⭐ Recommended**: An `effective_dash_cooldown()` in `run_stats` with cooldown ≥ (duration + 0.05) / 0.6, used by the hero and the tool. Effective values in the card text. Offers skip cards with zero effective gain.
  - Strength: Uptime never passes 60%; the text is never false; no copied rule.
  - Tradeoff: The two cards still overlap, but honestly.
  - Confidence: HIGH — simple arithmetic.
  - Blind spot: Whether 60% uptime feels right.
- **Fix B**: Fixed i-frames (0.23 s); Long dash adds distance only; constant floor 0.38 s.
  - Strength: The cards don't interact.
  - Tradeoff: Changes the dash feel; touches `start_dash`.
  - Confidence: MED.
  - Blind spot: Dash-attack timing reads `iframe_timer`.
- **Decision**: FIXED (differently: the user decided the dash grants no invulnerability and its base cooldown is 1.0 s; minimum 0.5 s; Fleet dash −0.15 ×2; no cooldown floor tied to duration)

### F3 — Split bolts will cause long hit-stop freezes

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 §4 + manual check 3.7
- **Detail**: Hit-stops spread over time each extend the freeze (`feedback.py:48-50`). About 8 side-bolt hits give a ~0.4-0.9 s freeze. The plan treats this only as a fallback.
- **Fix**: Side-bolt hits use `with_feedback=False` by default; the main bolt keeps full feedback; 3.7 becomes a confirmation.
- **Decision**: SKIPPED

### F4 — Black hole bites keep monsters stunned and spam pain sounds

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 §3
- **Detail**: `with_feedback=False` still sets pain (~0.33 s stop, attack interrupts) and plays pain sounds 1 in 4 (`monster.py:770-805`). A bite every 0.5 s keeps monsters stuck about two-thirds of the time: crowd control the card wasn't sized for.
- **Fix**: A quiet damage path, e.g. `take_damage(..., stagger=False)`: damage, wake-up and death, but no pain state and no pain sound. Used for bites (and side bolts and blasts if wanted).
- **Decision**: FIXED (differently: quiet damage path for bites only; side bolts and blasts keep stagger)

### F5 — Wide finisher override: say how to detect the finisher

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 3 §2
- **Detail**: The dash attack also calls `start_swing` (`player.py:724`).
- **Fix**: Override only when params is `COMBO_STEPS[-1]` (or in `choose_next_swing`), never for `DASH_ATTACK`.
- **Decision**: FIXED (Fix in plan)

### F6 — Manual check 2.8 needs a code edit to test

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 2 manual verification
- **Detail**: The check asks the user to edit code to force a short pool; the tool already proves the purse rule.
- **Fix**: Reword it to check how the purse is shown and credited, e.g. with a debug key on the upgrade screen that forces a purse-only offer, or rely on the tool.
- **Decision**: FIXED (rely on the tool; manual check dropped)
