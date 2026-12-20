# Update Window Rework Implementation Plan

## Overview

Replace the hand-patched "far proximity" window with near lists that are rebuilt every frame, let shots and black holes live until they
finish, and let awake monsters keep chasing the hero from off-screen one cell at a time.

## Current State Analysis

Full detail is in `research.md`. In short:

- **Three nested limits around the hero:** projectiles are deleted beyond ±8 rows / ±14 cols, monsters freeze beyond ±9 / ±15, and the update
  and render lists end at ±11 / ±17. The screen shows ±7.5 / ±13.3.
- **The black hole does 0 damage off-screen** because it is deleted before it collapses (`projectile.py:264-267`).
- **About 600 lines** (`entity_manager.py:163-275, 435-942`) maintain five matrices. Only the corners of one are read by anything else.
- **A monster that crosses the window edge by itself crashes the game later** (`ValueError` from `list.remove`), so off-screen movement can't
  be added to the current lists.
- **Aggro survives the freeze**, but the path is dropped and the monster thaws facing its old direction.

## Desired End State

- `all_entity_matrix` (which cell holds what) and `all_monsters` / `all_items` / `all_projectiles` (what is in the game) are the truth. The near
  lists are derived from them every frame. No far proximity matrix exists.
- Shots fly up to a fixed distance from where they were fired. A black hole always collapses and deals its damage, wherever the hero is.
- Awake monsters never lose aggro to distance. Up to 8 of them, those with the shortest walk to the hero, approach from off-screen and arrive
  chasing.
- `M` shows a live debug map of the whole floor.

Verify with `tools/check_far_monsters.py`, the existing `tools/check_*.py` scripts, and the manual lists in each phase.

### Key Discoveries:

- Tiles never change after painting, and their depth doesn't depend on the hero, so one static buffer per floor is enough.
- Draw functions never bind a buffer; they write into whichever was bound last (`instance_renderer.py:155-168, 308-444`).
- Collisions use 3x3 lists read from the whole-map `all_entity_matrix`, so `Monster.update()` should work at any distance from the hero.
- `deactivate()` (`monster.py:1796`) runs every frame on a frozen monster and puts its weapon on cooldown each time. Off-screen recovery only
  works if it runs once.
- One distance field from the hero costs 1-2 ms for a whole floor. A* per far monster costs up to 18 ms.
- The 4-connected grid has no neighbours at equal distance: every neighbour is exactly one step nearer or one step further. Going around a blocked
  cell therefore always means one step away first.
- The pattern to follow for new logic: a pure module checked headlessly plus a runtime manager, like `arenas.py` + `arena_manager.py`.

## What We're NOT Doing

- Idle monsters don't roam, on or off screen.
- Off-screen monsters don't attack, use abilities or make noise. The exception is members of the arena the hero is sealed in.
- Monsters don't give up after a time, and there is no home position.
- Chasers don't gather at a sealed arena's gates; they wait where they are.
- After a win, off-screen monsters stay frozen. They are not killed, because that would add to the score.
- The range at which attacks wake idle monsters stays ±11 / ±17, and the thunder stone's flash still stuns near monsters only.
- No retuning of monster stats. That belongs to `monster-balancing`.
- No cap on long frames (`t_ctrl.dt`), and no change to the 3x3 `direct_proximity_*` lists.

## Implementation Approach

Clean up first with no gameplay change (phases 1-2), so that entities can cross any boundary safely. Then change lifetimes (phase 3), add the tool
for seeing off-screen behaviour (phase 4), and only then add the chase (phase 5).

Each monster is handled in one of three ways every frame:

| Monster | Handling |
|---|---|
| near the hero | full `Monster.update()`, drawn |
| far and busy | full `Monster.update()` without starting attacks or abilities |
| far and not busy | timers only; the chosen chasers also step one cell at a time |

**Busy** means any of: fading in from a summon, sinking, knocked back, held by a black hole, vanished in a blink, stunned, in pain, playing its
death or overkill animation, fallen Undying, or a member of the sealed arena. Members also keep attacks and abilities.

