# Room Prefab Floors Implementation Plan

## Overview

Roadmap S-07 (MS-08): a run becomes six floors. Floors 1-5 are generated from hand-made ASCII room pieces and floor 6 is the
handmade boss floor. A pure, seeded generator places pieces on a coarse grid and joins them with short 3-wide corridors. A
"current floor" object feeds generated and handmade floors into the existing spawn, arena and drawing code. Levels 1-3 stay as
unranked legacy maps in the start-map menu.

## Current State Analysis

- **Floors are picked by index and identified by comparing maps.** `level_painter.levels[run_state.floor_index]`
  (`main.py:715`, `main.py:736`), `entity_manager.get_level_key()` (`utilities/entity_manager.py:968`), the boss check
  (`main.py:787`) and the ambient sound (`sounds/sound_player.py:400`). A generated map has no key and no index.
- **Everything after that only needs a layout, item list, spawn table and arena list.** `paint_level`, the spawn planner, the
  arena manager, pathfinding, lava lights and the far proximity window read `level_painter.level_layout` at any size.
- **`spawn_planner.plan_floor` and `arenas.py` are pure** and were written to be reused here. Arenas are
  `LEVEL_ARENAS`-shaped data: a seed cell, a reward cell and straight gates.
- **The sprite picker can crash the level load.** `Tile.get_tile_image` can return `None` for shapes it has no rule for, and
  `pygame.transform.scale(None)` then raises (`entities/level/tile.py`, `Tile.__init__`).
- **The start menu** lists `run_state.START_MAPS` (floor indices 0-3 and the test map); only start 0 is ranked.
- **The elite curve** reaches T8-T9 on floor 5 (`utilities/elites.py:116-128`), and with one champion per floor nearly every
  other elite there would be lowered to T6.

### Headless experiments made while planning

The real sprite picker was run without a window (SDL dummy driver, stubbed `settings`, renderer and managers):

| Geometry | Maps with a missing sprite |
| --- | --- |
| The five handmade maps | 0 of 5 |
| Random rooms, wall and floor only, any wall thickness | 0 of 1800 |
| Free-standing liquid, at least 1 tile from every wall | 0 of 1200 |
| Liquid rectangles dropped over walls | 25 of 300 (water), 155 of 300 (lava) |
| Prototype floors: pieces on a grid, 3-wide corridors, pieces cut from the handmade levels | 0 of 75, all connected |

- Joints made of wall and floor are safe. Only liquid against wall corners is risky, and that is fixed inside a piece.
- The prototype floors were large (typically 76 x 132 tiles for 8 rooms), so grid spacing and piece choice must keep floors compact.
- The picker takes 0.15-0.28 s per floor headless; 40 pathfinding grids on a 88 x 131 floor take 0.6 s.

## Desired End State

Starting "Floor 1" plays five different generated floors and then the boss. Each floor has an entrance, a main path to the
exit, 1-3 side rooms and sometimes a loop. The crossbow lies on floor 2 and the Necrolight on floor 4 in an arena, both in
rooms the hero must cross. Floors 2, 3 and 5 have an arena about 60% of the time. The number of generated floors is one
constant. The menu also offers the boss floor, old levels 1-3 and the test map as unranked practice. A printed seed reproduces
a floor's layout, monsters and loot.

### Key Discoveries:

- `find_start_tile` / `set_player_tile_index` need a full `EEE` block with floor below; the exit triggers on the middle tile of
  a two-row `NNN` block, entered from the south (`tile.py`, `get_level_exit_hidden_image`). Both therefore sit in a north wall.
- Handmade maps never have walls thinner than 2 tiles, and keep 3 wall rows above and 2 below.
- A wall torch lies on the floor cell below a wall and is drawn half a tile up (`entities/items/item.py`, `get_map_pos`), so a
  torch under an opened doorway would float.
- `arenas.validate` already rejects leaks, bad gates, rooms that are too small and an uncovered exit, on any layout.
- Today's shrine fight (`wave_bonus` 3, `wave_mult` 3) depends on the pack size (2, 5); floor 4 keeps that pack size.

## What We're NOT Doing

