# Arena Encounters Implementation Plan

## Overview

Roadmap S-06 (MS-07): the user can walk into a room that seals behind them and only reopens when every monster inside is dead.
Two hand-marked arenas (the Level 2 exit room and the Level 3 Necrolight shrine) are active in every run. When the hero is
inside, a magical force field rises on every doorway. It blocks bodies, projectiles, line of sight and pathfinding. Two
depth-scaled packs are summoned in waves (per-arena wave count and size, taken out of the floor's monster budget so
the floor total stays the same), and on clear the field falls and a loot burst drops at the room centre.

## Current State Analysis

- **Nothing in the game blocks or unblocks a passage at runtime.** There are no doors or gates, the ruby pedestal only ends
  the game (`entity_manager.use_puzzle`), and the Lich fight doesn't seal its arena.
- **The maps have no room concept.** Layouts are plain ASCII string lists in `entities/level/level.py`; tiles are 48 px;
  row 0 is the top and world y is flipped (`y = (level_y_size-1-row)*48+24`).
- **Turning floor into wall at runtime is expensive.** Wall sprites look 2-3 rows south and at diagonals, there are three
  tile layers, `Tile.__init__` uses `random.choice`, and `level_painter.level_layout` *is* the module-level map list
  (`main.py:771` compares it by identity). So the field gets its own blocking logic and touches no tiles.
- **Pathfinding:** `level_painter.pathfinding_matrix` / `pathfinding_flying_matrix` (`[row][col]`, 1 walkable). Every monster
  builds its own `Grid(matrix=...)` once (`utilities/pathfinder.py:12`), and the library copies walkability into nodes, so a
  runtime change must also patch each live monster's `pathfinder.grid.node(col, row).walkable`.
- **Line of sight** (`util.monster_has_line_of_sight`, `util.py:156`) stops only at `WALL` tiles (`particle_collided_with_wall`,
  `util.py:189`).
- **Update range:** monsters outside the far-proximity window aren't updated. Inside it,
  `Monster.update` deactivates them past `leaving_far_proximity_matrix_margin()` (`monster.py:1812`: ±9 rows, ±15 cols).
  The window itself ends at ±11 rows, ±17 cols. The gap keeps monsters from walking out of it, which matters because
  `far_proximity_character_list` is only cleaned when the window moves and appends without checking for duplicates.
- **Death:** alive means `m.is_living or m.is_fallen` (fallen Undying elites rise again; the elite-monsters plan already says
  a fallen elite is "not counted as dead by the floor clear or the arena"). Overkilled and lava-sunk monsters are removed
  from the matrices, but `all_monsters` is never pruned.
- **Spawns:** `spawn_planner.plan_floor(layout, table, taken_tiles, rng, depth)` (pure, seeded) feeds
  `entity_manager.generate_random_spawns()` (`entity_manager.py:957`). Elites roll per pack, last
  (`roll_floor_elites`, `spawn_planner.py:214`), with at most `elites.MAX_CHAMPIONS_PER_FLOOR` at T7+.
- **Summons:** `summon_new_monster(type, tile, summon_mode, elite, summoner)` (`entity_manager.py:1003`). `SUMMON_MONSTER` sets
  `is_summoned = True`, which is only the temporary fade-in state: it ends with the summon flash (`monster.py:839-845`), and
  until then the monster can't act or be hit. Elite rewards depend on `summoned_by` being None (`monster.py:1035`), so arena
  waves can use `SUMMON_MONSTER` with `summoner=None`.
- **The ward bubble shows how to draw a procedural effect:** effect 8 in `fragment_src1` (`shader.py:441`), the
  `WARD_TEMPLATE` instance and `render_ward` on the shadow VAO with depth writes off (`instance_renderer.py:106-118, 551-580, 694-708`).
- **Toast:** `gui_manager.set_narrator_text_queue([...])` (used by the cutscene). **Drops:** `entity_manager.drop_item(entity,
  name, quantity, offset)`.
- **Room geometry, checked with a flood fill (gates closed):**
  - L3 shrine, seed (9,58): 497 cells, rows 7-25, cols 45-71. Gates (6,57)-(6,58) and (26,57)-(26,58).
  - L2 exit room, seed (4,95): 63 cells, rows 3-7, cols 85-106. Gates (8,82)-(8,86), (8,99)-(8,103) and
    (3,100)-(3,102). The third one covers the level exit, whose cells (2,100)-(2,102) open straight into the room: without
    it the hero could leave in the middle of the fight (`collision_manager.py:45` ends the floor on contact).
  - Both rooms are closed.
- **Free debug keys:** B, C, M, N, V, X, Y, Z.