## Critical Implementation Details

- **Buffer binding:** attribute pointers remember the buffer that was bound when they were set. Set the tile VAO's pointers once, right after
  uploading the static buffer, then bind a streaming buffer again. Otherwise the next pass overwrites the tiles.
- **Changes during a frame:** updates add and remove entities while the lists are being walked. Keep today's snapshot loops and membership checks.
  Every add or remove function must change both the "in the game" list and the near list at once.
- **Going far happens once:** `deactivate()` and `end_abilities_in_use()` run on the change from near to far, never per frame. During the boss
  cutscene `deactivate()` keeps running as it does today.

## Phase 1: Static tiles

### Overview

Upload each floor's tiles once. Remove everything that patches tile buffers. The game looks the same.

### Changes Required:

#### 1. Tile buffer

**File**: `utilities/instance_renderer.py`

**Intent**: Build one instance buffer for the whole floor and stop uploading tiles every frame. Delete the temp tile dictionaries, the per-tile
add/remove function, the per-layer buffers and the merge step.

**Contract**: `build_floor_tiles(base_rows, primary_rows, secondary_rows)` takes the three whole-map matrices, where a 0 cell means no tile. It
uploads the instances in the order base, primary, secondary and stores the total count and the base count. The 31-float instance layout is
unchanged. `render_level_tiles(wall_drawing_mode)` draws all instances, or only the base ones when walls are hidden, without uploading.

#### 2. Floor setup and window shifting

**File**: `utilities/entity_manager.py`

**Intent**: Call `build_floor_tiles` once when a floor is built. Delete the three far proximity tile matrices, the three `initial_*` lists, their
init functions, and the tile branches of the row/column functions.

**Contract**: `init_static_GL_buffers()` becomes the single tile upload. Also give `level_matrix`, `primary_wall_matrix` and
`secondary_wall_matrix` their new grids directly in `initialize_level_matrices`, instead of finding them with `==`.

#### 3. Debug printing

**File**: `utilities/util.py`, `main.py`

**Intent**: Remove the matrix printing helpers and their commented-out calls, which read the deleted matrices.