- No monster HP or damage scaling with depth, and no retuning of monster or elite stats: that is the change `monster-balancing`.
- No minimap or exit marker, no shared or typed-in run seeds, no new art, tiles or monsters.
- No change to the boss floor, the old levels' maps, the upgrade cards, the shop or the score formula.
- No deletion of the old levels; that follows once the generated floors have proven themselves.
- No clearing of `scores.json`: best runs from four-floor runs stay in the table next to six-floor runs.
- No menu entries for generated floors 2-5 (the skip-floor debug key reaches them).
- No fix of the sprite picker's missing liquid shapes; pieces avoid them and a guard prevents the crash.

## Implementation Approach

- **Pieces are data** in a new `entities/level/pieces.py`; **the generator is pure** in `utilities/floor_generator.py` (standard
  library, `spawn_planner` helpers and the piece data).
- **`utilities/floors.py` builds a `Floor`** for any position in a run, generated or handmade. `run_state` owns the sequence of
  floors as plain strings, so it stays free of game imports.
- **Safety is proven by a script, not by play-testing:** `tools/check_floors.py` checks every piece and thousands of floors with
  the game's own planner, arena rules and sprite picker.

### Generation rules

| Rule | Value |
| --- | --- |
| Generated floors | `run_state.GENERATED_FLOORS = 5` (at least 4, so that the Necrolight has its floor), then the boss floor |
| Rooms per floor | 5, 6, 7, 8, 9 (floor 5 and deeper: 9) |
| Side rooms | 1 on floor 1, 1-2 on floors 2-3, 2-3 from floor 4; the rest is the main path |
| Loops | 0-1 extra corridor per floor, never one that bypasses a weapon room |
| Weapon floors | crossbow 2, Necrolight 4 |
| Arena | floor 1 none; the Necrolight room always is one; other floors from 2 on: 60% |
| Repeats | a piece, mirrored or not, appears at most once per floor; floors don't know about each other, so a floor follows from its depth and seed alone |
| Mirroring | 50%, left to right only |
| Lava | pieces with lava from floor 3 |

### Spawn table for generated floors

| Floor | Monsters | Ettin / Bishop | Pack size | Flask | Bolts | Quiver | Large rune | Small rune | Vases |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | 8-12 | 100 / 0 | 1-3 | 1-3 | 0-2 | - | - | - | 8-12 |
| 2 | 22-28 | 72 / 28 | 2-4 | 5-8 | 6-9 | 1-2 | - | - | 18-26 |
| 3 | 41-49 | 68 / 32 | 2-4 | 4-6 | 5-8 | 1-2 | - | - | 18-26 |
| 4 | 54-66 | 63 / 37 | 2-5 | 4-6 | 2-4 | 1-2 | 1-2 | 4-7 | 16-22 |
| 5 | 68-82 | 60 / 40 | 2-5 | 5-7 | 2-4 | 1-2 | 1-2 | 6-9 | 16-22 |

Deeper floors reuse the last row.

## Critical Implementation Details

- **Ordering:** `level_painter.current_floor` and `level_layout` must both be set before `entity_manager.initialize_game()`,
  which builds the matrices from the layout.
- **Seeds:** the generator and the planner each get their own `random.Random` derived from the one floor seed (the planner keeps
  `random.Random(seed)`, as today). Otherwise any change to the generator's draws also reshuffles the monsters of the old levels.
- **Weapon rooms and loops:** "on the main path" isn't enough once loops exist. The rule is: with the weapon room removed, the
  exit can't be reached from the start. The generator refuses a loop that breaks it, and the check proves it by flood fill.

## Phase 1: Current floor object

### Overview

One object describes the floor being played. Runs play exactly as before.

### Changes Required:

#### 1. Floor

**File**: `utilities/floors.py` (new)

**Intent**: Bundle everything the game needs to know about a floor, so nothing identifies a floor by its map again.

**Contract**: `Floor` with `key` (for prints), `layout`, `items`, `monsters` (same tuples as the `LEVEL_*_DICT` lists),
`spawn_table` (or None), `arenas` (list), `music` (track index), `is_boss_floor`, `seed` (None until rolled). `handmade_floor(key)`
builds one from the dicts in `level.py`, and maps `run_state.TEST_MAP` ("test") to `level.TEST_MAP` ("test_map"). Headless: imports only `level`, `constants` and pure utilities.

#### 2. Use it

**Files**: `utilities/level_painter.py`, `main.py`, `utilities/entity_manager.py`, `sounds/sound_player.py`

**Intent**: Read the floor from `level_painter.current_floor` in place of the index and map comparisons.

**Contract**:
- `level_painter.set_floor(floor)` sets `current_floor` and `level_layout`; `level_layout` stays, since many modules read it. The
  `levels` list is removed.