## Desired End State

- On every run, Level 2's exit room and Level 3's Necrolight shrine are empty of planner monsters.
- When the hero stands inside one of them, 2 or more tiles from every doorway:
  - a shimmering energy curtain rises on each doorway, with a seal sound and the toast "The way is sealed";
  - any monster standing on a doorway is moved inside;
  - wave 1 appears with summon flashes on the far side of the room. Each next wave (one member more) appears when everything
    inside is dead.
- Nothing crosses the curtain while it stands: hero, walkers, flyers, blinks, projectiles and line of sight. Monsters
  outside path around it or wait.
- When the last monster inside dies (a fallen Undying still counts as alive):
  - the curtain sinks, with an open sound and the toast "Arena cleared";
  - gold, a flask and ammo for the hero's ranged weapons burst out at the room centre.
- L1, L4 and the test map have no arenas. Debug: B kills the active arena's monsters; Shift+B teleports the hero into the
  nearest unfinished arena.

Verify with `tools/check_arenas.py` (headless) and the manual play-test steps per phase.

### Key Discoveries:

- `pathfinder.py:12`: each monster's grid is a snapshot; patch its nodes on seal and on open.
- **Today the shrine holds most of L3's fight.** Measured over 2000 planner seeds, the L3 shrine holds avg 26 of the
  floor's ~60 monsters (min 11, p90 32, about 7-8 packs). The L2 exit room holds avg 0.7 (empty in 76% of runs). The
  arena wave settings below are sized against these numbers. Arena monsters come out of the floor's budget, so the rest
  of each floor isn't crowded.
- `spawn_planner.py:99-220`: placement first, elites last (the seed keeps its layout). Arena waves roll after the floor's
  elites and share its champion cap.
- `entity_manager.py:1003-1031`: summon flow (effect, sound, far-list insertion). Arena waves reuse it as it is,
  with `summoner=None`.
- `monster.py:369-415, 1812`: the update-margin deactivation. Arena members keep it: one that walked out of the
  window would be listed twice and updated twice per frame.
- `collision_manager.py:40-68`: character vs level; the arena field check runs next to it, inside the movement sub-steps
  (`monster.py:564`, `player.py:362`).
- `instance_renderer.py:551-580, 694-708` and `shader.py:441-460`: the procedural-effect pattern the field copies.

## What We're NOT Doing

- No arenas on L1 (open cave), L4 (boss arena) or the test map, and no per-run arena chance. Arenas are always active.
- No auto-detection of rooms; arenas are hand-marked data. S-07 room pieces can carry the same data later.
- No new sprite art and no runtime tile changes: the field never edits `level_layout` or any Tile.
- No HUD counter or bar; toasts only (user decision).
- No retuning of monster or elite numbers (parked in change `monster-balancing`, which waits for this change and S-07).
- The field emits no light: lights come only from characters and items; a glow is a possible later polish.
- No leash or retreat AI for monsters left outside; they keep their normal behaviour and simply can't get in.
- Thunder stone and black hole area effects aren't clipped by the field. They have no projectile, and bodies they push
  are still stopped by the field's character collision.

## Implementation Approach

1. **Pure logic first.** `utilities/arenas.py` (stdlib only, like `spawn_planner`/`elites`) does the room flood fill, data
   validation, the doorway-distance test, wave plans and wave spawn-cell choice, checked headlessly.
2. **Runtime manager.** `utilities/arena_manager.py` (module-global state, like the other managers) owns the arenas of the
   current floor:
   - **States:** `idle` → `sealed` (waves) → `cleared`.
   - **Kill set:** the monsters it waits for.
   - **Field blocking:** gate cells become solid for characters, projectiles, line of sight and pathfinding, and every
     change is restored on open.
3. **Shader effect.** The visual is a new procedural shader effect (10) drawn in a late pass, like the ward.

## Critical Implementation Details

- **Timing & lifecycle:**
  - Blocking switches on in the same frame as the seal, before any wave spawns; the curtain's rise animation is only
    visual.
  - On clear, blocking switches off at the start of the sink animation.
  - Arena state resets in `entity_manager.clear_all_lists` (new run and next floor), and the manager does nothing while
    the hero isn't living or `cutscene_manager.playing_cutscene` is set.
- **State sequencing (seal):**
  1. Build the kill set: every alive monster in room or gate cells.
  2. Shove monsters on gate cells inside.
  3. Block the pathfinding matrices and patch every live monster's grid.
  4. Wake the set members.
  5. Schedule wave 1.

  Wave monsters are created after step 3, so their fresh grids already contain the blocked cells. On open, restore the
  saved matrix values for the gate cells, then re-patch every monster in `all_monsters`, waves included.
