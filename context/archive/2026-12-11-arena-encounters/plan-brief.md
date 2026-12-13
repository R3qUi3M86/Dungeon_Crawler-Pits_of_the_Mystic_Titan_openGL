# Arena Encounters — Plan Brief

> Full plan: `context/changes/arena-encounters/plan.md`

## What & Why

Roadmap S-06 (MS-07): rooms that seal behind the hero and only reopen when every monster inside is dead. Arenas push the new combat into close-quarters fights with no retreat. They are also a safe way to put more monsters in front of the hero, because the engine only updates things near the player.

## Starting Point

Nothing in the game can block a passage at runtime, and the maps have no notion of rooms. Rebuilding wall tiles at runtime would glitch: the sprites depend on neighbours and the map strings are shared. Each monster also caches its own A* grid. Available to build on: the seeded spawn planner, the elite rolls, a summon flash and summon flow, the ward bubble's procedural-shader pattern, and the narrator text line.

## Desired End State

The Level 2 exit room and the Level 3 Necrolight shrine are empty arenas in every run. Once the hero is 2 tiles inside, a shimmering energy curtain rises on every doorway. Monsters are summoned on the far side in waves, one after the other: 5-9 on L2 (2 waves), 18-27 on L3 (3 waves). They come out of the floor's monster budget, so the floor total stays the same. Nothing crosses the curtain: no bodies, no projectiles, no line of sight, no paths. When the last monster inside dies, the curtain sinks and gold, a flask and ammo burst out at the room centre.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Room definition | Hand-marked data: a seed cell and straight gate runs; the room is found by flood fill | Exact, no detection bugs, and the same shape S-07 room pieces can carry |
| Seal look | New shader force field (effect 10) | No door art exists, and a curtain reads clearly as magic; tiles stay untouched |
| Blocking | The field's own collision, projectile, LOS and pathfinding rules on gate cells | Avoids re-tiling and item-collider gaps; easy to restore |
| Monster source | The planner keeps the room empty; summoned waves | Classic arena moment, and no monsters frozen or wandering before the seal |
| Trigger | Hero 2+ tiles inside (Chebyshev distance from every gate) | The field never appears on top of the hero, and peeking in doesn't trigger it |
| Kill set | Every alive monster inside at the seal, plus waves, plus their summons; a fallen Undying counts as alive | Matches "every monster inside is dead" |
| Field blocks | Everything, both ways | A closed box: no sniping in, no cheesing out |
| Doorway occupied at seal | The monster is moved to the nearest free room cell and joins the set | The seal is always immediate and nothing gets stuck in the field |
| Placement | L2 exit room and L3 shrine, every run | Both already read as rooms; guaranteed to play-test |
| Wave size | Per arena `waves` + `wave_bonus`; wave k = pack roll + bonus + k. L2: 2 waves, 5-9 total; L3: 3 waves, 18-27 total (today the shrine holds ~26) | Keeps L3's big shrine fight; explicit numbers to tune |
| Floor budget | Arena monsters are subtracted from the floor's monster roll | The floor total is unchanged and the rest of the map isn't crowded (measured: L3 outside ~37 vs ~34 today) |
| Wave spawn spots | Far side, at least 5 tiles from the hero, inside the update margin | Fair and readable, and no frozen monsters |
| HUD | Toasts only ("The way is sealed", "Arena cleared") | Minimal HUD work (user choice) |
| Reward | Loot burst at the centre: gold 20+15×depth, a flask, ammo for owned ranged weapons | The risk pays off and feeds the gold shop |

## Scope

**In scope:**
- arena data for L2 and L3, the pure `arenas.py` module and `tools/check_arenas.py`;
- planner exclusion of arena rooms;
- `arena_manager.py` (seal, waves, clear), field blocking for every system, wave monsters arriving through the existing summon flow;
- the shader curtain, toasts, sounds, the loot burst;
- debug keys B (kill the arena's monsters) and Shift+B (teleport into the nearest arena).

**Out of scope:**
- arenas on L1, L4 and the test map, and any per-run chance;
- room auto-detection, new art, runtime tile edits;
- a HUD counter, monster rebalancing, light from the field, a leash AI for monsters left outside.

## Architecture / Approach

- `level.py` `LEVEL_ARENAS` → `arenas.room_cells` → `spawn_planner.plan_floor(arenas=...)`, which excludes rooms and gates and returns the wave plans.
- `entity_manager.generate_random_spawns` → `arena_manager.setup_floor`. The manager ticks every frame after the entity update.
- On seal it, in order:
  1. builds the kill set;
  2. moves doorway monsters inside;
  3. blocks the pathfinding matrices and patches every monster's grid nodes;
  4. wakes the members;
  5. schedules the waves.
- Collision, projectiles, line of sight and landing-tile checks ask `arena_manager.is_field_cell` / `tile_allowed_for`.
- The renderer draws one effect-10 instance per gate after the ward bubble.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Arena data and pure logic | Validated arenas, empty rooms, wave plans, headless check | Planner change shifting L2/L3 layouts (expected; old seeds no longer replay) |
| 2. Seal, blocking, waves, clear | A full arena loop with an invisible field, sounds, toasts, debug keys | Push-out edge cases (dash, knockback, pulls) and stale per-monster grids |
| 3. Force-field visual | A shader curtain that rises, shimmers and sinks | Depth ordering against walls and characters; shader compile errors |
| 4. Clear reward and wrap-up | Loot burst, docs, S-07 roadmap note | Reward size against shop prices |

**Prerequisites:** none (S-06 has none; S-02's planner and S-05's elites are in place).
**Estimated effort:** about 4 sessions, one per phase, each play-tested by the user.

## Open Risks & Assumptions

- The L2 exit room is small (63 cells, about 5 rows), so wave spots will often use the relaxed distance steps.
- L2 outside the arena drops from ~24 to ~18 monsters, because its exit room used to be almost always empty; that is the price of a budget-neutral floor.
- L3 waves of up to 10 need a wider pack radius when spawning; `check_arenas` covers it.
- An arena monster more than 9 rows or 15 columns from the hero freezes until the hero comes closer, like any other monster (the L3 shrine is 19 rows by 27 columns, the L2 room 22 columns wide). Chasing makes this rare; it is accepted.
- Thunder stone and black hole area effects aren't clipped by the field (bodies are), by design.
- Sound picks (Heretic `DORCLS`/`DOROPN`) are first guesses, and the user may swap them.

## Success Criteria (Summary)

- Entering either arena seals it reliably, and nothing gets in or out until every monster inside is dead.
- The fight reads clearly: a curtain on the doorways, waves arriving away from the hero, toasts and sounds at the seal and the clear.
- Clearing pays out at the room centre, and runs, scores and other floors behave as before.