- `entity_manager`: `get_level_key` is removed; `generate_items`, `generate_monsters` and `generate_random_spawns` read the floor.
- `main.py`: new game, next level and the boss cutscene check (`is_boss_floor`) use the floor.
- Ambient sound: lava sounds on a floor with lava and no water, water sounds without lava, and either at random when it has both.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile utilities/floors.py utilities/level_painter.py utilities/entity_manager.py main.py sounds/sound_player.py`
- The existing `tools/check_*.py` scripts pass
- grep: no `level_painter.levels` or `get_level_key` left

#### Manual Verification:

- Levels 1-4 and the test map start, play and change floors as before
- Music is right on every floor, and the boss cutscene still starts

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation
from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Pieces and generator

### Overview

The piece format, a starter set, the assembler and the headless check. Nothing changes in the game except the crash guard.

### Changes Required:

#### 1. Piece format and starter set

**File**: `entities/level/pieces.py` (new)

**Intent**: Rooms that are easy to read and edit as ASCII, with their decor drawn in place.

**Contract**: `PIECES`, a list of dicts: `name`, `role` (`entrance`, `exit`, `room`, `weapon`), `rows`, and optionally
`min_depth`, `weapons` (which weapons the room may hold) and `arena` (`waves`, `wave_bonus`, `wave_mult`). Rows use the level legend plus:

| Marker | Meaning |
| --- | --- |
| `D` | a possible doorway: a run of exactly 3 on the outermost ring; a wall unless the generator opens it |
| `W` | the weapon cell |
| `R` | the arena's seed and reward cell (a weapon arena without `R` uses `W`) |
| `t` | wall torch (floor cell below a wall) |
| `b` | banner (any floor cell; it lies on the ground) |
| `p` `u` `s` `S` | flame pedestal, sculpture, small and large stalagmite |
| `c` `C` | corpse 1, corpse 2 |
| `q` `m` `M` | quiver, small rune, large rune |

Every marker except `D` becomes floor plus an item.

Authoring rules, all checked by the script:
- rows of equal length, and a wall border 2 tiles thick on all sides;
- `EEE` / `NNN` blocks two rows high in the north wall, only in their own roles; the cell below the middle `E` is plain floor, not a crack;
- at least 3 floor cells in a row inward from every doorway, and no liquid or pit within 3 tiles of it;
- no torch in a doorway's columns right below it;
- all doorways reach each other with solid decor counted as blocked;
- ordinary rooms have a doorway on all four sides, entrances and exits on the south, east and west, weapon rooms on at least three.

Starter set, 13 pieces: 2 entrances, 2 exits, 7 ordinary rooms (one from level 1's pools), the level 2 crossbow lake and the level 3
shrine (no arena data yet). All 7 ordinary rooms are allowed from floor 3 on: floor 5 has 9 rooms and no repeats, so it needs all of them.

#### 2. Generator

**File**: `utilities/floor_generator.py` (new)

**Intent**: Turn a depth and an rng into a connected floor, following the generation rules above.

**Contract**: `generate(depth, weapon, rng) -> GeneratedFloor` (`weapon`: the floor's weapon or None) with `layout` (list of strings), `items`, `arenas`
(empty until Phase 4), `rooms` (piece name, mirrored, grid cell, offset, main path or side) and `attempts`. The steps:
1. Walk the main path on a grid of at most 3 rows x 4 columns, then add side rooms and an allowed loop. The entrance and the
   exit each have exactly one connection.
2. Give each cell a piece that has doorways on the sides it needs; weapon rooms go on inner cells of the main path.
3. Size every grid row and column to its largest piece, with a 3-tile gap. Shift pieces inside their cells so that facing
   doorways line up where possible, which avoids needless bends.
4. Carve 3-wide corridors, straight or with one bend section inside the gap. Hang a torch under a corridor's north wall about every 8 tiles.
5. Crop to the used area, then add a wall margin of 3 rows above and 2 tiles on the other sides.

A failed draw retries with the same rng. After 200 attempts it raises an error that names the depth and seed; the check must
never see more than 50 attempts.

#### 3. Headless check

**Files**: `tools/check_floors.py` (new), `tools/tile_probe.py` (new)

**Intent**: Prove that every piece and floor is playable and drawable before anyone starts the game.

**Contract**: `tile_probe` runs the real `Tile.get_tile_image` for all three layers without a window (SDL dummy driver, stubbed
settings, renderer and managers) and returns the cells with no sprite or a blank liquid. `check_floors.py [seeds, default 1000]`
exits 1 on the first broken rule and prints depth and seed:
- pieces: the authoring rules, and the probe on each piece, mirrored and not, with each doorway alone and all of them open;
- floors at depths 1-5: same seed gives the same floor; all floor cells reachable (solid decor blocked); one start and one exit
  block; no repeated piece; room and side-room counts; lava depth; weapons present; no bypass of a weapon room; size at most
  90 x 150 and larger than the far proximity window;
- the probe on 100 floors per depth (`--probe N` changes it);
- averages for size, floor tiles, rooms and attempts.

`--show DEPTH SEED` prints one floor as ASCII with its room list.

#### 4. Crash guard

**File**: `entities/level/tile.py`

**Intent**: An unknown wall shape must never end a run.

**Contract**: in `Tile.__init__`, a `None` image becomes `blank` (texture index `[4,17]`) and prints one warning with the tile,
layer and floor key.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile` on the new and changed files
- `./venv/Scripts/python.exe tools/check_floors.py` passes
- The script fails when a piece is deliberately broken (built-in bad-data cases, as in `check_arenas.py`)
- The other `tools/check_*.py` scripts still pass

