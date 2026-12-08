# Randomized Spawns and Loot Implementation Plan

## Overview

Roadmap slice S-02 (MS-02): on Floors 1–3, monsters and loot are placed differently on every run. Difficulty still rises floor by floor, and nothing lands in an unfair spot. A pure, seeded placement module ("spawn planner") does the rolling. A headless check script runs it over thousands of seeds to prove the placement rules hold, without opening the game.

## Current State Analysis

- All placement is hand-written coordinate lists in `entities/level/level.py` (`level_0N_items`, `level_0N_monsters`). `generate_items()` / `generate_monsters()` (`utilities/entity_manager.py:990`, `:926`) load them in `initialize_game()` (`entity_manager.py:89`), items first.
- Today's numbers:

  | Floor | Open tiles | Monsters | Randomizable loot (outside shrines) |
  | --- | --- | --- | --- |
  | F1 (26×54) | 668 | 10 Ettins | 2 flasks, 1 bolts, 10 vases |
  | F2 (46×108) | 1583 | 18 Ettins + 7 Bishops | 7 flasks, 8 bolts, 1 quiver (8,8), 33 vases |
  | F3 (38×73) | 1249 | 38 Ettins + 22 Bishops | 5 flasks, 1 quiver, 1 large + 5 small necro runes, 20 vases |
  | F4 (boss) | 760 | none (Lich summoned by cutscene) | stays fixed |

- Vases are destructible, collide, and break into 1–25 gold (`item.py:347`, `:419`). Monsters drop nothing except the Lich Eye.
- `~` water, `v` lava and `O` pits are impassable (`IMPASSABLE_TILES`, `constants.py:218`), so some open areas may not be reachable from the entrance.
- Monsters sleep until woken (`monster_ai.is_idle`). A monster near the entrance is the main fairness risk.
- `fill_map_with_monsters` (`entity_manager.py:937`) is an unused, Bishop-only uniform filler (its call is commented out).
- `utilities/constants.py` and `entities/level/level.py` do `from settings import *` but use nothing from it. `settings` opens the GL window on import. A script that puts an empty stub `settings` module in `sys.modules` first can import both headlessly (verified during planning).
- The level key is looked up by comparing layouts in two places (`entity_manager.py:929`, `:993`).

## Desired End State

- On a run, each of Floors 1–3 is rolled from a fresh seed. Monsters come in packs at random reachable spots, with counts in a per-floor range centred on today's numbers. Pickups and vases are randomized the same way, with guaranteed minimums.
- Decor, lights, puzzle items, the F2 crossbow shrine and the F3 necrolight shrine stay as authored. Floor 4 and the test map are completely unchanged.
- The console prints one line per floor with the seed and a spawn summary. Setting `spawn_planner.FORCED_SEED` reproduces a roll.
- `tools/check_spawns.py` runs headlessly over all randomized floors × many seeds. It exits non-zero if any rule is broken.

### Key Discoveries:

- Fixed blocking items (pedestals, sculptures, stalagmites) are written into the pathfinding matrix by `generate_item` (`entity_manager.py:1008`). Random placement must run after the fixed items and skip every tile that holds one.
- The start tile is the floor cell below the middle of the `EEE` entrance block (`level_painter.cell_is_starting_position`). Exit cells are `N`.
- `SECTOR_*` facings are the ints 0–7 and monster names are plain strings (`constants.py:43`, `:89`), so the planner needs no game imports.
- Shrines to keep fixed: F2 crossbow (17,58) + quivers (18,57),(18,59) + flame pedestals. F3 necrolight (16,58) + the large/small rune ring at rows 14–18, cols 56–60 + flame pedestals.

## What We're NOT Doing

- Randomizing Floor 4 (boss arena) or the test map.
- Randomizing decor, torches, flame pedestals, banners, corpses, statues, stalagmites, the ruby pedestal, or the weapon shrines.
- Monster loot drops (only the Lich Eye stays). Deferred to S-04 / S-05.
- Run seeds in the UI, or one seed for a whole run (still parked on the roadmap). Each floor gets its own seed, shown only in the console.
- Line-of-sight checks for the safe start (the straight-line radius was chosen instead).
- Elite monsters or new monster types (S-05).
- Changing vase gold amounts (still 1–25).