- **The field keeps characters on their own side:** each character's side (room or outside) is remembered from the last
  frame it was not on a gate cell, and the push-out returns it to that side. A dash, knockback or black-hole pull into
  the field stops at the edge. It never pops through.
- **Performance:** at most 4 gate segments on a floor, so the per-frame checks are a set lookup on the character's tile and
  its neighbours. Don't loop over all gate cells for every projectile.

## Phase 1: Arena data and pure logic

### Overview

Hand-marked arena data for L2 and L3, the pure arena module, the spawn planner keeping arena rooms free of monsters, and a
headless check. In game the only visible change is that the two rooms have no planner monsters.

### Changes Required:

#### 1. Arena data

**File**: `entities/level/level.py`

**Intent**: Mark the two arenas next to `LEVEL_SPAWN_TABLE`, in a shape S-07 room pieces can reuse.

**Contract**: `LEVEL_ARENAS = {LEVEL_02: [arena], LEVEL_03: [arena]}`, with
`arena = {"name": str, "seed": (row, col), "reward": (row, col), "gates": [[(row, col), ...], ...], "waves": int,
"wave_bonus": int}`. Each gate is a straight run of cells (one row or one column). `reward` is the room-centre cell where
the clear loot drops (Phase 4). Wave k (0-based) has `rng.randint(*pack_size) + wave_bonus + k`
members.
- L2 "exit hall": seed (4,95), reward (4,95), gates `[(8,82)..(8,86)]`, `[(8,99)..(8,103)]` and `[(3,100)..(3,102)]` (in
  front of the level exit), `waves: 2, wave_bonus: 0`. Waves are 2-4 and 3-5, so **5-9 in total** (avg 7).
- L3 "necrolight shrine": seed (9,58), reward (16,58), gates `[(6,57),(6,58)]` and `[(26,57),(26,58)]`, `waves: 3, wave_bonus: 3`.
  Waves are 5-8, 6-9 and 7-10, so **18-27 in total** (avg 22.5, against the ~26 the shrine holds today).

#### 2. Pure arena logic

**File**: `utilities/arenas.py` (new; standard library only, no game imports)

**Intent**: Everything about arenas that doesn't need the window, so it can be checked headlessly and reused by S-07.

**Contract**:
- `room_cells(layout, arena) -> set`: 4-connected flood fill from `seed` over floor-like cells (same legend as
  `spawn_planner.FLOOR_LIKE`), with every gate cell treated as closed.
- `validate(layout, arena, start_tile) -> [str]` returns problems:
  - the seed isn't floor, or the reward cell isn't in the room;
  - a gate isn't a straight run of floor cells;
  - a gate cell doesn't touch the room;
  - the room reaches `start_tile` or any `E`/`N` cell orthogonally through floor (a leak);
  - fewer than `MIN_SPAWN_CELLS` spawn-eligible cells.
- `gate_distance(tile, arena) -> int`: Chebyshev distance to the nearest gate cell.
- `hero_triggers(tile, room, arena) -> bool`: `tile in room and gate_distance >= TRIGGER_GATE_DISTANCE` (2).
- `plan_wave_sizes(table, arena, rng) -> [[name, ...] per wave]`: `arena["waves"]` waves; one
  `rng.randint(*table["pack_size"])` roll, then wave k has roll + `wave_bonus` + k members. Rolled **before** floor
  placement, because the floor's budget depends on it.
- `roll_wave_elites(waves, depth, rng, champions_used) -> [[(name, elite_or_None)], ...]`: rolled **after**
  `roll_floor_elites`:
  - types are drawn from `table["monster_types"]` weights;
  - each wave rolls at most one elite with `elites.floor_elite_chance(depth)` / `floor_tier_range(depth)`;
  - T7+ is lowered to T6 once `champions_used` reaches `elites.MAX_CHAMPIONS_PER_FLOOR` (same rule as
    `roll_floor_elites`).
- `pick_wave_tiles(room, blocked, hero_tile, arena, count, rng) -> [(row, col)]`:
  - candidates are room cells not in `blocked`, with `gate_distance >= 2` and no wall-like orthogonal neighbour;
  - straight-line distance from the hero is at least `WAVE_MIN_HERO_DISTANCE` (5), relaxed in steps (5 → 3 → 2) when too
    few cells qualify;
  - every cell is within `WAVE_MAX_OFFSET = (8, 14)` rows/cols of the hero (inside the monster update margin);
  - the anchor is picked from the farther half of the candidates, members within `spawn_planner.PACK_RADIUS` of it, the
    radius growing by 1 while too few cells fit (large L3 waves of up to 10);
  - returns fewer tiles than asked only if the room has no room left.
