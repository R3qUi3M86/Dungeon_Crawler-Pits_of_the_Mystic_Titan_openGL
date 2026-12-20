<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Update Window Rework

- **Plan**: context/changes/update-window-rework/plan.md
- **Scope**: All 6 phases (c702a24..bda42d4)
- **Date**: 2026-12-16
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 3 warnings, 6 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | PASS |
| Scope Discipline | WARNING |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

Every planned change is in place, and the deviations recorded in change.md are in the code as described. No planned item is missing. The new modules follow the existing structure: far_rules/far_manager are split like arenas/arena_manager, the minimap follows GuiEliteLabel, and check_far_monsters follows check_pathfinder. A symbol-table scan of every changed module found no other name shadowing like the UnboundLocalError fixed in phase 6. Compile, the old-name greps and all eight headless checks pass, and every manual check was confirmed in play.

## Findings

### F1 — A far busy monster stuck in a wind-up can still walk and use abilities

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:652
- **Detail**: The phase 3 guard "far and busy: it starts nothing new" skips monsters that are preparing an attack or attacking, so that a strike already started can finish. A wind-up only advances inside `initialize_attack_sequence`, which needs the hero in range. Scenario: a Dark Bishop is winding up when a black hole catches it, and the hero walks beyond the near range. For the rest of the hold (up to 4 s) its weapon isn't ready, so it falls through to the last branch, which calls `use_ability_if_able()`, `start_walking()` (A*) and the noise timer. It can summon or teleport off-screen, which the plan forbids.
- **Fix**: In the far busy branch, when the monster is preparing but can't strike, cancel the wind-up and stand still, so a far non-member never reaches the last branch. A strike already started (`is_attacking`) still finishes.
- **Decision**: FIXED — the guard lets through only a strike already started or a wind-up the monster can still land; any other wind-up is cancelled (`is_preparing_attack` and `attack_decision_timer` cleared, as in drop_aggro) and the monster stands still.

### F2 — Far enemy shots keep flying after the win

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/cutscene_manager.py:127-130
- **Detail**: `destroy_all_projectiles` (called once when the game is won) loops over `near_projectiles` only. Since phase 3, shots live out to SHOT_RANGE (960 px, about 20 columns) wherever the hero is. A missile fired from beyond the near range survives the clean-up, keeps updating, and can hit the hero during the win delay. Leaving far monsters alive after a win is intended ("What We're NOT Doing"). Shots surviving it is a side effect of phase 3.
- **Fix**: Loop over `entity_manager.all_projectiles` in `destroy_all_projectiles`.
- **Decision**: FIXED — `destroy_all_projectiles` loops over `all_projectiles`.

### F3 — Seven commits outside the plan landed on the change's branch

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: N/A (529c385, 33601d7, 7a1ecd5, 7b31fa9, 7e9cade, 2437832, 369e0ef)
- **Detail**: Each was requested by the user and committed separately:
  - the wander and Bulwark fix, which is recorded in change.md;
  - hero facing follows WSAD;
  - two upgrade picks per floor;
  - spike shards at 20% of the ball, noted in monster-balancing;
  - Keen edge +2, then the weapon balance;
  - the weapon card balance (merged weak cards, slower Necrolight), added after the review.

  Only the wander fix is recorded in this change. Whoever archives or reads the branch will find gameplay and balance changes it doesn't explain.
- **Fix**: Add one line per commit to change.md Notes, as out-of-plan work done on this branch.
- **Decision**: FIXED — change.md Notes lists the seven commits under "Out-of-plan work on this branch".

### F4 — A chaser can wait forever behind a blocker the field doesn't route around

- **Severity**: 💡 OBSERVATION
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Safety & Quality
- **Location**: utilities/far_manager.py:59-62, utilities/far_rules.py next_cell
- **Detail**: Plausible, not reproduced. Only far monsters that won't move are left out of the distance field. Two kinds of blocker aren't:
  - an awake far monster that has no route in its own field, so it is never picked;
  - an idle or waiting monster in the band between the two limits (9-11 rows), which is already near.

  `cell_is_free` still treats both as taken. In a 1-wide passage, a chaser behind one waits for good and keeps one of the 8 slots. In 3-wide corridors a sidestep always exists, and check_far_monsters covers that case.