#### Manual Verification:

- A few `--show` floors look like sensible places: compact, with a readable route and no pointless corridors
- The old levels still load and look the same

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation
from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: The six-floor run

### Overview

A ranked run plays five generated floors and the boss. The menu offers the practice starts. Monsters share their pathfinding grids.

### Changes Required:

#### 1. Run sequence

**File**: `utilities/run_state.py`

**Intent**: The run knows its list of floors, whatever the start.

**Contract**:
- `GENERATED_FLOORS = 5`; an assert next to it rejects anything below 4. Floor kinds are plain strings: `GENERATED`, `level_01` to `level_04`, and the test map.
- `START_MAPS`: Floor 1 (still saved as `0`), the boss floor, old levels 1-3, the test map.
- Sequences: Floor 1 = all generated floors, then `level_04`. Old level N = the old levels from N on, then `level_04`. Boss = `level_04`.
  Test map = the test map, then the same floors as Floor 1 (unranked).
- `current_kind()`, `has_next_floor()`. `floor_index` stays the 0-based depth: an old level keeps its old depth (old level 2 is
  depth 2), and a boss practice run starts at depth `GENERATED_FLOORS + 1`.
- `floor_label()`: "Floor N", "Old level N", "Boss floor" or "Test map".
- `debug_skipped`: set by the skip key. `is_ranked()` is true only for a Floor 1 start that never skipped a floor.

#### 2. Building floors

**Files**: `utilities/floors.py`, `entities/level/level.py`, `main.py`, `utilities/entity_manager.py`

**Intent**: One call gives the floor for the run's current position; the seed covers both layout and spawns.

**Contract**:
- `floors.build_floor()` returns the handmade or the generated floor for `run_state.current_kind()` and depth. It rolls the seed
  (`spawn_planner.FORCED_SEED` wins) and prints `[floor]` with depth, seed, size and room names.
- `generate_random_spawns` uses `floor.seed` if set and rolls one otherwise.
- `level.py` gets `GENERATED_SPAWN_TABLE` (the table above, one row per floor) and `WEAPON_FLOORS = {EMERALD_CROSSBOW: 2, NECROLIGHT: 4}`.
- Music on generated floors: tracks 0, 1, 2 in turn; track 3 stays with the boss floor.

#### 3. Elite curve

**Files**: `utilities/elites.py`, `utilities/spawn_planner.py`, `utilities/arenas.py`, `tools/check_elites.py`, `tools/check_spawns.py`, `tools/check_arenas.py`

**Intent**: Spread the tiers over five floors, and let floor 5 show its T7-T9 elites.

**Contract**: `floor_tier_range`: (1,2), (2,3), (3,5), (4,7), (6,9) for depths 1-5 and (6,9) deeper. `floor_elite_chance` is unchanged.
`MAX_CHAMPIONS_PER_FLOOR` becomes `floor_max_champions(depth)`: 1 on depths 1-4, 3 from depth 5 on (with one, about 10 of floor 5's 11
elites would be lowered to T6). The cap still covers packs and arena waves together. The planner, the arena waves and the checks use
the function, and the expected values in the checks follow. The old levels share the curve.