**Contract**: `print_matrix` and `increment_print_matrix_timer` are gone.

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`
- No deleted tile name is left: `grep -rnE "far_proximity_(level|primary_wall|secondary_wall)_matrix|initial_far_proximity|update_tile_temp_instance_buffer|merge_tile_buffers" --include=*.py main.py entities utilities gui tools` finds nothing
- Floors still build: `./venv/Scripts/python.exe tools/check_floors.py 50 --probe 20`

#### Manual Verification:

- Walls, floor, water and animated lava look the same as before on floor 1 and on a deeper floor, also at the map edges
- TAB hides and shows walls as before
- Characters, items, shadows and the HUD draw correctly after entering a second floor
- No visible slowdown on a large floor (floor 4 or 5)

**Implementation Note**: The user does all game testing. Don't launch the game. After the automated checks pass, pause for the user's confirmation
before the next phase. This applies to every phase.

---

## Phase 2: Entity lists rebuilt every frame

### Overview

Separate "in the game" from "near the hero". Remove the index and entity matrices and all row/column shifting. Gameplay stays the same: the freeze
limit and the projectile limit still apply.

### Changes Required:

#### 1. Lists

**File**: `utilities/entity_manager.py`

**Intent**: Add `all_items` and `all_projectiles` beside `all_monsters`. Rebuild the three near lists from them once per frame, after the hero has
moved. Delete the index and entity matrices, `update_far_proximity_matrices_and_lists` and everything it calls.

**Contract**:
- `rebuild_near_lists()` runs at the start of `update_all_objects_in_far_proximity()` and at the end of floor setup. It fills
  `far_proximity_character_list`, `far_proximity_item_list` and `far_proximity_projectile_list`, which keep their names until phase 6.
- `is_in_near_range(tile_index)` replaces `entity_is_in_far_proximity_matrix`: within ±11 rows / ±17 cols of `hero.tile_index`.
- Every function that creates, puts or removes a monster, item or projectile updates the "in the game" list, the cell grid and, when in range, the
  near list. Removing something that is already gone does nothing.
- Removing a monster also takes it out of `all_monsters`.
- `clear_all_lists` empties the new lists too.
- `relocate_monster` and `teleport_hero` no longer keep lists in step by hand. `teleport_hero` places the hero in one move.

#### 2. Hero tile change

**File**: `entities/characters/player.py`

**Intent**: Stop shifting the window when the hero changes tile. The 3x3 lists are still refreshed there.

**Contract**: the call at `player.py:358` is removed, and `util.get_tile_offset` with it if nothing else uses it.

#### 3. Code that relied on list order or membership

**File**: `utilities/cutscene_manager.py`, `entities/projectiles/projectile.py`, `utilities/collision_manager.py`

**Intent**: Remove the hidden assumptions. The boss must not be "the last entry", and a removed projectile must never hit anything.

**Contract**:
- `set_boss` uses the return value of `summon_new_monster`.
- Removing a projectile sets `is_destroyed`, and `projectile_vs_entity_collision` returns at once for a destroyed projectile.
- `is_active_black_hole` checks membership in `all_projectiles`, so a hole from the previous floor doesn't count.

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`
- No deleted name is left: `grep -rnE "far_proximity_(index|entity)_matrix|entity_is_in_far_proximity_matrix|update_far_proximity_matri|offset_far_proximity" --include=*.py main.py entities utilities gui tools` finds nothing
- Arena rules still pass: `./venv/Scripts/python.exe tools/check_arenas.py`
- Pathfinding still passes: `./venv/Scripts/python.exe tools/check_pathfinder.py`

#### Manual Verification:

- A normal run over floors 1-3 plays as before: fights, pickups, vases, torches, elite labels
- Running back and forth across a busy floor never crashes or shows a monster or item twice
- An arena seals, its waves arrive and it opens; Shift+B (jump to an arena) works
- The boss cutscene plays and the Iron Lich is the one that enters

---

## Phase 3: Projectiles, area damage and busy monsters

### Overview

Shots and holes stop depending on where the hero stands. Area damage reaches every monster. Monsters that are in the middle of something finish it
anywhere.

### Changes Required:

#### 1. Shot range

**File**: `entities/projectiles/projectile.py`

**Intent**: Replace the deletion at ±8 / ±14 with a maximum distance from where the shot was fired. A shot that gets there fades out without dealing
damage. An open black hole has no limit and always collapses.

**Contract**:
- `SHOT_RANGE = 960` ground px, a straight distance from the launch position, and `SHOT_PATH_LIMIT = 4 * SHOT_RANGE` for the total path, so a
  spinning whirlwind can't live forever.
- Reaching either limit sets `is_disintegrating`, with no impact, splash, shards or sound.
- The black hole ball still opens after `BLACK_HOLE_MAX_TRAVEL`.
- `repel` (thunder stone) starts both distances again from the current position.
- `leaving_far_proximity_matrix_margin` is removed from projectiles. They are removed only when destroyed.

#### 2. Area damage

**File**: `entities/projectiles/projectile.py`, `entities/characters/monster.py`, `utilities/entity_manager.py`

**Intent**: Pick targets from everything in the game, by distance to the effect instead of to the hero.

**Contract**: These loops use `all_monsters`: black hole pull, bites and collapse, necro and red orb splash, slam blast, Volatile blast, and the
Commander's `pack_around`. Vases caught in a collapse come from `all_items`, and shots fed to a hole from `all_projectiles`. The existing
living/dead/sinking filters stay.

#### 3. Busy monsters

**File**: `entities/characters/monster.py`

**Intent**: Give a far monster the full update while it is busy, so deaths, knockback, holds and arena fights finish off-screen.