## Implementation Approach

A new pure module `utilities/spawn_planner.py`, in the spirit of `run_stats.py`, imports only the standard library. It gets the map, the tiles already taken and one per-floor table row, plus a `random.Random`, and returns placements. The per-floor tables live in `level.py` next to the maps. The game hook in `entity_manager` spawns the fixed items and lists first, then asks the planner and spawns the result through the existing `generate_monster` / `generate_item`. Phase 1 builds and checks the planner without touching the game. Phase 2 wires it in and moves the randomized entries out of the F1–F3 lists.

### Placement rules (planner)

- **Reachable**: flood fill (4-connected) over passable cells from the start tile. Every placement must be a reachable, floor-like cell (`" "`, `"*"`, `` "`" ``) that is not taken.
- **Safe start**: no monster within 10 tiles (straight line) of the start tile.
- **Exit**: no monster within 3 tiles of any `N` cell.
- **Packs**: pick an anchor, then place pack members (pack size from the table) on free valid cells within 2 tiles of it. Anchors are at least 6 tiles apart. If anchors run out, spacing relaxes 6 → 4 → 2. Whatever still can't be placed becomes a warning.
- **Monster cells**: none of the 4 orthogonal neighbours is wall-like (`X`, `E`, `N`), so big Ettins aren't wedged into walls. Lava and water neighbours are allowed (lava knockback stays possible).
- **Type mix**: each pack member is a Dark Bishop with the floor's `bishop_share` probability, otherwise an Ettin. Facing is a random 0–7.
- **Pickups**: count rolled per type within the table range, which is also the minimum. About half are "guarded", placed within 3 tiles of a pack anchor; the rest go anywhere valid. Pickups never share a cell with a monster or another item.
- **Vases**: clusters of 1–3 on cells with at least one orthogonal wall neighbour, never in a 1-wide corridor (not blocked both N+S or both E+W).
- **Order**: monsters → guarded pickups → other pickups → vases.

## Phase 1: Spawn planner, floor tables, headless check

### Overview

The placement logic and its tuning tables exist and are proven by a headless check. The game still loads the authored lists.

### Changes Required:

#### 1. Spawn planner module

**File**: `utilities/spawn_planner.py` (new)

**Intent**: Pure placement logic implementing the rules above, importable without opening the window, and reusable later by S-05 (elites) and S-07 (generated floors).

**Contract**:
- `FORCED_SEED = None`: when set, the game uses it instead of a fresh seed.
- `new_seed() -> int`
- `find_start_tile(layout) -> (row, col)` and `find_exit_tiles(layout) -> list`, using the same rule as `level_painter`.
- `plan_floor(layout, table, taken_tiles, rng) -> {"monsters": [((r, c), name, facing)], "items": [((r, c), name)], "anchors": [(r, c)], "warnings": [str]}`
- Rule constants at module top (`SAFE_RADIUS = 10`, `EXIT_RADIUS = 3`, `PACK_SPACING_STEPS = (6, 4, 2)`, `PACK_RADIUS = 2`, `GUARD_RADIUS = 3`, `GUARDED_SHARE = 0.5`, `VASE_CLUSTER = (1, 3)`).
- Own copy of the legend characters, with a comment pointing to `level.py`'s legend.
- Same layout + table + taken + seed → identical result (all randomness from `rng`).

#### 2. Per-floor spawn tables

**File**: `entities/level/level.py`

**Intent**: Hand-editable ranges per randomized floor, centred on today's play-tested numbers. Only floors with a row get randomized.

**Contract**: `LEVEL_SPAWN_TABLE = {LEVEL_01: {...}, LEVEL_02: {...}, LEVEL_03: {...}}`. Each row has `"monsters": (min, max)`, `"bishop_share"`, `"pack_size": (min, max)`, `"items": {name: (min, max)}`, and the `RANDOMIZED_ITEM_NAMES` set (flask, bolts, quiver, small/large necro rune, vase). Starting values:

| Floor | monsters | bishop_share | pack_size | items |
| --- | --- | --- | --- | --- |
| F1 | 8–12 | 0.0 | 1–3 | flask 1–3, bolts 0–2, vase 8–12 |
| F2 | 22–28 | 0.28 | 2–4 | flask 5–8, bolts 6–9, quiver 1–2, vase 26–36 |
| F3 | 54–66 | 0.37 | 2–5 | flask 4–6, quiver 1–2, necro large 1–2, necro small 4–7, vase 16–22 |

#### 3. Headless rule check

**File**: `tools/check_spawns.py` (new, committed)

**Intent**: Prove the rules over many rolls and give tuning stats, without the game window.

**Contract**: Stubs `sys.modules["settings"]` with an empty module, then imports `entities.level.level` and `utilities.spawn_planner`. For each floor in `LEVEL_SPAWN_TABLE` × N seeds (default 1000, argument to override), taken = every tile in that floor's `LEVEL_ITEMS_DICT` list. It asserts the following:
- every placement is reachable, floor-like, not taken, and has no duplicate cell
- monsters respect the safe radius, the exit radius and the wall-neighbour rule
- vases have a wall neighbour and are not in 1-wide corridors
- every count is within its table range
- there are no warnings
- the same seed gives an identical result

It prints per-floor stats (average counts, average packs, how often spacing relaxed) and exits 1 on any failure, printing the failing floor + seed.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/spawn_planner.py entities/level/level.py tools/check_spawns.py`
- The rule check passes: `./venv/Scripts/python.exe tools/check_spawns.py` exits 0 for F1–F3 × 1000 seeds (no game window opens).
- `utilities/spawn_planner.py` has no game imports: `grep -n "^import\|^from" utilities/spawn_planner.py` lists only standard-library modules.

#### Manual Verification:

- Reading the check's per-floor stats, the averages look sensible against today's numbers (e.g. F3 ≈ 60 monsters), and spacing relaxing isn't routine on any floor.

**Implementation Note**: After automated verification passes, pause for the user to glance at the check's stats before Phase 2.

---

## Phase 2: Wire into the game

### Overview

Floors 1–3 load with randomized monsters and loot. Shrines, decor, Floor 4 and the test map are unchanged.

### Changes Required:

#### 1. Level data split

**File**: `entities/level/level.py`

**Intent**: The F1–F3 item lists keep only fixed entries (decor, lights, shrine items). The F1–F3 monster lists become empty, since the planner now provides them. F4 and test-map lists are untouched.

**Contract**: The randomized-name entries leave `level_01_items` / `level_02_items` / `level_03_items`, except the shrine entries listed in Key Discoveries. `level_01_monsters`, `level_02_monsters` and `level_03_monsters` become `[]`. The dict shapes don't change.

#### 2. Spawn hook

**File**: `utilities/entity_manager.py`

**Intent**: After the fixed items and list monsters are generated, roll and spawn the random placements for floors that have a table row, and log the roll.

**Contract**:
- A `get_level_key()` helper replaces the duplicated layout lookup in `generate_monsters` / `generate_items`.
- A new `generate_random_spawns()` is called in `initialize_game()` right after `generate_monsters()`. If the key is in `LEVEL_SPAWN_TABLE`, it does the following:
  - seed = `spawn_planner.FORCED_SEED` or `spawn_planner.new_seed()`, with `rng = random.Random(seed)`
  - taken = every tile in `all_entity_matrix` that already holds an entity, plus the hero tile
  - calls `plan_floor`, then `generate_monster` / `generate_item` for each placement
  - prints one line: `[spawns] level_02 seed=…: 25 monsters (18 ettin, 7 dark bishop) in 8 packs; items {…}`, plus any warnings
- Remove the unused `fill_map_with_monsters` and its commented-out call.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile entities/level/level.py utilities/entity_manager.py`
- The rule check still passes with the split data: `./venv/Scripts/python.exe tools/check_spawns.py`
- `grep -n "fill_map_with_monsters" utilities/entity_manager.py` finds nothing.

#### Manual Verification:

- Two new runs on Floor 1 show different monster packs and loot (different `[spawns]` seed lines and visibly different layouts).
- On F1–F3 the area around the entrance is quiet at the start, and no monster stands at the exit.
- Monsters come in mixed groups (Ettins with Bishops on F2/F3). Fights against the walls and lava banks still happen.
- Flasks and ammo are found on every floor. Vases sit against walls in small groups and break into gold. Nothing is stuck inside walls, water, lava or pits.
- The F2 crossbow shrine and the F3 necrolight shrine look as before. Torches and decor are unchanged.
- Floor 4 (map select → Floor 4) is identical to before, including the ruby pedestal and the Lich cutscene. The test map is unchanged.
- Setting `spawn_planner.FORCED_SEED` to a printed seed and starting that floor reproduces the same layout.
- Kills and gold still count in the results screen. Floor loading takes no noticeable extra time.

---

## Testing Strategy

### Unit Tests:

- No test suite exists. `tools/check_spawns.py` is the rule check (reachability, radii, wall rules, ranges, determinism) over many seeds.

### Manual Testing Steps:

1. Start Floor 1 twice; compare the console `[spawns]` lines and the layouts.
2. Play F1 → F3, watching the entrance safety, the pack mix, loot minimums and vase placement.
3. Start Floor 4 and the test map from map select; check they are unchanged.
4. Copy a seed from the console into `FORCED_SEED`, restart that floor, and check the layout repeats.

## Performance Considerations

Planning runs once per floor load. A flood fill plus a few hundred tile picks over at most 46×108 cells is negligible next to tile creation.

## References

- Roadmap: `context/foundation/roadmap.md` (S-02)
- Pure-module precedent: `utilities/run_stats.py`, `utilities/run_state.py`
- Spawn code: `utilities/entity_manager.py:926-1014`
- Level data: `entities/level/level.py`

## Implementation Notes (added after the implementation review, 2026-12-08)

- **Table shape**: `LEVEL_SPAWN_TABLE` rows use `"monster_types": {name: weight}` instead of `"bishop_share"` (same effect, extensible for S-05 elites), and vases live under a separate `"wall_items"` key (clustered against walls) rather than in `"items"`.
- **Vase placement rule**: the 1-wide-corridor test is local, so vases can still close a passage that narrows next to them. Accepted in review (F1), since vases are breakable and the hero breaks them by walking into them.
- **Vase smashing (review follow-up F1)**: new `Item.smash(direction, distance)` breaks a vase and slides it away from the hit (knockback px × `VASE_KNOCKBACK_MULT`). Used by hero melee including the dash attack (`combat_manager.is_in_melee_arc`), projectile direct and piercing hits, AoE explosions, the fed black-hole collapse, and monsters knocked back into a vase. Walking monsters still pass through vases.
- **Extra**: removed a duplicate `from utilities import level_painter` import in `entity_manager.py`.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Spawn planner, floor tables, headless check

#### Automated

- [x] 1.1 Touched files compile — dc4877b
- [x] 1.2 The rule check passes for F1–F3 × 1000 seeds — dc4877b
- [x] 1.3 spawn_planner has no game imports — dc4877b

#### Manual

- [x] 1.4 Check stats look sensible against today's numbers — dc4877b

### Phase 2: Wire into the game

#### Automated

- [x] 2.1 Touched files compile — f9f6d4e
- [x] 2.2 The rule check still passes with the split data — f9f6d4e
- [x] 2.3 fill_map_with_monsters is removed — f9f6d4e

#### Manual

- [x] 2.4 Two Floor 1 runs differ — f9f6d4e
- [x] 2.5 Entrance quiet, exit clear — f9f6d4e
- [x] 2.6 Mixed packs; wall and lava fights still happen — f9f6d4e
- [x] 2.7 Loot minimums met; vases against walls give gold; nothing inside walls/water/lava/pits — f9f6d4e
- [x] 2.8 Shrines, torches and decor unchanged — f9f6d4e
- [x] 2.9 Floor 4 and test map unchanged — f9f6d4e
- [x] 2.10 FORCED_SEED reproduces a layout — f9f6d4e
- [x] 2.11 Score counting intact; no load slowdown — f9f6d4e
