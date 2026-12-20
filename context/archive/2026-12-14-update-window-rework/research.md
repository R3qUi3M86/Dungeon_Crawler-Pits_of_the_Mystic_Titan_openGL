---
date: 2026-12-15T00:00:15+01:00
researcher: Michal Rolski
git_commit: b0487ce539bb5e21fcc940a4cbecf90b26f6ced6
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Rework the update window so the world stays alive outside it"
tags: [research, codebase, entity_manager, instance_renderer, monster, monster_ai, projectile, black-hole, pathfinding, performance]
status: complete
last_updated: 2026-12-15
last_updated_by: Michal Rolski
last_updated_note: "Added the decided scope for the matrices and lists"
---

# Research: Rework the update window so the world stays alive outside it

**Date**: 2026-12-15T00:00:15+01:00
**Researcher**: Michal Rolski
**Git Commit**: b0487ce539bb5e21fcc940a4cbecf90b26f6ced6 (local, not pushed yet, so references are plain paths)
**Branch**: main
**Repository**: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL

How sure each claim is:

- **Confirmed**: read in the code. This is the default when nothing is marked.
- **Measured**: timed or simulated headlessly, with no window or OpenGL.
- **Inferred**: reasoned, not observed. The game was not launched for this research.

## Research Question

From `change.md`:

- Is the moving update window (far proximity index matrix, direct proximity matrices, lists inside matrix cells) the wrong optimisation?
- Monsters freeze outside it. Could they keep roaming, a whole cell at a time and without animation?
- The black hole, and maybe arrows, do 0 damage outside it. Why?
- Monsters should keep their aggro.
- Propose a rework of the update window or engine if one is needed.

## Summary

1. **There are three limits around the hero, not one.** Projectiles are deleted beyond ±8 rows / ±14 cols, monsters freeze beyond
   ±9 / ±15, and the window (the update and render lists) ends at ±11 / ±17. The screen shows ±7.5 / ±13.3.
2. **The black hole does 0 damage because it is deleted.** Past 8 rows or 14 cols it is removed without collapsing, and the collapse
   is what deals its damage. Keeping monsters updated everywhere would not fix this on its own.
3. **Bolts have the same limit.** They vanish about one tile past the screen edge. Anything they can still reach is live and takes damage.
4. **Aggro is already kept, but it doesn't look like it.** A frozen monster stays awake, but loses its path and attack. When it thaws it
   walks on in its old facing, often not towards the hero.
5. **The window is worth replacing because of its complexity and the frozen gameplay, not its frame time.** About 600 lines maintain
   five matrices. Nothing else reads four of them, and only the corners of the fifth are used.
6. **Off-window movement can't be added safely on top of it.** The lists only follow the hero's movement. A monster that crosses the
   edge by itself leads to a `ValueError` crash (measured).
7. **The 3x3 `direct_proximity_*` lists and the whole-map `all_entity_matrix` are sound.** Keep both. They already work anywhere on the map.

