# Tunable Run Stats Implementation Plan

## Overview

Gather the hero's and the hero weapons' gameplay numbers into one hero-owned stats object that in-run modifiers (upgrades, shop items, later curses/buffs) can change, without changing how the game plays by default. This is roadmap foundation F-01 (`context/foundation/roadmap.md`, milestone M-1 Roguelite mode); it unlocks S-03 (pick 1 of 3 upgrades per floor) and S-04 (gold shop). A K debug key toggles a hard-coded "test build" so every stat path can be felt in-game before the upgrade screen exists.

## Current State Analysis

The numbers an upgrade would want to change sit in four kinds of places:

- **Module constants in `entities/characters/player.py:25-55`**: dash (`DASH_DURATION`, `DASH_COOLDOWN`), charged shot (`CHARGE_TIME`, `PIERCE_SHOT_COST`, `PIERCE_DAMAGE_MULT`), `BLACK_HOLE_COST`, combo tables.
- **Hero attributes in `Hero.__init__` (`player.py:153-179`)**: `maxhealth` 25, `melee_damage_modifier` 2, `ranged_damage_modifier` 1, `x/y_melee_range` 75/42, `speed` 3.5.
- **Per-weapon dicts in `entities/items/item.py:17-23`**, copied onto each weapon `Item` at creation (`item.py:96-110`): `WEAPON_DAMAGE_DICT`, `WEAPON_ATTACK_SPEED_DICT`, `WEAPON_ATTACK_COOLDOWN_DICT`. These dicts also hold the monster weapons (Ettin mace, Bishop spells).
- **Black-hole tuning in `entities/projectiles/projectile.py:42-59`**: `BLACK_HOLE_DURATION`, `BLACK_HOLE_RADIUS`, etc.
- **Scattered**: flask heal `hero.maxhealth//4` (`utilities/entity_manager.py:1101`), move speed read in `main.py:124`, resurrect refills to `maxhealth` (`main.py:235`).

Lifetime: `entity_manager.create_new_player()` (`entity_manager.py:85`) builds a fresh `Hero` only on a new game; between floors the same hero (weapons, ammo, gold) carries over. Anything stored on the hero is therefore per-run state for free.

Damage today is integer: hero damage = weapon damage + modifier (`combat_manager.py:11, 59, 85`); the stun bonus (`collision_manager.py:153`) and the recovery bonus (`entities/characters/monster.py:773`) apply `int(round(damage * 1.5))`; area damage uses `self.damage//2` (`projectile.py:484, 488`).

## Desired End State

- A hero-owned stats object holds a base value for each of the stats listed below plus a list of modifiers, each tagged with a source. Resolved value = (base + sum of flat) × (1 + sum of percent), then clamped/rounded by the stat's kind.
- Every listed stat is read through that object (directly or via attributes it keeps in sync); with no modifiers active the game plays exactly as before, except the documented fractional-damage change below.
- Weapon stats are keyed by weapon name on the hero, so a modifier for a weapon the player doesn't own yet takes effect when it is picked up.
- Raising max HP fully heals the hero; lowering it clamps current HP.
- Monster stats and monster weapons are untouched.
- Pressing K toggles a "test build" (source `debug:test-build`) touching hero, weapon and alt-attack stats, and prints the change to the console; pressing K again removes it.

### Stat list (≈23)