#### 4. Start menu

**File**: `utilities/menu.py`

**Intent**: Six start buttons that fit above the hint line.

**Contract**: `MAP_LABELS` for the new starts (Floor 1, Boss floor, Old level 1-3, Test map). The button spacing shrinks so the
last one clears the hint at y 620.

#### 5. Skip-floor debug key

**File**: `main.py`

**Intent**: Reach deeper generated floors quickly, with the cards and gold a real run would give.

**Contract**: `N` goes through the normal floor exit (fade, card, shop, next floor), prints to the console and marks the run as
skipped. It does nothing when the hero is dead, during a cutscene or without a next floor.

#### 6. Check

**File**: `tools/check_floors.py`

**Intent**: Cover spawns and other run lengths.

**Contract**: for depths 1-5, run `plan_floor` on the generated floors with the new table: no warnings, and the rules of
`check_spawns.py` (its `check_roll` is reused). Repeat the weapon and connection rules for `GENERATED_FLOORS` from 4 to 8; each weapon
must appear exactly once per run.

#### 7. Shared pathfinding grids

**Files**: `utilities/pathfinder.py`, `utilities/arena_manager.py`, `utilities/level_painter.py`, `tools/check_pathfinder.py` (new)

**Intent**: Today every monster copies the whole map into its own grid: about 10 ms per monster on the largest floors, twice for a monster's
summon (`get_new_monster` builds a throwaway one). Identical copies aren't needed.

**Contract**:
- One grid for walkers and one for flyers per floor, used by every `Pathfinder`. Each is built from its matrix on the first path search of the
  floor, not when a monster is created: solid decor changes the matrices after they are painted. New matrices drop the old grids.
- After a search only the cells it touched are reset, also when it found no path or raised, because the next monster uses the same grid.
- `arena_manager.update_monster_grids` updates the two shared grids (cells and weights) in place of every monster's, and copes with a grid
  that isn't built yet. Seal and clear call it as now.
- Monsters find the same paths as before; AI and timing don't change.
- `check_pathfinder.py` (headless, `entity_manager` stubbed) runs a few hundred searches on the old levels' maps, with gates closed and
  reopened in between, and compares each path with the one from a fresh grid.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile` on the changed files
- `tools/check_floors.py` passes, including spawns and run lengths 4-8
- `tools/check_pathfinder.py` passes
- `tools/check_elites.py` and the other checks pass

#### Manual Verification:

- A run from Floor 1 plays five different generated floors and then the boss, and a win or death shows the right floor name
- The crossbow is on floor 2 and the Necrolight on floor 4, and neither can be missed
- No visible glitches at doorways and corridors; walls hide and lights behave as on the old levels
- Monsters chase through corridors without getting stuck, and floors 4-5 run smoothly with 60-75 monsters
- The skip key walks a run to the boss, and the run is then not saved
- Boss floor, old levels 1-3 and the test map start from the menu, and old level 1 continues to 2, 3 and the boss
- Setting `GENERATED_FLOORS` to 4 gives four floors and then the boss, with the Necrolight on floor 4
- Setting `FORCED_SEED` to a printed seed gives the same floor again
- Monsters still chase as before on the old levels, and arena waves and summons arrive without a stutter

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation
from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Arenas from pieces

### Overview

Arena rooms work on generated floors with the existing arena manager.

### Changes Required:

#### 1. Arena pieces

**File**: `entities/level/pieces.py`

**Intent**: Give the generator arenas to choose from.

**Contract**: arena data on the shrine (`waves` 3, `wave_bonus` 3, `wave_mult` 3, as today), a piece cut from the level 2 exit hall (role
`exit`, 2 waves, bonus 0), and two new arena rooms (2 waves, bonus 0-1). Every `weapon` piece for the Necrolight must have arena data.
Arena rooms keep at least 12 spawn cells (`arenas.MIN_SPAWN_CELLS`) and enough room for their largest wave.

#### 2. Gates

**File**: `utilities/floor_generator.py`

**Intent**: A piece never lists its gates: they follow from the doorways that were opened.

**Contract**: the generator rolls the arena rule (60%, always with the Necrolight) and picks an arena piece for a main path cell, a
side cell or the exit. It emits one `LEVEL_ARENAS`-shaped entry per arena room: the seed and reward from `R` or `W`, and one gate per
opened doorway on the border ring next to the room. An arena exit also gets a gate on the three cells below `NNN`. Pieces with arena data
are used only when an arena was rolled. A floor has at most one arena.

#### 3. Checks

**Files**: `tools/check_floors.py`, `tools/check_arenas.py`

**Intent**: The same guarantees the handmade arenas have.

**Contract**: the per-arena checks of `check_arenas.py` (trigger, wave tiles, shove) take a layout, table and arena, so `check_floors.py` can
reuse them. On every floor `arenas.validate` returns nothing. The wave tile check runs once per arena piece and mirror. The share of arena
floors lies within 5 points of 60% on depths 2, 3 and 5, is 100% on 4 and 0% on 1.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile` on the changed files
- `tools/check_floors.py` passes with the arena rules
- `tools/check_arenas.py` still passes for the old levels