**Recommendation:** replace the matrices with a simple per-frame range selection, let projectiles live until they finish, and give far
monsters a cheap cell-at-a-time chase that follows one shared distance field. See [Proposed design](#proposed-design).

## Detailed Findings

### The three limits

Tiles are 48x48 px (`utilities/level_painter.py:12`).

| Limit | Rows | Cols | Source | Beyond it |
|---|---|---|---|---|
| Screen | ±7.5 | ±13.3 | `settings.py:12-13` | not visible |
| Projectiles | ±8 | ±14 | `entities/projectiles/projectile.py:664` | deleted, whatever their state |
| Monster activity | ±9 | ±15 | `entities/characters/monster.py:1820` | `deactivate()` every frame |
| Window (23x35 cells) | ±11 | ±17 | `utilities/entity_manager.py:451`, `settings.py:22-23` | not in any update or render list |

The gap between ±9/±15 and ±11/±17 is deliberate: it stops monsters from walking out of the window and corrupting the lists
(`context/archive/2026-12-03-combat-feel/research.md:211`).

### Black hole and other projectiles

- `projectile.py:264-267` runs at the end of every projectile update. Past ±8/±14 it removes the projectile. The comment on the black
  hole says it "vanishes without collapsing".
- The damage is dealt once, in `collapse_black_hole` (`projectile.py:531-587`), at the end of the 4 s hold. A base hole has no damage
  over time: `black_hole_bite` needs its upgrade card. So a deleted hole has dealt nothing.
- Inferred: after a full-range vertical throw, about 2 s of walking away is enough to delete it.
- This was an accepted decision at the time (`context/archive/2026-12-03-combat-changes/plan.md:274`). This change reverses it.
- The pull, bite and collapse loops pick targets from `far_proximity_character_list` (`projectile.py:475, 508, 541`), and smashed vases
  from the item list (`:580`). These must change too if holes live off-window.
- A necro ball or red orb that impacts on the frame it crosses the limit loses its splash, because the splash would run one update later.

Other effects that miss off-window monsters:

| Effect | Source | Problem |
|---|---|---|
| Volatile elite blast | `entity_manager.py:1133` | the fuse always ticks, but it only hits listed monsters |
| Thunder stone flash stun | `entity_manager.py:1330` | listed monsters only |
| Win auto-kill | `cutscene_manager.py:123` | off-window monsters survive |
| Boss cutscene deactivation | `cutscene_manager.py:119` | listed monsters only; harmless while the others are frozen |
| Commander boost and flee | `monster.py:1424` | listed monsters only |

**Damage to a monster that isn't updating** takes effect at once: health, kill count, gold drop and death affixes
(`monster.py:959-1037`). These need `update()`: the death animation, `is_dead` / `is_corpse`, the Lich Eye drop, removal of an
overkilled Bishop, knockback, stun, and an Undying elite rising again.

### Monsters and aggro

- **Losing aggro:** nothing based on distance does it. Only the invisibility elixir does (`entity_manager.py:1292`), and it already covers
  the whole floor.
- **Freezing** (`monster.py:1796-1806`): speed 0, collisions off, attack cancelled, weapon put on cooldown, path dropped. The awake
  state is kept. All timers pause.
- **Thawing:** the monster roams on in its old facing until its turn timer runs out or it bumps into something. A monster woken by sight
  has that timer set to 50 units, about 42 s (`monster.py:1070-1079`).
- **Idle monsters stand still and turn**, even inside the window. They don't roam today.
- **Waking by noise:** every attack, the hero's or a monster's, wakes every idle monster in the window, through walls
  (`entity_manager.py:1369`, called from `combat_manager.py:42, 69, 80, 94, 106`).
- **Animation carries game logic:** strikes, the end of pain, death and the summon fade all complete inside animation functions
  (`monster.py:776-847`). A simulation without animation can't handle a monster in any of those states.

### Pathfinding cost (measured)

The frame budget at 60 fps is 16.7 ms.

| Depth | Monsters avg / max | A* from beyond the margin, avg / p95 / max | One BFS from the hero over the whole floor, avg / max |
|---|---|---|---|
| 1 | 10 / 12 | 1.3 / 2.9 / 4.5 ms | 0.64 / 1.1 ms |
| 3 | 41 / 49 | 2.5 / 6.5 / 9.6 ms | 1.1 / 1.5 ms |
| 5 | 70 / 82 | 3.7 / 10.4 / 18.1 ms | 1.4 / 2.1 ms |

- One A* search per far monster could cost a whole frame. Nothing limits how many run in one frame.
- One BFS distance field serves every walker. Flyers need a second, because they cross liquid and pits (`level_painter.py:183-204`).
- The field only has to be rebuilt when the hero changes tile or an arena gate opens or closes, and it can be rate-limited.
- Stepping 82 monsters one cell each takes about 0.05 ms if all of them move in the same frame (simplified stand-in).

### Cost of the window itself (measured)

| Operation | Time |
|---|---|
| Window shift when the hero changes tile, straight / diagonal | avg 0.67 / 1.21 ms, p99 1.2 / 2.1 ms |
| Range filter over 154 entities (the simplest replacement) | 0.013 ms |
| Reading the window's cells out of `all_entity_matrix` | 0.021 ms |
| Item buffer with one `np.hstack` per item, 13 / 51 items, every frame | 0.10 / 0.39 ms; plain lists 0.02 / 0.07 ms |

- The average window holds 3-10 monsters and 11-18 items, so the window does avoid full updates of most of a deep floor.
- Not measured: the full `Monster.update()` and all GPU time.

### What each structure is for

| Structure | Who reads it | Verdict |
|---|---|---|
| `far_proximity_index_matrix` | only its corners, in `entity_is_in_far_proximity_matrix` (`entity_manager.py:1389`) | replace with a range test |
| `far_proximity_level / primary_wall / secondary_wall_matrix` | nobody (debug prints only) | delete once tiles are static |
| `far_proximity_entity_matrix` | nobody; its cells are the same lists as in `all_entity_matrix` | delete |
| `initial_far_proximity_*` lists | the first tile upload | delete |
| `far_proximity_character / item / projectile_list` | update, render, combat, labels, cutscene | keep the names, build them once per frame |
| `direct_proximity_*` (3x3 around each entity) | collisions | keep |
| `all_entity_matrix` | everything above | keep; it is the single source of truth |

### Tiles

- Nothing changes a tile after the floor is painted. Lava is animated by a shader time value, TAB only picks which tiles to draw, and
  arena fields never touch tiles.
- A tile's depth comes from its map position, not from the hero.
- The whole visible tile buffer, up to 196 KB, is uploaded again **every frame**, changed or not (`instance_renderer.py:308-314`).
- A whole floor is 4,600-10,900 tile instances, 0.55-1.3 MB. Building it once takes 68 ms on average, 95 ms at most, during the black fade
  (measured). Drawing it all in one call should be cheap (inferred; check on the real GPU).
- **Trap:** the draw functions never bind a buffer, they write into whichever one was bound last (the only binds are
  `instance_renderer.py:155-168`). A static tile buffer needs its own bind, and the streaming buffer must be bound again afterwards.
  Otherwise the next pass overwrites the tiles.

### Bugs found on the way

| Bug | Status | Note |
|---|---|---|
| A projectile that jumps from inside ±8/±14 to outside the window in one update leaves the cell grid but stays in the list, so the next update raises `ValueError` | code path confirmed; inferred to need a frame of about 95 ms+ for a piercing bolt | `entity_manager.py:1361-1366`; `dt` has no cap (`t_ctrl.py`) |
| A monster that enters the window by itself crashes the list later | measured; unreachable today because of the freeze limit | the main reason not to build on the current lists |
| A window with no wall overlays at all confuses the matrices, which are compared with `==`, and raises `IndexError` | measured; never hit on sampled floors | a very large open room could trigger it |
| A vase that slides out of the window is listed twice later | inferred, rare | items have no safety gap |
| Removed projectiles stay in neighbours' 3x3 lists, and the hit test doesn't check `is_destroyed` | code path confirmed, effect inferred | `collision_manager.py:180-205` |

The first four disappear with the matrices. The last needs its own one-line check.

Map edges, corners, diagonals and maps smaller than the window were tested with 18,000 random steps and behave correctly (measured).

## Proposed design

### Overview

```
all_entity_matrix (whole map)      the truth: which entity is in which cell
        |
        |  once per frame: pick what is in range of the hero
        v
near lists (same names as today)   full update + draw
busy monsters anywhere             full update, not drawn when out of range
far awake monsters                 one cell at a time along a shared distance field
far idle monsters                  nothing (or a slow roam, see the open questions)
```

**The key rule: a far monster that is busy gets the full update.** Busy means any of:

- dying, sinking, knocked back, stunned, in pain, or fading in from a summon
- held by a black hole, or close enough to an open one to be pulled
- a fallen Undying
- a member of the sealed arena

This avoids writing a second version of death, knockback or elite logic. Few monsters are busy at once, so the cost stays small. It should
work off-window because collisions read the whole-map grid (inferred). It also removes the arena stall, where a frozen member keeps the
gates shut until the hero comes near.

### Far chase

- Only awake, living monsters that aren't searching take part. Distance never ends their aggro.
- Each has a step timer based on its speed. Vertical speed is 0.55 of horizontal, so a base Ettin covers about 3.0 cells/s east-west but
  only 1.65 north-south.
- It moves to the neighbouring cell with the lowest distance to the hero, if no living monster is in it.
- No attacks, abilities, sounds or animation. An attack would also wake the whole window.
- When it comes back in range, it is placed on its cell centre facing along the field, so it arrives **chasing** instead of walking in its
  old direction. This is also the fix for aggro that seems lost.
- The switch happens off-screen, with a gap between the "go far" and "go near" limits so monsters don't flip back and forth.
- It must stop during the boss cutscene and after a win, and respect sealed gates. The gates are already closed in the pathfinding
  matrices, and `arena_manager.is_shut_out` covers monsters left outside.

### Projectiles

- Replace the ±8/±14 deletion with: live until impact, or until a maximum flight distance.
- Black holes live until they collapse, wherever the hero is.
- Area damage picks targets from `all_monsters` within its radius instead of the window list. That covers the black hole, splashes,
  the Volatile blast, the slam blast and the thunder stone.
- `is_active_black_hole` uses list membership to mean "still in the game" (`projectile.py:591`). It needs a real flag, or the hero could
  open a second hole.

### Options considered

| Option | Size | Risk | Verdict |
|---|---|---|---|
| A. Only remove the matrices: static tiles, near lists rebuilt each frame | about -600 / +80 lines | low to medium | the base for the rest, but fixes no gameplay |
| **B. A + projectile lifetime + far chase** | A plus about 150-250 lines | medium | **recommended** |
| C. Fully update everything every frame, cull only drawing | least new code after A | high | `Monster.update()` for 80+ monsters is unmeasured, far A* can take 18 ms, attacks and sounds would come from the whole floor |

### Suggested phases

Each phase can be play-tested on its own.

1. **Static tiles.** One tile buffer per floor. Delete the three tile matrices. No gameplay change.
2. **Near lists from a range test.** Delete the index and entity matrices and the row/column code. No gameplay change; the freeze limit
   stays for now.
3. **Projectile lifetime and area damage**, plus the busy rule. Fixes the black hole.
4. **Far chase** with the shared distance field, and the facing fix on arrival.
5. **Optional:** far idle roaming, and waking rules if the chase turns out too strong.

Phase 3 comes after phase 2 because a busy monster can be pushed across the window edge, which is unsafe with today's lists.

## Code References

- `utilities/entity_manager.py:361-414` - per-frame update and render lists
- `utilities/entity_manager.py:435-942` - the window shifting code to delete
- `utilities/entity_manager.py:945` - moves an entity between cells, never touches the near lists
- `utilities/entity_manager.py:1059` - `relocate_monster`, an existing workaround for that
- `utilities/entity_manager.py:1369` - attacks wake every idle monster in the window
- `entities/projectiles/projectile.py:264-267, 664` - the deletion limit
- `entities/projectiles/projectile.py:531-587` - the collapse
- `entities/characters/monster.py:370-416` - `Monster.update` and the freeze
- `entities/characters/monster.py:577-589` - a monster changing cells
- `entities/characters/monster.py:1796-1825` - `deactivate` and the freeze limit
- `utilities/monster_ai.py:80-117` - facing and roaming decisions
- `utilities/pathfinder.py` - shared grids the distance field can sit next to
- `utilities/instance_renderer.py:271-320` - tile buffers and the per-frame upload
- `utilities/arena_manager.py:97-109, 194, 210` - gate checks, wave clear and who gets locked in
- `utilities/cutscene_manager.py:102` - takes the boss as the last entry of the character list; use the return value of
  `summon_new_monster` instead

## Architecture Insights

- **The grid was the good idea, the window around it wasn't.** `all_entity_matrix` plus 3x3 neighbour lists is a normal spatial grid. The
  far proximity matrices copy part of it and then have to be kept in step by hand.
- **One list means three things:** "near the hero", "gets updated" and "still in the game". Most of the hazards come from that.
- **Rules to keep in any rework:**
  - Every monster, item and projectile is in exactly one cell of `all_entity_matrix`. The hero is in none.
  - Entities can be added or removed in the middle of a frame. The update loops rely on snapshots plus a membership check.
  - Player shots are tested both when the shot moves and when the monster moves. Both are needed.
  - Removed monsters stay in `all_monsters`, so whole-map loops must skip the dead.
  - Lights are capped at 100 (`lighting.py:30`), so lights and shadows must still get only the near lists.
- **The freeze is the game's only leash.** The hero (speed 3.5) outruns a base Ettin (2.4) and Bishop (1.5), but not a Swift Ettin boosted
  by a Commander (about 4.2). With a far chase, monsters woken on a deep floor will keep arriving.

## Historical Context (from prior changes)

- `context/archive/2026-12-03-combat-changes/plan.md:274` - a hole that leaves the window "simply vanishes"; chosen on purpose
- `context/archive/2026-12-03-combat-feel/research.md:208-212` - the freeze limit protects the lists from corruption
- `context/archive/2026-12-11-arena-encounters/plan.md:25-28` and `plan-brief.md:32` - waves spawn inside the active range so there are
  "no frozen monsters"
- `context/archive/2026-12-13-room-prefab-floors/plan.md:523-528` - shared A* grids; "only objects near the hero are updated" was the
  performance assumption
- `context/changes/monster-balancing/change.md` - still open. A far chase changes difficulty, so balance after this change

## Related Research

- `context/archive/2026-12-03-combat-feel/research.md`
- `context/archive/2026-12-09-elite-monsters/research.md`

## Open Questions

Decisions for planning:

1. **How hard should the far chase be?** Recommended: no limit on aggro, as asked, but a cap on how many monsters chase from off-screen at
   once, easy to tune. Alternatives: no cap, or monsters give up after a time.
2. **Should far idle monsters roam?** Idle monsters stand still even near the hero today, so roaming only off-screen would be odd and could
   bring monsters into arena rooms before they seal. Recommended: leave it out at first.
3. **How far should bolts fly?** If they fly until they hit something, the hero can snipe monsters that can't be seen. Recommended: a
   maximum distance a little past today's limit for all normal shots, and no limit for an open black hole.

To check while implementing:

4. The cost of a full `Monster.update()`, and of drawing a whole floor's tiles, on the real machine.
5. Whether a far monster that blocks a corridor cell makes others queue forever. They may need to try the second-best cell.

## Follow-up Research 2026-12-15: matrices and lists (decided scope)

The user decided that this cleanup is part of the rework. It refines phases 1-3 of the proposed design.

**Delete**

- All five matrices: `far_proximity_index_matrix`, `far_proximity_level_matrix`, `far_proximity_primary_wall_matrix`,
  `far_proximity_secondary_wall_matrix`, `far_proximity_entity_matrix`.
- The three `initial_far_proximity_*` lists.
- The three tile matrices and the `initial_*` lists can only go together with the static tile buffer (phase 1): shifting them is what
  tells the renderer which tiles to add or remove. The index and entity matrices go in phase 2.

**Split the three meanings of the `far_proximity_*_list` lists**

| Meaning | Holds it after the rework |
|---|---|
| still in the game | `all_monsters` (exists), `all_items` and `all_projectiles` (new) |
| near the hero: drawing, lights, labels | near lists, rebuilt from scratch every frame |
| gets a full update | a rule: near the hero, or busy |

- `all_monsters` keeps monsters that were removed from the game (`entity_manager.py:1074`). Prune it or check for that.
- The near lists can keep their old names at first, so the code that reads them doesn't all change at once.
- Area damage searches `all_monsters` by radius, and `all_items` for vases.

**Keep**

- `effect_list`, `thunder_waves` and `pending_blasts`: plain lists of short-lived things, not tied to the window.
- `VOLATILE_FLASH_INTERVAL`, but move it out of the lists to the other constants.