**Contract**:
- `Monster.is_busy()` returns True for the states listed under "Implementation Approach".
- `update()` runs when the monster is within the freeze limit or busy. The boss cutscene still stops everyone.
- A far busy monster that isn't an arena member doesn't start attacks, abilities or noises. An attack already in progress may finish.
- The freeze-limit test is removed from the movement sub-step loop (`monster.py:572`). It is no longer needed to protect the lists.

#### 4. Update loop

**File**: `utilities/entity_manager.py`

**Intent**: Also update the far monsters that are busy and the far projectiles, without drawing them.

**Contract**: the character loop runs over near monsters plus busy ones from `all_monsters`, and the projectile loop over `all_projectiles`. Render,
light and shadow buffers get only the near ones.

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`
- Only monsters still use the hero-distance limit: `grep -rn "leaving_far_proximity_matrix_margin" --include=*.py entities utilities` lists only `entities/characters/monster.py`
- Arena rules still pass: `./venv/Scripts/python.exe tools/check_arenas.py`

#### Manual Verification:

- Throw a black hole on a group, run until it is well off-screen, come back: the monsters in it took damage, and the dead ones lie there with their loot
- A second black hole can't be opened while the first is still open off-screen, and can be afterwards
- Bolts, necro balls and Dark Bishop missiles don't disappear on screen when you run away from them
- The thunder stone still turns enemy missiles around, and they fly on and fade out
- Feeding shots to a black hole, Volatile and Undying elites, and vases work as before
- An arena opens normally when its last monster dies far from you

---

## Phase 4: Debug minimap

### Overview

`M` toggles a small live map of the floor, so off-screen behaviour can be seen before and during phase 5.

### Changes Required:

#### 1. Minimap element

**File**: `gui/gui_debug_minimap.py` (new), `utilities/gui_manager.py`

**Intent**: Draw the floor with the hero, every living monster coloured by state, projectiles, the screen rectangle and a short line of counts.

**Contract**:
- A `GuiElement` like `GuiEliteLabel`: a pygame surface turned into a texture with `get_texture`. The floor background is drawn once per floor;
  the moving parts are redrawn about 5 times a second, deleting the previous texture each time.
- It scales to fit a 360 px box at the right edge of the screen, under the cursor and above the HUD elements it overlaps.
- States: idle, awake near, awake far, busy, searching. Phase 5 splits "awake far" into chasing and waiting.
- It costs nothing while switched off, and its texture is freed when a new floor or run replaces the `GuiManager`.

#### 2. Key

**File**: `main.py`

**Intent**: Toggle it with `M`, next to the other debug keys.

**Contract**: `pygame.K_m` in `check_keyboard_events`. The on/off state survives floor changes.

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`

#### Manual Verification:

- `M` shows and hides the map; the layout, your position and the monsters match what you see
- Waking a group changes its colour, and a black hole's victims show as busy
- The map is right after moving to the next floor and after starting a new run
- No visible slowdown while it is open

---

## Phase 5: Off-screen chase and recovery

### Overview

Awake monsters come after the hero from anywhere on the floor, and far monsters recover.

### Changes Required:

#### 1. Rules

**File**: `utilities/far_rules.py` (new)

**Intent**: Hold the pure logic and the tuning numbers, importable without a window.

**Contract**:
- `NEAR_ENTER = (9, 15)`, `NEAR_LEAVE = (11, 17)`, `MAX_FAR_CHASERS = 8`, `FIELD_REBUILD_SECONDS = 0.25`.
- `distance_field(matrix, hero_cell)`: steps from every reachable cell to the hero, 4-connected. If the hero's own cell is blocked, it starts from
  that cell's open orthogonal neighbours, as `Pathfinder.get_alternative_tile` does. With none open the result is empty.
- `pick_chasers(candidates, cap)`: the shortest distance first. **On equal distance, a monster that is already chasing wins, then the lower id**,
  so the group doesn't flicker.
- `next_cell(field, cell, previous_cell, is_free)`: a free neighbour one step nearer. If all of those are taken, a free neighbour one step
  further that isn't `previous_cell`. Otherwise None (wait).