- `shove_target(room, blocked, tile) -> (row, col)`: the nearest (BFS) free room cell to a gate tile.

#### 3. Planner keeps arena rooms free

**File**: `utilities/spawn_planner.py`

**Intent**: No planner monster inside an arena room, and nothing at all on a gate cell, so the room starts empty and the
doorway is clear. Pickups and vases may still land inside the room.

**Contract**: `plan_floor(..., depth=None, arenas=None)`. `arenas` is a list of `(arena, room_cells, gate_cells)`.
- Monster tiles exclude room ∪ gate cells; item and vase tiles exclude gate cells.
- **Budget:** right after the floor's `monster_total` roll, the wave sizes are rolled (`plan_wave_sizes`) and the floor
  places `max(0, monster_total - arena_total)` monsters. A shortfall at 0 adds a warning. So floor + arenas =
  `table["monsters"]` range, as before. Expected outside monsters: L3 27-48 (avg ~37, vs ~34 outside the shrine today);
  L2 13-23 (avg ~18, vs ~24 today).
- The result gains `"arena_waves"`, with wave elites rolled after `roll_floor_elites` and `champions_used` counted from the
  floor's monsters; when `depth` is None the waves have no elites.
- With `arenas=None` the output is unchanged (existing seeds and check_spawns keep their meaning).

#### 4. Wire the planner call

**File**: `utilities/entity_manager.py`

**Intent**: `generate_random_spawns` passes the current floor's arenas (from `LEVEL_ARENAS`, rooms from `arenas.room_cells`)
and keeps `plan["arena_waves"]` for Phase 2 (a module global such as `floor_arena_plan`). It prints one `[arenas]` console
line per arena: name, room cell count, wave sizes, arena total, and elites; the `[spawns]` line shows the floor's placed
count.

**Contract**: The new global is reset in `clear_all_lists`. Floors without `LEVEL_ARENAS` entries behave exactly as before.

#### 5. Headless check

**File**: `tools/check_arenas.py` (new)

**Intent**: Prove the data and the pure logic, in the style of `tools/check_spawns.py` (the `settings` stub, a `fail()`
helper, a seed count argument with default 1000).

**Contract**: It asserts:
- `validate` returns no problems for every entry in `LEVEL_ARENAS`;
- over N seeds of `plan_floor` with arenas, no monster stands in a room or gate cell and no item stands on a gate cell;
- wave count = `arena["waves"]`, wave k size = `pack_size` range + `wave_bonus` + k, and floor champions + arena champions ≤
  `MAX_CHAMPIONS_PER_FLOOR`;
- the budget: floor monsters + all arena wave members stay within `table["monsters"]` on every seed;
- `pick_wave_tiles` handles the largest wave (L3: 10);
- `pick_wave_tiles`, from hero positions sampled over every trigger-eligible room cell, returns the requested count, and
  every tile is in the room, ≥2 from gates, within `WAVE_MAX_OFFSET` of the hero, and not in `blocked`;
- `hero_triggers` is False on every cell within 1 of a gate.

