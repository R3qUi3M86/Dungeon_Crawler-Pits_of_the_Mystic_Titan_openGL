<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Combat Feel Implementation Plan

- **Plan**: context/changes/combat-feel/plan.md
- **Scope**: Phases 1–4 of 4 (full plan, commits e756aad, afa9b95, 2a05056, c9ed12c, 80e80e2)
- **Date**: 2026-12-03
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 4 warnings, 6 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

## Notes

- **Matches.** Everything else matches the plan or one of its addenda:
  - hit-stop floor and real-time timers; characters-only flash; projectile guard placement;
  - knockback isolated from AI and collisions; slams only on heavy hits;
  - snapshot update loops; crash guards;
  - wind-ups, tells and recovery;
  - combo, dash-attack and follow-ups with `Item.make_ready`.
- **Leftovers:** none from removed features (autoplay, aim override, counters, TEMP switch, mirroring, REFLEX).
- **Success criteria:**
  - All 39 Progress rows are ticked.
  - Per the user's standing rule, the game was not run in this review. The user ran every smoke and manual check during implementation.
  - The two code-review checks (2.2 snapshot loops, 2.3 empty-path guards) were re-verified in code.

## Findings

### F1 — A sinking monster can still be hit, which restarts its death logic and freezes its slide

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py `start_lava_sink` / `take_damage`
- **Detail**:
  - `start_lava_sink` clears `is_dying` and `is_overkilled` but leaves `is_dead` False. The hit filters (melee, direct projectiles, splash, cutscene kill) only skip dead or overkilled monsters.
  - So a sword swing or bolt on a sinking Ettin plays pain or death again: another hit-stop, flash and sound.
  - If the death animation then finishes, `update()` returns early before `update_render_model`. The body stops sliding and dropping while the cut line keeps rising.
- **Fix**: Return early from `take_damage` while `is_sinking`, and treat `is_sinking` as untargetable in the hit filters.
- **Decision**: FIXED (take_damage ignores sinking monsters; melee, projectile and splash filters skip them)

### F2 — A sinking monster's collider stays on the lava bank

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py `start_lava_sink` (`can_collide = False`) vs `activate()`
- **Detail**:
  - `update()` calls `activate()` every frame, which sets `can_collide` back to True, so clearing it on sink does nothing.
  - For about 1.5 s an invisible body remains where the monster touched the lava, while the sprite slides up to 3 tiles away.
  - The hero, other monsters and projectiles bump into that empty spot.
- **Fix**: While sinking, skip `activate()`'s collide reset, clear `can_collide_with_player`, and exclude `is_sinking` in the projectile check (covered by the F1 filter change).
- **Decision**: FIXED (activate() keeps collision off while sinking; can_collide_with_player cleared; projectiles skip sinking monsters via F1)

### F3 — A swap follow-up during a ranged attack breaks the previous weapon's ammo and cooldown

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: main.py `switch_weapon` follow-up path; entities/characters/player.py `follow_up_with`
- **Detail**:
  - `follow_up_with` only cancels melee attacks.
  - Mid crossbow attack with a stunned monster in aim, pressing 3 fires the Necrolight. The crossbow keeps `is_ready_to_use` True with `chainfire` 0, and its ammo is never charged.
  - The next time you select the crossbow, it fires nothing, then charges ammo and starts its cooldown.
  - `can_dash` already blocks the same case.
- **Fix**: Refuse a follow-up while a ranged attack is in progress (`hero.is_attacking and hero.selected_weapon in RANGED_WEAPONS`).
- **Decision**: FIXED (can_follow_up refuses during a ranged attack)

### F4 — Pain stagger doesn't stop monsters that are following a path

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: entities/characters/monster.py `set_speed_vector` / `take_damage`; utilities/monster_ai.py `increment_path_follow_dir_change_timer`
- **Detail**:
  - The stagger is applied when `set_speed_vector` runs. A path-following monster only calls it about every 25 frames, and pain lasts about 20 frames.
  - So a chasing monster on a path often keeps walking through its pain. Roaming monsters do stop.
- **Fix**: Zero `speed_vector` in `take_damage` when pain starts, so every monster stops at once regardless of its movement mode.
- **Decision**: FIXED (take_damage zeroes speed_vector when pain starts)

