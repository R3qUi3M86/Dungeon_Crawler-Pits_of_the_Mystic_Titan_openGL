# Room Prefab Floors — Plan Brief

> Full plan: `context/changes/room-prefab-floors/plan.md`

## What & Why

Roadmap S-07 (MS-08): five generated floors, built from hand-made ASCII room pieces, replace handmade levels 1-3, and the handmade boss floor ends
the run. Random monsters and loot already differ per run, but the maps are still the same once learned.

## Starting Point

The spawn planner and arena rules already work on any map. What ties the game to its four levels is that floors are picked by index and identified
by comparing maps. The wall sprite picker was the open risk: headless tests showed that joints of wall and floor are always safe, while liquid
against wall corners can crash the level load.

## Desired End State

"Floor 1" starts a run of five different floors and then the boss. Every floor has a main path, a few side rooms and sometimes a loop. Both weapons
lie in rooms the hero must cross. A printed seed brings a floor back. The old levels stay playable as unranked practice.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Run | 5 generated floors + boss, one constant (at least 4 generated) | Agreed 2026-12-13; easy to change after play-testing |
| Assembly | Coarse grid with carved 3-wide corridors | Pieces of any size fit; the prototype gave 75 of 75 connected floors |
| Route | Main path + 1-3 side rooms, at most one loop | Exploring is a choice, and nobody gets lost without a minimap |
| Floor size | 5, 6, 7, 8, 9 rooms | Grows from about level 1 to about level 2 in size |
| Pieces | About 24, mirrored left to right, no repeat per floor | Enough for a run of about 35 rooms |
| Weapon rooms | Crossbow floor 2, Necrolight floor 4, can't be bypassed | Missing a weapon would remove a third of the build choices |
| Necrolight | Lies in its arena and can be taken as the waves start | Keeps the fight the user tuned for the old shrine |
| Arenas | 60% on floors 2, 3 and 5, always on 4, never on 1 | Less predictable than one per floor |
| Monsters | 10, 25, 45, 60, 75 | The user wants more pressure on deeper floors |
| Elite tiers | Stretched: 1-2, 2-3, 3-5, 4-7, 6-9; up to 3 champions (T7+) from floor 5 | With one champion per floor, nearly all of floor 5's elites would be T6 |
| Monster HP scaling | Left to `monster-balancing` | Numbers get tuned once, on real floors |
| Menu | Floor 1, Boss floor, Old level 1-3, Test map; `N` skips a floor | Everything stays reachable without ten buttons |

## Scope

**In scope:**
- a current-floor object, the piece format and set, the generator, `tools/check_floors.py` with the real sprite picker;
- the six-floor run, spawn table, elite curve, start menu and skip key;
- arenas on generated floors, and docs.

**Out of scope:**
- monster stat scaling, a minimap, shared seeds, new art;
- changes to the boss floor, upgrades, shop or score formula;
- deleting the old levels or clearing the saved best runs.

## Architecture / Approach

`run_state` (which floor is next) → `floors.build_floor()` → a handmade floor from `level.py`, or `floor_generator.generate()` with `pieces.py` →
`level_painter.current_floor` → the existing painting, spawn planning and arena code. The generator is pure and seeded. Arena gates aren't authored:
they follow from the doorways the generator opened.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Current floor object | Same game, no map comparisons | A missed reference breaks music or the cutscene |
| 2. Pieces and generator | Checked floors as ASCII, 13 pieces | Floors sprawl, with long corridors |
| 3. The six-floor run | First playable version, with pathfinding grids shared between monsters | 75 monsters: ammo and difficulty |
| 4. Arenas from pieces | Sealed rooms on generated floors | Gates in the wrong cells |
| 5. Full piece set and wrap-up | About 24 pieces, tuning, docs | Rooms that pass the checks but are dull |

**Prerequisites:** `arena-encounters` merged to `main`, and a new branch for this change.
**Estimated effort:** about 6-7 sessions, with a play-test after every phase.

## Open Risks & Assumptions

- The steeper monster numbers give about 215 per run before the extra shrine waves. Runs may take longer than the 25-minute target; Phase 5 tunes this.
- Floors 4-5 may still feel easy per monster until `monster-balancing`.
- Lava rooms from floor 3, and the music order Docks, Dungeons, Crater, Docks, Dungeons, are defaults the user accepted with the outline.
- Best runs from four-floor runs stay in the same table as six-floor runs.
- Old levels 2 and 3 get slightly weaker elites through the shared curve.

## Success Criteria (Summary)

- Every run has different floors, and the exit can always be reached.
- The floors look as clean as the handmade ones, and no layout crashes the game.
- Both weapons are found in every run, and the boss still ends it.