- `step_seconds(speed, from_cell, to_cell)`: from the monster's real speed, with vertical movement at 0.55 of horizontal.

#### 2. Runtime

**File**: `utilities/far_manager.py` (new), `main.py`

**Intent**: Decide who is near and who is far, choose the chasers, move them and hand them over when they arrive.

**Contract**:
- Near/far uses two limits so monsters don't flip back and forth: a monster becomes near within `NEAR_ENTER` and far beyond `NEAR_LEAVE`; in
  between it keeps its state. This replaces the freeze limit in `Monster.update`. The range is checked every frame before the monsters update.
- **Candidates:** far, living, awake, not searching, not fleeing, not busy, with a route to the hero. A monster that is still waking finishes
  waking first, off-screen.
- **Fields:** one for walkers and one for flyers, each built only when it has a candidate. Rebuilt when the hero's cell changed, at most every
  `FIELD_REBUILD_SECONDS`, and at once when arena gates open or close. Chasers are picked again at each rebuild.
- **A step** puts the monster on the centre of the next cell through the normal tile-change code. A cell holding any other living monster is taken.
- **Pauses:** nobody steps while an arena is sealed or the hero is cloaked. The whole update is skipped when the hero is dead, after a win, during
  the boss cutscene and on the way to the next floor.

#### 3. Leaving and arriving

**File**: `entities/characters/monster.py`, `utilities/monster_ai.py`

**Intent**: Make a monster leave cleanly, and arrive as if it had been chasing all along.

**Contract**:
- Going far: `deactivate()` and `end_abilities_in_use()`, once.
- Coming near: refresh its own and its neighbours' 3x3 lists and switch collisions on. If it is awake and not searching, face the next cell towards
  the hero and start the normal pathfinding at once. An idle monster is left exactly as it was.
- A newly created monster gets its near/far state from its position straight away.

#### 4. Recovery

**File**: `entities/characters/monster.py`

**Intent**: Let far monsters recover while they are out of sight, as decided.

**Contract**: `recover_far()` runs each frame for every living far monster that isn't busy. It advances weapon cooldowns, ability cooldowns, the
blink cooldown, the Warded recharge, the Iron Lich's ward recharge, and the Commander boost and flee timers. It starts nothing: no attack, summon,
blink, phase change or Commander scan.

#### 5. Arena gates, minimap and headless check

**File**: `utilities/arena_manager.py`, `gui/gui_debug_minimap.py`, `tools/check_far_monsters.py` (new)

**Intent**: Refresh the fields when gates change, show chasing and waiting monsters on the map, and check the rules without the game.