It prints the room size, eligible cells and the average wave tile distance per arena.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile utilities/arenas.py utilities/spawn_planner.py utilities/entity_manager.py entities/level/level.py tools/check_arenas.py`
- `./venv/Scripts/python.exe tools/check_arenas.py` passes
- `./venv/Scripts/python.exe tools/check_spawns.py`, `tools/check_elites.py`, `tools/check_upgrades.py` and
  `tools/check_shop.py` still pass
- `utilities/arenas.py` has no game imports (grep: no `settings`, `pygame`, `entity_manager`, `OpenGL`)

#### Manual Verification:

- On Level 2 the exit room (top right, by the exit) has no monsters at the start, across two runs
- On Level 3 the Necrolight shrine has no monsters at the start; its corpses, pedestals and ammo are unchanged
- The console prints one `[arenas]` line on L2 and L3 and none on L1/L4
- The rest of L2/L3 has the floor total minus the arena total (console `[spawns]` + `[arenas]` lines add up to the
  usual 22-28 / 54-66), with no visibly crowded areas

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual
confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Seal, blocking, waves and clear

### Overview

The arena works end to end, with an invisible field: trigger, kill set, gate shove, full blocking, summoned waves, clear,
toasts, sounds and debug keys.

### Changes Required:

#### 1. Arena manager

**File**: `utilities/arena_manager.py` (new)

**Intent**: The runtime owner of the current floor's arenas: it ticks once per frame and runs each arena through
`idle → sealed → cleared`.

**Contract**:
- `setup_floor(level_key, wave_plans)` is called from `generate_random_spawns` after the planner; `reset()` is called from
  `clear_all_lists`.
- `update()` is called once per frame from `main.main_game_loop` right after
  `entity_manager.update_all_objects_in_far_proximity()`.
- Each arena keeps `room` (set), `gates` (set), `state`, `members` (set), `wave_index`, a wave timer and the saved
  pathfinding values.
- Queries used by other modules:
  - `is_field_cell(tile) -> bool`, an O(1) set lookup of active gate cells;
  - `holds(monster) -> bool`;
  - `tile_allowed_for(monster, tile) -> bool`: False on active gate cells, and False outside the room for a member;
  - `on_monster_summoned(monster, summoner)`: adopts the summon when the summoner is a member;
  - `active_fields()`: the gate segments with rise/sink progress, for Phase 3.
- Alive test: `m.is_living or m.is_fallen`.
- **Seal** follows the sequence in Critical Implementation Details. Wave 1 starts after `WAVE_DELAY` (0.8 s); members appear
  `WAVE_STAGGER` (0.3 s) apart.
- **Next wave:** when the current wave has finished spawning and no member is alive.
- **Clear** (after the last wave): unblock, drop the reward (Phase 4; a no-op hook for now), play the toast and the open sound,
  empty `members`, and set the state to `cleared` (it never re-seals).

#### 2. Arena arrivals and summons

**File**: `utilities/entity_manager.py`

**Intent**: Wave monsters arrive with the summon flash and sound, but count as normal monsters (kills, score, elite
rewards). Summons made by members join the arena.

**Contract**:
- No new summon mode: the manager calls `summon_new_monster(type, tile, SUMMON_MONSTER, elite, summoner=None)`, which gives
  the summon effect, the portal sound and the fade-in, faces the hero and keeps the elite rewards (`summoned_by` stays
  None). The manager then wakes the monster (`monster_ai.is_waking_up`) and adds it to `members`.
- `summon_new_monster` calls `arena_manager.on_monster_summoned(new, summoner)`.
- `clear_all_lists` calls `arena_manager.reset()`.

#### 3. Blocking: characters, projectiles, line of sight, landing tiles

**Files**: `utilities/collision_manager.py`, `utilities/util.py`, `entities/characters/monster.py`, `entities/characters/ability.py`

**Intent**: An active gate cell is solid for everything, both ways.

**Contract**:
- **Characters:** a new `character_vs_arena_field(character)` runs right after `character_vs_level_collision` inside the
  movement sub-steps (`monster.py:564`, `player.py:362`), for the hero and every updated monster. No character ends a frame overlapping an active gate tile rect, and it is pushed back to its
  remembered side (see Critical Implementation Details). Dash, knockback and pulls stop at the field.
- **Reaction:** the field behaves like a wall. Contact sets `has_collided` (which ends a dash). A knocked-back monster goes
  through `stop_knocked_back_monster`, so a heavy launch slams (damage + stun) and a light push just stops. A walking
  monster uses the same pathfinding and obstacle-avoidance branches as in `character_vs_level_collision`.
- **Projectiles:** in the projectile-vs-level path, a projectile whose tile is an active gate cell impacts as on a wall.
  This covers every projectile, piercing bolts and monster spells included.
- **Line of sight:** `util.particle_collided_with_wall` also returns True on active gate cells.
- **Landing tiles:** `Monster.is_free_landing_tile` (blink, summons) and the summon tile choice in `ability.py` reject
  tiles where `arena_manager.tile_allowed_for(monster, tile)` is False.
- **Update margin:** unchanged. A member past the margin freezes like any other monster, still counts as alive, and wakes up
  again when the hero comes closer.

#### 4. Main loop, toasts, sounds, debug keys

**Files**: `main.py`, `sounds/sound_player.py`, `AGENTS.md`

**Intent**: Tick the manager, give the seal and clear moments a sound and a toast, and add debug keys for testing.

**Contract**:
- **Sounds:** two new sounds in `sound_player` (added to `all_sounds` so the SFX volume applies): `arena_seal_sound`
  (start with `sounds/heretic/DORCLS.WAV` or the Hexen `DORSTP*`, boosted if quiet) and `arena_open_sound` (start with
  `sounds/heretic/DOROPN.WAV`). The user may swap them during play-test.
- **Toasts:** "The way is sealed" on seal and "Arena cleared" on clear, via `gui_manager.set_narrator_text_queue`.
- **Debug keys** (same guards as the other debug keys, `main.py:328-331` pattern):
  - B kills every alive member of the sealed arena (fallen Undying included, so the clear path is testable); a monster still
    fading in can't be hit, so press B again once it has arrived;
  - Shift+B teleports the hero to the seed cell of the nearest arena that is still `idle`, refreshing far proximity;
  - both print to the console.
- **AGENTS.md:** the B / Shift+B debug keys, and `arenas.py` / `arena_manager.py` in the layout.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile main.py utilities/arena_manager.py utilities/entity_manager.py utilities/collision_manager.py utilities/util.py entities/characters/monster.py entities/characters/ability.py sounds/sound_player.py`
- `tools/check_arenas.py`, `check_spawns.py`, `check_elites.py`, `check_upgrades.py` and `check_shop.py` still pass