- **Fix A ⭐ Recommended**: Release a chaser that has waited for some seconds (e.g. 3 s) for this frame's pick, so the slot goes to the next one.
  - Strength: Covers every kind of blocker, including ones not thought of yet, with one timer on the monster.
  - Tradeoff: A briefly blocked chaser may lose its slot and pick it back up, so the group can reshuffle a little.
  - Confidence: MED — the simulation already counts waits, so a test is easy to add; the right timeout is a judgement call.
  - Blind spot: How often 1-wide passages occur on generated floors (corridors are 3 wide; pieces may have narrow spots).
- **Fix B**: Also add near monsters in the band, and far candidates without a route, to the standing set.
  - Strength: The field routes around them as it does for idle far monsters.
  - Tradeoff: Near monsters move, so the standing set changes almost every frame. That means a field rebuild every 0.25 s, about 1.5 ms per matrix each time.
  - Confidence: MED.
  - Blind spot: Monsters in the band near the hero may block the very cells a chaser needs to hand over.
- **Decision**: FIXED via Fix A — a chaser with no free way on for `far_rules.CHASER_WAIT_SECONDS` (3 s) gives its slot up and rests for `CHASER_REST_SECONDS` (3 s): it isn't a candidate, so it stands and the fields go around it (far_manager.wait, is_candidate; Monster.far_wait_timer / far_rest_timer).

### F5 — A partial field build marks a stale field as current

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/far_manager.py:93-105
- **Detail**: Suppose the only trigger is a matrix getting its first candidate (for example the first flyer). The code builds only that field but records the current hero cell and standing set for both. The walkers' field then stays built for the old hero cell until the hero changes cell again.
- **Fix**: When the hero cell or the standing set differs from what the fields were built for, clear every field before building.
- **Decision**: FIXED — update_fields clears every field before a build whenever the hero cell or the standing set differs from what they were built for.

### F6 — The recovery after a strike doesn't run on off-screen

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: entities/characters/monster.py:1893-1903 (recover_far)
- **Detail**: `recovery_timer` (`is_recovering`, the open window after a strike) is not in `is_busy` and not in `recover_far`, so it stops while the monster is far. An arriving chaser then stands open for the rest of that window. It's harmless, but it breaks "its timers run on off-screen".
- **Fix**: Count `recovery_timer` down in `recover_far` (clear `is_recovering` at 0), as in update_decisions.
- **Decision**: FIXED — recover_far counts `recovery_timer` down and clears `is_recovering` at 0.

### F7 — arrive_near turns and paths a monster that is busy

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:1873-1891
- **Detail**: A monster that comes near while knocked back, stunned or vanished (Blinker) still gets a new facing and `initialize_monster_path_finding()`. The stun branch undoes this the next frame. A vanished Blinker or a monster mid-knockback gets turned for nothing.
- **Fix**: Keep the collision and 3x3 refresh, but skip the facing and pathfinding when `self.is_busy()`.
- **Decision**: FIXED — arrive_near returns before the facing and pathfinding when `self.is_busy()`.

### F8 — leave_near runs again after each off-screen busy spell

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/far_manager.py:49-54
- **Detail**: `far_settled` is reset while a far monster is busy, so `leave_near` (deactivate, which puts the weapon on cooldown) runs again when the busy spell ends. The contract says "once". The behaviour is sensible: the busy update re-activates the monster, so it has to settle again. But it isn't documented.
- **Fix**: Note it in change.md as an accepted deviation.
- **Decision**: FIXED — recorded in change.md Notes as an accepted deviation.

### F9 — Per-frame list scans of all_monsters, and unused temp-buffer helpers left behind

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/entity_manager.py:218,220; utilities/instance_renderer.py:46,74,289,332
- **Detail**:
  - The `character in all_monsters` checks are list scans, run twice per updated monster each frame. `all_monsters` keeps corpses for the whole floor, so the cost grows with the floor.
  - `character_temp_inst_buffer`, `projectile_temp_inst_buffer`, `update_item_temp_instance_buffer` and `update_effect_temp_instance_buffer` are never called. They were dead before this change too.
- **Fix**: Take a `set(all_monsters)` snapshot at the top of the loop, and delete the four unused helpers.
- **Decision**: FIXED (differently) — a frozen set would miss monsters removed during the loop, so a near monster is looked up in `near_characters` (remove_from_game takes it out of that list too) and only the far busy ones in `all_monsters`. The four helpers are deleted, along with the ADD/REMOVE constants only they used.