**Contract**:
- `update_monster_grids` also marks the fields as out of date.
- The minimap shows "chasing n/8" and "waiting n", with their own colours.
- `tools/check_far_monsters.py` follows `tools/check_pathfinder.py` in style and exits 1 on the first failure. On generated floors of every depth it
  checks:
  - field distances equal A* path lengths, for walkers and flyers, with gates open and closed
  - a hero on a blocked cell still gives a usable field
  - equal distances at the cap keep the monster that is already chasing
  - simulated groups never share a cell or enter a blocked one, and all reach the near range, also past an idle monster standing in a corridor
  - a monster moving between the two limits doesn't change state
  - the field and step times, printed

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`
- The chase rules pass: `./venv/Scripts/python.exe tools/check_far_monsters.py`
- Arena rules still pass: `./venv/Scripts/python.exe tools/check_arenas.py`
- Pathfinding still passes: `./venv/Scripts/python.exe tools/check_pathfinder.py`

#### Manual Verification:

- Wake a group, run several rooms away and wait: they arrive, walking towards you, spread out
- On the minimap no more than 8 chase at once, and they are the ones with the shortest walk
- Monsters don't pop in, jump or flicker at the screen edge
- During an arena fight the chasers outside stand still, and they go on after it opens
- The invisibility elixir makes off-screen chasers stop, and they don't start again by themselves
- A Warded elite that lost its shield has it back after you leave it off-screen for a while
- The boss cutscene, winning, dying and changing floors while monsters are chasing cause no errors
- Floors 4 and 5 stay smooth with a full group chasing

---

## Phase 6: Wrap-up

### Overview

Clear names, no dead code, correct documentation, one full play-through.

### Changes Required:

#### 1. Names and dead code

**File**: `utilities/entity_manager.py` and every reader of the near lists, `utilities/collision_manager.py`, `utilities/constants.py`

**Intent**: Name the lists for what they are now, and remove code that nothing calls.

**Contract**:
- `far_proximity_character_list`, `..._item_list` and `..._projectile_list` become `near_characters`, `near_items` and `near_projectiles`. Functions
  with "far_proximity" in their names are renamed to match.
- `VOLATILE_FLASH_INTERVAL` moves to `constants.py`.
- Removed: `get_entity_by_id`, `wall_hider_vs_obscuring_walls_collision` with the uncalled function around it (`collision_manager.py:16`), and `far_matrix_offset_x` / `far_matrix_offset_y` in
  `settings.py`.

#### 2. Documentation

**File**: `AGENTS.md`, `context/changes/monster-balancing/change.md`

**Intent**: Describe the new model and tell the balancing change what affects difficulty.

**Contract**:
- `AGENTS.md`: the module list (`far_rules.py`, `far_manager.py`, `gui_debug_minimap.py`, `check_far_monsters.py`), near / busy / far handling, the
  static tile buffer and its binding rule, the `M` key. Remove the description of the far-proximity matrices and tile "temp" buffers.
- `monster-balancing`: a note that off-screen chasing exists and `MAX_FAR_CHASERS` is its main knob.

### Success Criteria:

#### Automated Verification:

- All modules compile: `./venv/Scripts/python.exe -m compileall -q main.py entities utilities gui tools`
- No old name is left: `grep -rniE "far_proximity|far_matrix_offset" --include=*.py main.py settings.py entities utilities gui tools` finds nothing
- Every headless check passes: `for check in tools/check_*.py; do ./venv/Scripts/python.exe "$check" || exit 1; done`

#### Manual Verification:

- A full run from floor 1 to the boss, win or lose, without errors in `crash.log`
- The old levels and the test map still start and play from the menu

---

## Testing Strategy

### Headless checks:

- `tools/check_far_monsters.py` covers the chase rules, including ties at the cap and blocked corridors.
- The existing `check_floors`, `check_arenas`, `check_pathfinder` and `check_elites` guard what the rework touches around it.

### Manual Testing Steps:

1. After phases 1 and 2, play as usual and look for any difference. There should be none.
2. After phase 3, test the black hole: throw it, run away, come back.
3. From phase 4 on, keep the minimap open on floors 3-5. `N` skips a floor, Shift+B jumps to an arena, and `G` spawns an elite.
4. After phase 5, wake a big pack and run: watch who chases, how they pass corridors and how they arrive.

## Performance Considerations

- Rebuilding the near lists costs about 0.013 ms per frame. It replaces 0.7-1.2 ms each time the hero changes tile.
- Building the static tiles takes up to about 95 ms, once per floor on the black fade.
- Distance fields: 1-2 ms each, at most 4 times a second, and none when nothing is chasing.
- Not measured yet: a full `Monster.update()`, and the GPU cost of drawing a whole floor. The user judges both by eye on floors 4 and 5. If drawing
  the whole floor is too slow, split the static buffer into blocks and draw only those on screen.

## Migration Notes

No saved data is affected. Printed floor seeds still give the same floors, because the generator and the spawn planner don't change.

## References

- Related research: `context/changes/update-window-rework/research.md`
- Pattern for pure rules plus a runtime manager: `utilities/arenas.py`, `utilities/arena_manager.py`
- Pattern for the headless check: `tools/check_pathfinder.py`
- Pattern for the minimap element: `gui/gui_elite_label.py`
- The decision that phase 3 reverses: `context/archive/2026-12-03-combat-changes/plan.md:274`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Static tiles

#### Automated

- [x] 1.1 All modules compile — c702a24
- [x] 1.2 No deleted tile name is left — c702a24
- [x] 1.3 Floors still build — c702a24

#### Manual

- [x] 1.4 Walls, floor, water and lava look the same, also at the map edges — c702a24
- [x] 1.5 TAB hides and shows walls as before — c702a24
- [x] 1.6 Characters, items, shadows and the HUD draw correctly after entering a second floor — c702a24
- [x] 1.7 No visible slowdown on a large floor — c702a24

### Phase 2: Entity lists rebuilt every frame

#### Automated

- [x] 2.1 All modules compile — 07243c7
- [x] 2.2 No deleted name is left — 07243c7
- [x] 2.3 Arena rules still pass — 07243c7
- [x] 2.4 Pathfinding still passes — 07243c7

#### Manual

- [x] 2.5 A normal run over floors 1-3 plays as before — 7528755
- [x] 2.6 Running back and forth never crashes or shows anything twice — 7528755
- [x] 2.7 An arena seals, its waves arrive and it opens; Shift+B works — 7528755
- [x] 2.8 The boss cutscene plays and the Iron Lich is the one that enters — 7528755

### Phase 3: Projectiles, area damage and busy monsters

#### Automated

- [x] 3.1 All modules compile — 7528755
- [x] 3.2 Only monsters still use the hero-distance limit — 7528755
- [x] 3.3 Arena rules still pass — 7528755

#### Manual

- [x] 3.4 A black hole left off-screen deals its damage — 7528755
- [x] 3.5 A second black hole can't be opened while the first is still open off-screen — 7528755
- [x] 3.6 Shots don't disappear on screen when you run away from them — 7528755
- [x] 3.7 The thunder stone still turns enemy missiles around — 7528755
- [x] 3.8 Fed holes, Volatile and Undying elites, and vases work as before — 7528755
- [x] 3.9 An arena opens normally when its last monster dies far from you — 7528755

### Phase 4: Debug minimap

#### Automated

- [x] 4.1 All modules compile — 806f2dc

#### Manual

- [x] 4.2 M shows and hides a map that matches what you see — 806f2dc
- [x] 4.3 Woken groups and a black hole's victims change colour — 806f2dc
- [x] 4.4 The map is right after a floor change and a new run — 806f2dc
- [x] 4.5 No visible slowdown while it is open — 806f2dc

### Phase 5: Off-screen chase and recovery

#### Automated

- [x] 5.1 All modules compile — d4743f6
- [x] 5.2 The chase rules pass — d4743f6
- [x] 5.3 Arena rules still pass — d4743f6
- [x] 5.4 Pathfinding still passes — d4743f6

#### Manual

- [x] 5.5 A woken group arrives from off-screen, walking towards you, spread out — d4743f6
- [x] 5.6 No more than 8 chase at once, the ones with the shortest walk — d4743f6
- [x] 5.7 Monsters don't pop in, jump or flicker at the screen edge — d4743f6
- [x] 5.8 Chasers wait during an arena fight and go on after it — d4743f6
- [x] 5.9 The invisibility elixir stops off-screen chasers — d4743f6
- [x] 5.10 A Warded elite gets its shield back off-screen — d4743f6
- [x] 5.11 Cutscene, win, death and floor change during a chase cause no errors — d4743f6
- [x] 5.12 Floors 4 and 5 stay smooth with a full group chasing — d4743f6

### Phase 6: Wrap-up

#### Automated

- [x] 6.1 All modules compile — 89fc97c
- [x] 6.2 No old name is left — 89fc97c
- [x] 6.3 Every headless check passes — 89fc97c

#### Manual

- [x] 6.4 A full run from floor 1 to the boss without errors in crash.log — 89fc97c
- [x] 6.5 The old levels and the test map still start and play — 89fc97c