#### Manual Verification:

- The Necrolight room on floor 4 seals, and the weapon can be taken as the waves start
- Curtains stand correctly in horizontal and vertical doorways, and nothing crosses them
- An arena in the exit room keeps the exit closed until it is cleared; an arena in a side room can be skipped
- Arenas show up on some floors and not on others, and never on floor 1
- Shift+B and B still work on generated floors

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation
from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 5: Full piece set and wrap-up

### Overview

About 24 pieces, tuning from the play-tests, and the docs.

### Changes Required:

#### 1. The rest of the pieces

**File**: `entities/level/pieces.py`

**Intent**: Enough variety for runs of about 35 rooms.

**Contract**: about 24 pieces: 3 entrances, 4 exits (one of them the arena hall), 2 crossbow rooms, 2 Necrolight arenas, 3 arena rooms,
10 ordinary rooms. About 8 come from the handmade levels. At least 2 pieces have lava (from floor 3) and at least 3 have water. At least
7 ordinary rooms are allowed at every depth from 3 on, so floor 5 never runs out.

#### 2. Tuning

**Files**: `entities/level/level.py`, `utilities/floor_generator.py`

**Intent**: Apply the feedback from the Phase 3 and 4 play-tests.

**Contract**: constants only: room counts, side rooms, arena chance, spawn and loot ranges. Floor tiles average 500-900 on floor 1 and
1200-1900 on floor 5, and the check asserts it.

#### 3. Docs

**Files**: `AGENTS.md`, `context/foundation/roadmap.md`

**Intent**: The next person can add a piece without reading the generator.

**Contract**: AGENTS.md: the run structure, the new files, how to add and check a piece, the `N` key, and its outdated line about
`start_new_game` loading the test map. The roadmap's S-07 unknowns get their answers (weapon floors, joints, scaling moved to
`monster-balancing`); status fields stay with the 10x skills.

### Success Criteria:

#### Automated Verification:

- `tools/check_floors.py 5000 --probe 500` passes
- All `tools/check_*.py` scripts pass
- grep: AGENTS.md names `pieces.py`, `floor_generator.py` and `check_floors.py`

#### Manual Verification:

- Two full runs feel different, and repeated rooms aren't annoying
- Run length is acceptable (target about 25 minutes)
- Ammo, flasks and gold last over five floors against the steeper monster numbers
- Floors get harder from 1 to 5 without a floor that feels empty or unfair

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation
from the human that the manual testing was successful.

---

## Testing Strategy

### Unit Tests:

There is no test suite. `tools/check_floors.py` is the headless check: piece rules, generation rules, spawns, arenas, run lengths 4-8 and the
real sprite picker. `tools/check_pathfinder.py` covers the shared pathfinding grids. `check_spawns`, `check_arenas`, `check_elites`, `check_shop` and `check_upgrades` must keep passing.

### Integration Tests:

None. The user does all testing in the game; the implementer doesn't launch it.

### Manual Testing Steps:

1. Play a run from Floor 1 to the boss without debug keys.
2. Use `N` to visit several floor 3-5 layouts; look at joints, corridors and arenas.
3. Try every entry of the start menu and check the labels on the results screen.
4. Change `GENERATED_FLOORS`, then force a printed seed.
5. Die on a generated floor and start a new run.

## Performance Considerations

- With the shared grids (Phase 3) a floor builds two grids, about 20 ms at 90 x 150, whatever its monster count. Before that, 82 monsters
  would cost about 0.8 s on the black fade.
- Path searches still take longer over longer routes. Otherwise the cost per frame doesn't depend on floor size: only objects near the
  hero are updated.

## Migration Notes