#### Manual Verification:

- L3: walking into the shrine, nothing happens in the doorway; 2 tiles in, the seal sound and toast play, and walking back
  hits an invisible wall at both doorways
- Wave 1 appears with summon flashes on the far side (never on top of the hero); each next wave, one bigger, appears after
  the previous one dies (L3: 3 waves, L2: 2); after the last wave dies the open sound and toast play and the doorways are
  passable again
- The L3 shrine fight feels comparable to today's shrine (about 18-27 monsters over 3 waves) and doesn't drag
- An Ettin chasing the hero through the doorway at the seal moment ends up inside and must be killed before the room opens
- From inside, crossbow bolts (charged too), necrolight shots and black holes stop at the doorway; Dark Bishops outside
  neither see nor shoot the hero inside, and monsters outside don't path through
- A dash or a knockback into the doorway stops at the field and never pops through; a heavy launch into it slams the
  monster, as a wall does
- An Undying elite in a wave keeps the room sealed while fallen; an elite Summoner's adds count, and the room opens only
  when they are dead too
- L2: the exit room seals and opens the same way; the field also covers the level exit, which can't be reached until the
  arena is cleared
- B and Shift+B work as described; dying in an arena ends the run as usual, and a new run starts with the arenas idle
- Kills in an arena count towards the score; wave elites drop their normal elite rewards

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual
confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Force-field visual

### Overview

The invisible wall gets its look: a shimmering energy curtain on each doorway that rises on seal and sinks on clear.

### Changes Required:

#### 1. Shader effect 10

**File**: `utilities/shader.py`

**Intent**: A new procedural branch, `effectNo == 10`, in `fragment_src1`, never lit, in the style of the ward bubble (effect 8).

**Contract**:
- Instance data:
  - colour in `v_color.rgb`;
  - `effect_params.x` height progress 0..1 (the curtain grows up from the ground and sinks back);
  - `.y` a flash 0..1 for the seal and clear moments;
  - `.z` orientation (0 = across the screen, for a gate in one row; 1 = a gate in one column, seen edge-on: a narrow tall
    band).
- Look:
  - vertical energy streaks scrolling upward with `time`;
  - a brighter base line and top edge that fade;
  - translucent so the room shows through;
  - colour constant `ARENA_FIELD_COLOR` (arcane violet-red; tunable).

#### 2. Instance buffer and render pass

**Files**: `utilities/instance_renderer.py`, `main.py`

**Intent**: One instance per active gate segment, built from `arena_manager.active_fields()` and drawn in a late pass.

**Contract**:
- `ARENA_FIELD_EFFECT = 10` and an `ARENA_FIELD_TEMPLATE` like `WARD_TEMPLATE`, on the shadow VAO, 31 floats.
- **Gate in one row:** width = cells × 48 + a small margin, height `ARENA_FIELD_HEIGHT` (about 110 px), bottom on the gate
  row's ground line. Depth = `10000 - ground_y`, so characters south of it draw in front and walls in front cover it.
- **Gate in one column:** a narrow band, height = cells × 48 + lift.
- `generate_arena_field_instance_buffer()` and `render_arena_fields()`: depth test on, depth writes off, drawn in
  `main.draw_sprites` after `render_ward()` and before `render_thunder_waves()` (the thunder wave still refracts it).
- The manager animates progress: rise over `FIELD_RISE_TIME` (0.4 s), sink over `FIELD_SINK_TIME` (0.6 s); the segment is
  removed from `active_fields()` when the sink ends.

#### 3. Docs

**File**: `AGENTS.md`

**Intent**: Add effect 10 to the effect-number list and `render_arena_fields` to the frame order.