### F5 — Weapon switching is allowed mid-dash

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: main.py `switch_weapon` (normal path)
- **Detail**: The plan (Phase 1 §1) says no attack or weapon switch can start mid-dash. Attacks are blocked, and the follow-up path checks `is_dashing`, but a plain switch doesn't. It's harmless in practice.
- **Fix**: Add `not hero.is_dashing` to the normal switch condition, or record that it's allowed.
- **Decision**: FIXED (plain weapon switch blocked while dashing)

### F6 — Hero state survives death: the last swing and the lunge or dash

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/player.py `reset_dash`; main.py dash and lunge branches of `get_player_wsad_input`
- **Detail**:
  - `reset_dash` (called on resurrect) doesn't clear `swing`. Dying mid-finisher or mid-dash-attack makes the first swing after resurrecting heavy.
  - The dash and lunge movement branches run before the living, level-exit and cutscene gates. A dying hero keeps lunging for up to 0.15 s, and a dash carries into a cutscene for up to 0.18 s.
- **Fix**: Clear `swing` (and the lunge timer) in `reset_dash`, and only apply the dash and lunge branches while the hero is living.
- **Decision**: FIXED (reset_dash clears swing; lunge already cleared there; dash and lunge movement only while the hero can move)

### F7 — Swap follow-ups can skip ranged cooldowns repeatedly

- **Severity**: 💡 OBSERVATION
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Safety & Quality (balance)
- **Location**: entities/characters/player.py `can_follow_up`, `follow_up_with`
- **Detail**:
  - The crossbow's 1.2 s cooldown can be skipped after every sword hit 1 or 2, inside the 0.35 s window.
  - While any monster within 400 px of your aim is stunned, swapping between 2 and 3 fires a free shot each time.
- **Fix A ⭐ Recommended**: One free follow-up per window or per stun.
  - Approach: track a `followup_used` flag, reset when a new combo window opens or a new stun starts.
  - Strength: keeps the swap reward while removing the spam loop.
  - Tradeoff: one more flag to reset correctly.
  - Confidence: HIGH, since it follows the existing window and stun timers.
  - Blind spot: whether you consider the spam fun.
- **Fix B**: Accept as intended.
  - Strength: no change.
  - Tradeoff: the crossbow cooldown becomes mostly decorative in stunned fights.
  - Confidence: HIGH.
  - Blind spot: none significant.
- **Decision**: FIXED via Fix A (followup_used: one free follow-up per combo window or per new stun; reset on resurrect)

### F8 — Duplicated constants and dead code

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: entities/characters/player.py (`GROUND_SQUASH_Y = 0.55`, `SECONDS_PER_FRAME`); main.py (`0.55` literals); entities/characters/monster.py (`SECONDS_PER_FRAME`); utilities/monster_ai.py:23 (`attack_decision_timer_limit` unused)
- **Detail**:
  - The hero and input code use 0.55, while monster knockback uses `lighting.GROUND_SQUASH` (0.547).
  - Seconds-per-frame is defined twice, plus `0.01667` literals.
  - `attack_decision_timer_limit` is dead since `WINDUP_DICT` replaced it.
- **Fix**: Import `GROUND_SQUASH` from `lighting` in player and main, define `SECONDS_PER_FRAME` once in `constants.py`, and delete `attack_decision_timer_limit`.
- **Decision**: FIXED (GROUND_SQUASH from lighting in player and main; SECONDS_PER_FRAME once in constants.py; attack_decision_timer_limit removed)

### F9 — The lava landing slide can pass over a wall

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality (visual)
- **Location**: entities/characters/monster.py `get_lava_landing_tile`
- **Detail**: The search picks any lava tile up to 3 tiles ahead without checking the path. Between two pools separated by a thin wall or floor strip, the body could visibly slide over it. This is visual only and doesn't happen on the current test map.
- **Fix**: Only consider tiles connected to the touched tile through lava (a small flood fill within the 7×7 search).
- **Decision**: FIXED (landing search limited to lava 4-connected to the touched tile)

### F10 — Plan text still describes autoplay; two small extras undocumented

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: context/changes/combat-feel/plan.md (Testing Strategy → Integration Tests; addenda)
- **Detail**:
  - The Testing Strategy still describes `PITS_SMOKE_AUTOPLAY`. The "all testing is manual" addendum only covers it implicitly.
  - Two unplanned extras aren't recorded:
    - a heavy launch into an impassable item also slams;
    - the Bishop missile attack speed went from 3 to 4 (Phase 3).
- **Fix**: Add one addendum line covering both extras, and a note that the Testing Strategy's autoplay is superseded.
- **Decision**: FIXED (addenda: item slam, Bishop speed, Testing Strategy superseded, review fixes)