- `scores.json` keeps its format. Old entries keep their old floor names.
- Seeds printed for the old levels keep their layouts, but elite tiers on old levels 2 and 3 change with the stretched curve.

## References

- Change notes: `context/changes/room-prefab-floors/change.md`
- Roadmap: `context/foundation/roadmap.md` (S-07, MS-08)
- Arena data and rules: `context/archive/2026-12-11-arena-encounters/plan.md`
- Spawn planner and headless check pattern: `context/archive/2026-12-07-randomized-spawns-loot/plan.md`
- Follow-up: `context/changes/monster-balancing/change.md`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Current floor object

#### Automated

- [x] 1.1 py_compile passes on the new and changed files — 318e3c8
- [x] 1.2 The existing tools/check_*.py scripts pass — 318e3c8
- [x] 1.3 grep: no level_painter.levels or get_level_key left — 318e3c8

#### Manual

- [x] 1.4 Levels 1-4 and the test map start, play and change floors as before — 318e3c8
- [x] 1.5 Music is right on every floor, and the boss cutscene still starts — 318e3c8

### Phase 2: Pieces and generator

#### Automated

- [x] 2.1 py_compile passes on the new and changed files — 709031e
- [x] 2.2 tools/check_floors.py passes — 709031e
- [x] 2.3 The script fails when a piece is deliberately broken — 709031e
- [x] 2.4 The other tools/check_*.py scripts still pass — 709031e

#### Manual

- [x] 2.5 A few --show floors look like sensible places — 709031e
- [x] 2.6 The old levels still load and look the same — 709031e

### Phase 3: The six-floor run

#### Automated

- [x] 3.1 py_compile passes on the changed files — e0a928e
- [x] 3.2 tools/check_floors.py passes, including spawns and run lengths 4-8 — e0a928e
- [x] 3.3 tools/check_elites.py and the other checks pass — e0a928e
- [x] 3.12 tools/check_pathfinder.py passes — e0a928e

#### Manual

- [x] 3.4 A run from Floor 1 plays five different generated floors and then the boss, with the right floor names — e0a928e
- [x] 3.5 The crossbow is on floor 2 and the Necrolight on floor 4, and neither can be missed — e0a928e
- [x] 3.6 No visible glitches at doorways and corridors — e0a928e
- [x] 3.7 Monsters chase through corridors, and floors 4-5 run smoothly — e0a928e
- [x] 3.8 The skip key walks a run to the boss, and the run is then not saved — e0a928e
- [x] 3.9 Boss floor, old levels 1-3 and the test map start from the menu, and old level 1 continues to 2, 3 and the boss — e0a928e
- [x] 3.10 GENERATED_FLOORS = 4 gives four floors and then the boss, with the Necrolight on floor 4 — e0a928e
- [x] 3.11 FORCED_SEED gives the same floor again — e0a928e
- [x] 3.13 Monsters still chase as before on the old levels, and arena waves and summons arrive without a stutter — e0a928e

### Phase 4: Arenas from pieces

#### Automated

- [x] 4.1 py_compile passes on the changed files — 914e059
- [x] 4.2 tools/check_floors.py passes with the arena rules — 914e059
- [x] 4.3 tools/check_arenas.py still passes for the old levels — 914e059

#### Manual

- [x] 4.4 The Necrolight room on floor 4 seals, and the weapon can be taken as the waves start — b0b2482
- [x] 4.5 Curtains stand correctly in horizontal and vertical doorways, and nothing crosses them — b0b2482
- [x] 4.6 An arena exit stays closed until cleared; a side-room arena can be skipped — b0b2482
- [x] 4.7 Arenas show up on some floors and not on others, and never on floor 1 — b0b2482
- [x] 4.8 Shift+B and B still work on generated floors — b0b2482

### Phase 5: Full piece set and wrap-up

#### Automated

- [x] 5.1 tools/check_floors.py 5000 --probe 500 passes — b0b2482
- [x] 5.2 All tools/check_*.py scripts pass — b0b2482
- [x] 5.3 grep: AGENTS.md names pieces.py, floor_generator.py and check_floors.py — b0b2482

#### Manual

- [x] 5.4 Two full runs feel different, and repeated rooms aren't annoying — b0b2482
- [x] 5.5 Run length is acceptable (target about 25 minutes) — b0b2482
- [x] 5.6 Ammo, flasks and gold last over five floors — b0b2482
- [x] 5.7 Floors get harder from 1 to 5 without a floor that feels empty or unfair — b0b2482
