<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Gold Shop Implementation Plan

- **Plan**: context/changes/gold-shop/plan.md
- **Scope**: All phases (5 of 5)
- **Date**: 2026-12-09
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 5 warnings, 4 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

Success criteria: `tools/check_shop.py` passes (6 entries). `tools/check_upgrades.py` passes. All touched modules compile. All 51 Progress items are checked, and the developer confirmed every manual check.

## Findings

### F1 — Cloak survives damage already in motion

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Safety & Quality
- **Location**: entities/characters/player.py:647 (release_charge), utilities/combat_manager.py:9
- **Detail**: The cloak breaks on new input (LMB, a started RMB alt, a swap follow-up), not on damage the hero deals. You can drink while an attack is already under way:
  - a crossbow charge, released after drinking;
  - a sword swing or combo still running;
  - a black hole already open.

  In each case, damage lands while the hero is still cloaked. `wake_up_any_sleeping_monsters...` returns early and `take_damage` doesn't wake searching monsters, so the monsters take the hits and stay oblivious.
- **Fix A ⭐ Recommended**: break the cloak where the hero's own attacks fire: `release_charge` (the pierce shot) and `combat_manager.attack_monster_with_melee_attack` / `attack_monsters_with_ranged_weapon` (a swing or shot that lands).
  - Strength: Matches the plan's intent ("attacks break the cloak") however the attack started; a few one-line hooks.
  - Tradeoff: The open black hole still bites cloaked (it isn't an attack being made), which fits the "pre-fired projectile" non-trigger.
  - Confidence: HIGH: these are the only hero attack entry points.
  - Blind spot: Chainfire weapons fire several shots per attack; break_cloak is idempotent, so that's fine.
- **Fix B**: Refuse to drink the elixir while attacking or charging.
  - Strength: Smallest change; no cloaked damage at all.
  - Tradeoff: Drinking does nothing at times, with no feedback; it still doesn't cover an open black hole.
  - Confidence: MED.
  - Blind spot: How it feels with H/Q/E/R mid-combo.
- **Decision**: FIXED (Fix A: break_cloak in combat_manager attack_monster_with_melee_attack, attack_monsters_with_ranged_weapon, launch_alt_projectile)

### F2 — Drinking makes sleeping monsters turn erratically

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py drop_aggro (~L738-747)
- **Detail**: `drop_aggro` calls `end_pathfinding()` and `reset_obstacle_avoidance_flags()` on idle monsters too, and both set `is_roaming = True`. An idle monster with `is_roaming` re-rolls its turn interval to 1–12 instead of the idle 5 (`monster_ai.py:52-54`). Sleepers start sweeping their sight cone erratically and spot the hero sooner once the cloak ends. The comment about reading `was_idle` first is misleading: those calls never touch `is_idle`.
- **Fix**: For idle monsters, skip the pathfinding/avoidance reset (they have none), and fix the comment.
- **Decision**: FIXED (idle monsters skip the pathfinding/avoidance reset)

### F3 — Consumables usable during the boss cutscene

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/entity_manager.py:1128 (can_use_selected_consumable)
- **Detail**: LMB and RMB are blocked during the cutscene (`main.py:196, 246`); SPACE and H/Q/E/R are not. A thunder stone mid-cutscene damages, launches and stuns monsters. An elixir runs `drop_all_aggro` while the cloak timer is frozen.
- **Fix**: Add `and not cutscene_manager.playing_cutscene` to `can_use_selected_consumable`.
- **Decision**: FIXED (can_use_selected_consumable checks the cutscene)

### F4 — Shop still buys during the Leave fade

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/menu.py:692 (use_shop_button), :700 (leave_shop)
- **Detail**: Nothing checks whether Leave or ESC has started the fade. Clicks or Enter during the fade-out still buy (spending gold), and a second ESC replays the push sound.
- **Fix**: `if entering_game: return` at the top of `use_shop_button` and `leave_shop`.
- **Decision**: FIXED (use_shop_button and leave_shop return once entering_game is set)

### F5 — Undocumented scope beyond the plan (thunder stone, new art, ward VAO)

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: utilities/constants.py:241-248, entities/effect.py:40, images/ui/gui_consumables.png, utilities/instance_renderer.py:106-114
- **Detail**: These were play-tested and kept, but the plan still describes the original contract:
  - **Thunder stone:**
    - radius (360,198) against the plan's (220,120);
    - launch to the ring's edge plus overshoot, not a flat knockback;
    - a flash stun for monsters in sight, and enemy projectiles repelled;
    - the ThunderWave refraction (effect 9) and a new sound, in place of SLAM_EFF and the slam sound.
  - **New icon art:** thunder and ward icons in gui_consumables.png, despite "No new art".
  - **Ward bubble:** drawn on shadowVAO / TYPE_SHADOW with a 34 px lift, not charVAO / type 1.
  - **Agreed deviations, also not written into the plan:** unlimited shop limits; no effect 10; the screen copy built in P3.
- **Fix**: Add an "Implementation addendum" to plan.md listing these deviations, so the plan stays the source of truth before archive.
- **Decision**: FIXED (Implementation addendum in plan.md)

### F6 — wander() overrides an ability in progress; summons during the cloak aren't searching

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py wander (~L712-722)
- **Detail**: `wander()` calls `set_speed_vector()` every frame, even while `is_using_ability`. A Bishop teleport-blur started just before drinking stops dead.
- **Fix**: Skip `wander()` movement while `monster_ai.is_using_ability`.
- **Decision**: FIXED (wander returns while an ability runs)

### F7 — Thunder flash doesn't wake searching monsters

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/entity_manager.py thunder_stone flash loop (~L1214)
- **Detail**: The flash wakes only `is_idle` monsters with sight of the hero. Searching monsters are stunned but keep wandering, though the flash shows the hero.
- **Fix**: Wake `is_idle or is_searching` monsters in the flash loop.
- **Decision**: FIXED (the flash wakes idle or searching monsters in sight)

### F8 — Ammo cap duplicated; bought ammo above the cap is lost

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/shop.py:8, utilities/entity_manager.py give_item_to_player
- **Detail**: `AMMO_CAP = 200` duplicates the literal in `give_item_to_player`. Buying bolts at 195 charges full price and clips the overflow.
- **Fix**: Move `AMMO_CAP` to constants.py and use it in both places.
- **Decision**: FIXED (AMMO_CAP in constants.py, used by shop.py and give_item_to_player)

### F9 — Hero's own silhouette shows over the ghost during the fade

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/player.py get_shadow_factor
- **Detail**: The cloaked hero isn't in the depth buffer. During the 0.3 s ease its shadow (factor `1 - strength`) is no longer hidden by the body and draws over the ghost.
- **Fix**: Fade the shadow faster: `max(1 - 3 * self.cloak_strength, 0)`.
- **Decision**: SKIPPED