| Group | Stat key | Base (today's value) | Kind |
| --- | --- | --- | --- |
| Hero | `max_health` | 25 | number, min 1 |
| Hero | `move_speed` | 3.5 | number, min 0.5 |
| Hero | `melee_damage_bonus` | 2 | number |
| Hero | `ranged_damage_bonus` | 1 | number |
| Hero | `melee_reach` | 1.0 (× 75/42 range) | number, min 0.25 |
| Hero | `flask_heal` | 0.25 (fraction of max HP, result floored) | number, min 0 |
| Weapon (sword, crossbow, necrolight) | `damage` | `WEAPON_DAMAGE_DICT` | number, min 0 |
| Weapon | `attack_speed` | `WEAPON_ATTACK_SPEED_DICT` | number, min 0.1 |
| Weapon | `cooldown` | `WEAPON_ATTACK_COOLDOWN_DICT` | seconds, min 0 |
| Sword alt | `dash_cooldown` | 0.6 | seconds, min 0.1 |
| Sword alt | `dash_duration` | 0.18 | seconds, min 0.05 |
| Crossbow alt | `charge_time` | 0.6 | seconds, min 0.05 |
| Crossbow alt | `pierce_cost` | 3 | whole number, min 1 |
| Crossbow alt | `pierce_damage_mult` | 3 | number, min 0 |
| Necrolight alt | `black_hole_cost` | 3 | whole number, min 1 |
| Necrolight alt | `black_hole_duration` | 4.0 | seconds, min 0.5 |
| Necrolight alt | `black_hole_radius` | 550 | ground px, min 50 |

(The exact minimums are implementer guidance; they exist so a large negative modifier can't produce a zero/negative divisor or a free alt attack.)

### Key Discoveries:

- The hero is recreated only on a new game (`utilities/entity_manager.py:85`): per-run reset needs no extra code.
- `Item.make_ready` and `increment_item_cooldown_timer` re-read `WEAPON_CHAINFIRE_DICT` directly (`entities/items/item.py:432, 440`); chainfire is not in scope, so these stay as they are.
- `Item.increment_item_cooldown_timer` compares against `self.use_cooldown_limit` (`item.py:423-429`); keeping that attribute in sync on owned hero weapons avoids touching the timer code.
- `GuiPlayerHealth.update` reads `hero.health`/`hero.maxhealth` every frame (`gui/gui_player_health.py:26-28`): a changing max HP shows up without HUD work, as long as `hero.maxhealth` stays the resolved value.
- `utilities/` is a namespace package with no `__init__.py`; a new module that imports nothing game-related can be imported headlessly (no window opens), which makes its rules checkable from a one-off script.
- Debug keys follow a pattern in `main.py:261-268` / `main.py:277-286`: a key in `check_keyboard_events` calls a small function that prints `[debug] ...`.

## What We're NOT Doing

- No upgrade screen, upgrade list or shop (S-03, S-04).
- No monster stats, no monster weapons, no elite modifiers (S-05 handles its own).
- Not routing combo step tables, lunge, knockback, black-hole feed/pull/ease/growth constants, chainfire, ammo per pickup or the ammo cap (200). They stay module constants.
- No save/load of stats; they live and die with the run's hero.
- No HUD display of stats or modifiers; the debug toggle reports in the console only.
- Not changing monster damage to the hero (monster weapons, monster area damage stay integer with `//`).
- Not touching the puzzle-use range (`entity_manager.py:1086` keeps using the base melee range).

## Implementation Approach

A small pure-logic module defines the stats object (base table in, modifiers with sources, resolve/clamp rules, a change callback). It imports nothing from the game, so its rules can be checked by a headless script. The hero builds it in `__init__` from the existing constants (so base values are identical by construction) and owns it.

Two read styles, chosen per call site to keep the diff small:
- **Synced attributes** for values already read as hero/item attributes in many places (`hero.maxhealth`, `hero.speed`, `hero.melee_range`, `hero.melee_damage_modifier`, `hero.ranged_damage_modifier`, and owned hero weapons' `damage`/`attack_speed`/`use_cooldown_limit`). Whenever the modifier list changes, and whenever a hero weapon is picked up, the hero re-applies resolved values to these attributes.
- **Direct reads** of the stats object at the use site for values currently read as module constants inside functions (dash, charge, pierce, black hole, flask).

Module constants stay where they are as the *default/base values*; only their gameplay reads move.

## Critical Implementation Details

- **Sync on every change path**: synced attributes are only correct if the re-apply runs after every add/remove of a modifier *and* when `give_item_to_player` stores a new hero weapon in `hero.weapons` (`entity_manager.py:1045-1046`). Missing the pickup path is exactly the "upgrade before you own the crossbow" case.
- **Max HP order of operations**: compute the old resolved max, apply the change, compute the new max; if it rose, set health to the new max (full heal); if it fell, clamp health to it. Do this only for a living hero, so the toggle can't resurrect a dead one.
- **Fractions vs. monster paths**: the stun bonus and recovery bonus only ever multiply hero damage, so dropping their `int(round(...))` affects the hero only. Area damage (`projectile.py:484-488`) is shared with monster red orbs: keep `//2` for monster-launched projectiles and use true division only for hero-launched ones. Consequence (accepted): a 3-damage crossbow bolt into a stunned or recovering monster deals 4.5 instead of 4.

## Phase 1: Stats core, hero stats and the debug toggle

### Overview

Create the stats object and its rules, give the hero one built from today's values, route the six hero-level stats through it, and add the K toggle with hero-level test modifiers.

### Changes Required:

#### 1. Stats object

**File**: `utilities/run_stats.py` (new)

**Intent**: Pure-logic container for base values and source-tagged modifiers, with the agreed stacking and clamping rules, so S-03/S-04 only ever call add/remove.

**Contract**: Constructed from a base table: hero-level stats by key, weapon stats by (weapon name, key). Operations: get a resolved hero stat; get a resolved weapon stat; add a modifier (source, stat key, optional weapon name, flat and/or percent); remove every modifier of a source; list the active modifiers. Resolution = (base + Σflat) × (1 + Σpercent), then per-stat clamp to a minimum and rounding to an integer for whole-number stats. A single change callback fires after any add/remove. Imports nothing from the game (no `settings`, no `constants`); weapon names are plain string keys.

#### 2. Hero owns the stats

**File**: `entities/characters/player.py`

**Intent**: Build the stats object in `Hero.__init__` from the existing constants/attribute values and `item.py`'s weapon dicts (hero weapons only), and keep the hero-level attributes in sync with it.

**Contract**: New `hero.stats`. A hero method re-applies resolved values to `maxhealth`, `speed`, `melee_damage_modifier`, `ranged_damage_modifier` and `melee_range` (base 75/42 × `melee_reach`); it is the stats object's change callback and implements the max-HP rule (rise → full heal, fall → clamp, dead hero untouched). Initial values equal today's.

#### 3. Flask heal

**File**: `utilities/entity_manager.py`

**Intent**: Heal by the `flask_heal` fraction of max HP instead of the hard-coded quarter.

**Contract**: `apply_consumable_effect` for the quartz flask heals `floor(maxhealth × flask_heal)`, capped at `maxhealth`: 6 HP at defaults, as today.

#### 4. Debug test-build toggle

**File**: `main.py`

**Intent**: K toggles a hard-coded set of modifiers under source `debug:test-build` and prints `[debug] test build ON/OFF` plus the affected stats' resolved values, following the L/H/I debug-key pattern.

**Contract**: New key branch in `check_keyboard_events` and a small toggle function. Phase 1's set: `max_health` +20 flat, `move_speed` +40%, `melee_reach` +50%. Phases 2-3 extend this same set. The toggle state resets with a new game (fresh hero, no modifiers).

### Success Criteria:

#### Automated Verification:

- All touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/run_stats.py entities/characters/player.py utilities/entity_manager.py main.py`
- A headless one-off script (not committed) importing only `utilities.run_stats` confirms: two +50% modifiers on base 4 resolve to 8.0; a flat +1 and +50% on base 4 resolve to 7.5; removing a source restores the base; a whole-number stat with base 3 and −40% resolves to 2, and with −90% to the minimum 1; the change callback fires once per add/remove

#### Manual Verification:

- Without pressing K, a new game plays exactly as before: same HP bar, walk speed, sword reach, flask heals 6
- K ON: health bar jumps to full at 45 max; walking is clearly faster; sword hits from noticeably further. Console prints the test-build values
- K OFF: max HP back to 25 with health clamped; speed and reach back to normal
- K ON then advance to the next level: modifiers persist; start a new game from the menu: modifiers are gone
- K while dead (before P): does not revive the hero

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Hero weapon stats

### Overview

Damage, attack speed and cooldown of the sword, crossbow and necrolight come from the hero's stats (keyed by weapon name); monster weapons keep their item values; hero damage keeps fractions.

### Changes Required:

#### 1. Sync owned hero weapons

**File**: `entities/characters/player.py`, `utilities/entity_manager.py`

**Intent**: The hero's re-apply also writes resolved `damage`, `attack_speed` and `use_cooldown_limit` onto each owned hero weapon item; picking up a hero weapon triggers a re-apply so pre-pickup modifiers take effect.

**Contract**: Re-apply covers `hero.weapons[name]` for every non-empty hero weapon slot. `give_item_to_player` calls it after storing a new weapon (`entity_manager.py:1045-1046`). Monster weapon items are never written. Attack-speed reads in `character_melee_attack_animation` / `character_ranged_attack_animation` (`player.py:421, 464`) and cooldown in `Item.increment_item_cooldown_timer` stay unchanged because they read the synced attributes.

#### 2. Keep hero damage fractional

**File**: `utilities/collision_manager.py`, `entities/characters/monster.py`, `entities/projectiles/projectile.py`

**Intent**: Stop discarding the fractional part of hero damage.

**Contract**: The stun bonus (`collision_manager.py:153`) and the recovery bonus (`monster.py:773`) multiply without `int(round(...))`. In `deal_aoe_damage` (`projectile.py:482-488`), hero-launched projectiles deal `damage / 2`; monster-launched projectiles keep `damage // 2`, both to the hero and to other characters.

#### 3. Extend the test build

**File**: `main.py`

**Intent**: Make the weapon path obvious when K is on.

**Contract**: Add to the `debug:test-build` set: crossbow `damage` +100%, necrolight `cooldown` −50%, sword `attack_speed` +30%. The console print includes them.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile entities/characters/player.py utilities/entity_manager.py utilities/collision_manager.py entities/characters/monster.py entities/projectiles/projectile.py main.py`

#### Manual Verification:

- Without K: sword, crossbow and necrolight feel as before (kill counts per enemy unchanged except the documented 4 → 4.5 stun/recovery bolt case)
- Ettins and Bishops hit as hard and as often as before
- K ON: Ettins die in about half the crossbow bolts; necrolight fires visibly faster; sword swings faster
- K ON before picking up the crossbow (start a new game, press K, then find the crossbow): the doubled damage applies once it is picked up
- K OFF: all three weapons back to normal

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Alt-attack stats

### Overview

Dash, charged shot and black hole read their key numbers from the hero's stats.

### Changes Required:

#### 1. Sword dash

**File**: `entities/characters/player.py`

**Intent**: Dash cooldown and duration come from `dash_cooldown` / `dash_duration`.

**Contract**: All gameplay reads of `DASH_COOLDOWN` and `DASH_DURATION` in `Hero` (`can_dash`, `start_dash` incl. the iframe timer, `update_dash`, `reset_dash`, the `__init__` cooldown-ready value) use the resolved stats. `DASH_SPEED`, `IFRAME_EXTRA` and the dash-attack grace stay constants.

#### 2. Crossbow charged shot

**File**: `entities/characters/player.py`

**Intent**: Charge time, ammo cost and damage multiplier come from `charge_time`, `pierce_cost`, `pierce_damage_mult`.

**Contract**: `start_charge`, `update_charge` (incl. the glow ratio) and `release_charge` use the resolved stats.

#### 3. Necrolight black hole

**File**: `entities/characters/player.py`, `entities/projectiles/projectile.py`

**Intent**: Ammo cost, lifetime and pull radius come from `black_hole_cost`, `black_hole_duration`, `black_hole_radius`.

**Contract**: `fire_black_hole` uses the resolved cost. The black-hole projectile reads duration and radius from `entity_manager.hero.stats` wherever `BLACK_HOLE_DURATION` / `BLACK_HOLE_RADIUS` are used (`update_black_hole` incl. the collapse-timing grow term, `pull_monsters_into_black_hole`). The other `BLACK_HOLE_*` constants stay.

#### 4. Extend the test build

**File**: `main.py`

**Intent**: Make each alt path obvious when K is on.

**Contract**: Add to the `debug:test-build` set: `dash_cooldown` −60%, `charge_time` −50%, `pierce_cost` −1 flat, `black_hole_duration` +50%, `black_hole_radius` +30%.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile entities/characters/player.py entities/projectiles/projectile.py main.py`
- No gameplay reads of the moved constants remain outside their definitions and the base table: a search for `DASH_COOLDOWN`, `DASH_DURATION`, `CHARGE_TIME`, `PIERCE_SHOT_COST`, `PIERCE_DAMAGE_MULT`, `BLACK_HOLE_COST`, `BLACK_HOLE_DURATION`, `BLACK_HOLE_RADIUS` only finds definitions and the stats base-table construction

#### Manual Verification:

- Without K: dash, charged shot and black hole feel exactly as before (dash rhythm, charge glow timing, 3-bolt cost, hole lifetime and reach)
- K ON: dashes chain much faster; the charge glow fills in about half the time and the shot costs 2 bolts; the black hole lasts noticeably longer and pulls from further away
- K OFF mid-black-hole: the hole still collapses normally (no stuck monsters)
- Full regression: play a level with all three weapons, K off: nothing feels different from before this change

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

- No test suite exists. The stats rules are checked once per Phase 1 with a headless one-off script importing only `utilities.run_stats` (additive percent, flat-before-percent, source removal, whole-number rounding and minimum, callback count).

### Integration Tests:

- None automated; the game opens a window on import and the user does all play-testing.

### Manual Testing Steps:

1. New game, play part of level 1 without K: compare against memory of current feel (HP, speed, reach, each weapon, each alt).
2. Press K: check each phase's "K ON" expectations; read the console values.
3. Press K again: everything returns to normal; HP clamps to 25.
4. K on, go to the next level: still on. New game: off.
5. New game, K on before picking up the crossbow: its doubled damage applies once picked up.

## Performance Considerations

Stat resolution walks a short modifier list; synced attributes keep per-frame paths (movement, attack animation, cooldown timers) reading plain attributes. Direct reads in the dash/charge/black-hole update paths are a few dict lookups per frame: negligible. If S-03 ever stacks hundreds of modifiers, cache resolved values per change.

## Migration Notes

None: no saved data. Old constants remain as the base values, so reverting is a matter of pointing reads back at them.

## References

- Roadmap: `context/foundation/roadmap.md` (F-01 tunable-run-stats; unlocks S-03, S-04)
- Hero constants and attributes: `entities/characters/player.py:25-55`, `:153-179`
- Weapon dicts: `entities/items/item.py:17-23`, copied at `:96-110`
- Black-hole constants: `entities/projectiles/projectile.py:42-59`
- Pickup: `utilities/entity_manager.py:1037-1062`; flask: `:1100-1103`; player creation: `:85`
- Fraction sites: `utilities/collision_manager.py:153`, `entities/characters/monster.py:773`, `entities/projectiles/projectile.py:482-488`
- Debug key pattern: `main.py:249-286`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Stats core, hero stats and the debug toggle

#### Automated

- [x] 1.1 All touched files compile — 5f50fe5
- [x] 1.2 Headless stats-rules check passes — 5f50fe5

#### Manual

- [x] 1.3 Without K, a new game plays exactly as before — 5f50fe5
- [x] 1.4 K ON: full heal to 45 max, faster walk, longer sword reach; console prints values — 5f50fe5
- [x] 1.5 K OFF: max HP back to 25 with clamp; speed and reach normal — 5f50fe5
- [x] 1.6 Modifiers persist to the next level and reset on a new game — 5f50fe5
- [x] 1.7 K while dead does not revive the hero — 5f50fe5

### Phase 2: Hero weapon stats

#### Automated

- [x] 2.1 Touched files compile — ce25360

#### Manual

- [x] 2.2 Without K, all three weapons feel as before (except the documented 4 → 4.5 case) — ce25360
- [x] 2.3 Monsters hit as hard and as often as before — ce25360
- [x] 2.4 K ON: crossbow double damage, faster necrolight, faster sword — ce25360
- [x] 2.5 K ON before picking up the crossbow applies on pickup — ce25360
- [x] 2.6 K OFF: weapons back to normal — ce25360

### Phase 3: Alt-attack stats

#### Automated

- [x] 3.1 Touched files compile — 51388b6
- [x] 3.2 No gameplay reads of the moved constants remain — 51388b6

#### Manual

- [x] 3.3 Without K, dash, charged shot and black hole feel as before — 51388b6
- [x] 3.4 K ON: faster dashes, half charge time at 2 bolts, longer and wider black hole — 51388b6
- [x] 3.5 K OFF mid-black-hole: hole collapses normally — 51388b6
- [x] 3.6 Full regression with all three weapons, K off — 51388b6