**Contract**: The "Effect numbers" and "Frame order" bullets.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile utilities/shader.py utilities/instance_renderer.py utilities/arena_manager.py main.py`
- The `tools/check_*.py` scripts still pass
- grep: `effectNo == 10` is in `shader.py`, and `render_arena_fields` is called in `main.draw_sprites`

#### Manual Verification:

- The game starts without a shader compile error (the user launches it)
- On seal, a curtain rises on both shrine doorways (L3) and on both L2 doorways and in front of the
  L2 exit, lined up with the doorway width
- Walls in front of a doorway cover the curtain, and the hero and monsters south of it draw in front of it
- The curtain shimmers while the arena is sealed, then sinks and disappears on clear
- The TAB wall-hiding mode doesn't change the curtain; a thunder wave still refracts it; FPS is unchanged (I key stats)

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual
confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Clear reward and wrap-up

### Overview

Clearing pays out, and the docs and roadmap are brought up to date.

### Changes Required:

#### 1. Loot burst

**Files**: `utilities/arena_manager.py`, `utilities/arenas.py`

**Intent**: On clear, a burst of loot at the room centre (the arena's `reward` cell) that scales with depth.

**Contract**:
- Pure `arenas.reward_items(depth, owned_ranged) -> [(name, quantity_or_None)]`:
  - gold `ARENA_GOLD_BASE + ARENA_GOLD_PER_DEPTH * depth` (start at 20 + 15 per depth, so L2 = 50 and L3 = 65, against
    the 40-70 gold shop prices);
  - one `QUARTZ_FLASK`;
  - `EMERALD_CROSSBOW_BOLTS` if the hero owns the crossbow, `NECRO_SMALL_AMMO` if they own the Necrolight.
- The manager drops them with `entity_manager.drop_item` at small ring offsets around the `reward` cell, with a summon flash
  there. The greed idol keeps its existing gold rule inside `drop_item`.
- `check_arenas.py` gains asserts on `reward_items`: gold grows with depth, and ammo follows ownership.

#### 2. Docs and roadmap

**Files**: `AGENTS.md`, `context/foundation/roadmap.md`

**Intent**:
- AGENTS.md describes the arena system in one line in the gameplay paragraph and lists the reward tunables' location.
- The roadmap's S-07 entry notes that room pieces can carry `LEVEL_ARENAS`-shaped data (seed + straight gates) and reuse
  `arenas.validate`.

**Contract**: The roadmap S-07 Unknowns/Risk text only (status fields are owned by the 10x skills).

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe -m py_compile utilities/arenas.py utilities/arena_manager.py`
- `./venv/Scripts/python.exe tools/check_arenas.py` passes with the reward asserts; the other `tools/check_*.py` still pass
- grep: the roadmap S-07 entry mentions `arenas.validate`

#### Manual Verification:

- Clearing the L3 shrine drops gold, a flask and the right ammo at the room centre, with a flash
- The L2 reward is a bit smaller than L3's; a hero without the Necrolight gets no necro ammo
- With the greed idol bought, the arena gold follows the idol's rule
- The reward feels worth the fight against current shop prices (tune the constants if not)

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual
confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

No test suite exists. `tools/check_arenas.py` is the headless check:
- data validity;
- planner exclusion over 1000 seeds;
- wave sizes, the floor budget and the champion cap;
- wave tile rules from every trigger cell;
- the trigger boundary;
- the reward table.

### Integration Tests:

None; the earlier `tools/check_*.py` scripts must keep passing.

### Manual Testing Steps:

1. Start a run, use Shift+B on L3 (or walk there) and check the seal moment: sound, toast, curtain, wave 1 far from the hero.
2. Try to leave by both doorways, shoot through them, and lure an outside Dark Bishop into view.
3. Kill every wave (or press B per wave); check the open sound, toast, curtain sinking and the loot burst.
4. Repeat on L2 and check that the exit is unreachable while sealed.
5. Edge cases: a chaser in the doorway at the seal, an Undying elite fallen, Summoner adds, a dash or knockback into the
   field, death inside the arena followed by a new run.

## Performance Considerations

- Field checks are set lookups on the character's and projectile's tile.
- At most 4 extra instances in one late draw call.
- The pathfinding patch touches every monster's grid twice per arena (about 60 monsters × 4 cells on L3, fewer monsters × 13 on L2), once at seal and once
  at open, never per frame.

## Migration Notes

None (no save data). Spawn seeds printed before this change no longer reproduce L2/L3 layouts exactly, because the
monster cells now exclude the arena rooms.

## References

- Roadmap: `context/foundation/roadmap.md` (S-06, MS-07)
- Spawn planner pattern: `context/archive/2026-12-07-randomized-spawns-loot/plan.md`
- Elites (fallen state, champion cap, headless check style): `context/archive/2026-12-09-elite-monsters/plan.md`
- Ward bubble effect pattern: `utilities/instance_renderer.py:551-580`, `utilities/shader.py:441-460`

## Changes during implementation

Asked for in play-tests, or found while building. Where this section and the phases above differ, this section is right.

- **L2 left gate:** vertical, (5,88)-(7,88), in the room's mouth instead of (8,82)-(8,86). The room has 56 cells and 15 spawn
  cells, and a wave can arrive 3 tiles from the hero.
- **L3 shrine waves are tripled** (`wave_mult: 3`): 15-24, 18-27 and 21-30, about 68 in total. The extra monsters come on top of
  the floor's budget; the rest of the floor stays at about 37. A wave has arrived within 4 s (`WAVE_ARRIVAL_TIME`).
- **Walls hidden (TAB):** only the curtain's glowing foot is drawn. Its sides fade out instead of ending in a straight line.
- **Vases drop their gold as they start to break** (`entities/items/item.py`), not after the animation.
- **Gate rule:** each gate, not each gate cell, has to touch the room. `validate` also wants floor beside the reward cell.
- **Every monster that arrives in a sealed room counts**, also one spawned with G; `on_monster_summoned` has no `summoner`.
- **Monsters outside a sealed arena** skip pathfinding, and melee doesn't reach through the field, either way.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Arena data and pure logic

#### Automated

- [x] 1.1 py_compile of arenas, spawn_planner, entity_manager, level, check_arenas — dc61ed9
- [x] 1.2 tools/check_arenas.py passes — dc61ed9
- [x] 1.3 check_spawns, check_elites, check_upgrades, check_shop still pass — dc61ed9
- [x] 1.4 utilities/arenas.py has no game imports — dc61ed9

#### Manual

- [x] 1.5 L2 exit room has no monsters at start (two runs) — dc61ed9
- [x] 1.6 L3 shrine has no monsters at start; decor and ammo unchanged — dc61ed9
- [x] 1.7 Console prints [arenas] lines on L2/L3 only — dc61ed9
- [x] 1.8 Rest of L2/L3 has floor total minus arena total, not crowded — dc61ed9

### Phase 2: Seal, blocking, waves and clear

#### Automated

- [x] 2.1 py_compile of all touched files — bf0b199
- [x] 2.2 All tools/check_*.py still pass — bf0b199

#### Manual

- [x] 2.3 Trigger 2 tiles in; seal sound, toast, invisible wall at both doorways — bf0b199
- [x] 2.4 Wave 1 far side, each next wave bigger after the previous dies, open sound and toast after the last — bf0b199
- [x] 2.5 Chaser in the doorway at seal ends up inside and must be killed — bf0b199
- [x] 2.6 Projectiles and LOS blocked both ways; outside monsters don't path through — bf0b199
- [x] 2.7 Dash or knockback into the field stops at it — bf0b199
- [x] 2.8 Fallen Undying keeps it sealed; Summoner adds count — bf0b199
- [x] 2.9 L2 exit room seals and opens; exit unreachable while sealed — bf0b199
- [x] 2.10 B and Shift+B work; death in arena and a new run behave — bf0b199
- [x] 2.11 Arena kills count for score; wave elites drop their rewards — bf0b199
- [x] 2.12 L3 shrine fight size feels comparable to today's shrine — bf0b199

### Phase 3: Force-field visual

#### Automated

- [x] 3.1 py_compile of shader, instance_renderer, arena_manager, main — ccc3201
- [x] 3.2 All tools/check_*.py still pass — ccc3201
- [x] 3.3 grep: effect 10 in shader, render_arena_fields in draw_sprites — ccc3201

#### Manual

- [x] 3.4 Game starts without a shader compile error — ccc3201
- [x] 3.5 Curtain rises on every doorway, lined up with its width — ccc3201
- [x] 3.6 Depth order with walls and characters is right — ccc3201
- [x] 3.7 Curtain shimmers while sealed, then sinks and disappears on clear — ccc3201
- [x] 3.8 TAB has no effect on it; thunder wave refracts it; FPS unchanged — ccc3201

### Phase 4: Clear reward and wrap-up

#### Automated

- [x] 4.1 py_compile of arenas, arena_manager — c0163f1
- [x] 4.2 check_arenas passes with the reward asserts; other checks pass — c0163f1
- [x] 4.3 grep: roadmap S-07 mentions arenas.validate — c0163f1

#### Manual

- [x] 4.4 L3 clear drops gold, flask and the right ammo at the centre with a flash — c0163f1
- [x] 4.5 L2 reward is smaller; no necro ammo without the Necrolight — c0163f1
- [x] 4.6 Greed idol rule applies to arena gold — c0163f1
- [x] 4.7 Reward feels worth the fight against shop prices — c0163f1
