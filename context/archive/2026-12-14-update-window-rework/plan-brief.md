# Update Window Rework — Plan Brief

> Full plan: `context/changes/update-window-rework/plan.md`
> Research: `context/changes/update-window-rework/research.md`

## What & Why

The game only updates what is close to the hero. Outside that window monsters freeze, and shots and black holes are deleted before they can do
damage. This change replaces the window with something simpler and keeps the world alive off-screen: holes finish, and awake monsters keep coming.

## Starting Point

About 600 lines keep five matrices and three lists in step with the hero by hand. Almost nothing else reads the matrices, and a monster that
crossed the window edge by itself would crash the game. The whole-map grid and the 3x3 neighbour lists are sound and stay.

## Desired End State

You can throw a black hole, run away, and find its victims dead when you come back. Monsters you woke keep hunting you across the floor and arrive
chasing, not staring at a wall. The `M` key shows all of it on a small debug map.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
|---|---|---|---|
| Window matrices | Delete all five | Nothing needs them once tiles are static and lists are rebuilt | Research |
| Near lists | Rebuilt every frame | 0.013 ms, and a mistake can't outlive one frame | Research |
| Finding the hero from afar | One shared distance field | 1-2 ms for everyone, against up to 18 ms per monster | Research |
| Off-screen chasers | At most 8, aggro never lost | Keeps a deep floor from arriving all at once | Plan |
| Who chases | Shortest walk; on a tie, whoever is already chasing | Pressure makes sense and the group doesn't flicker | Plan |
| Shot range | 960 ground px from where it was fired | Shots stop vanishing as you move, but unseen rooms can't be sniped | Plan |
| Idle monsters | Don't roam | Keeps packs and arenas as designed | Plan |
| Sealed arena | Chasers outside wait where they are | No crowd at the door after a hard fight | Plan |
| Off-screen recovery | Shields and cooldowns keep running | Hit and run on elites stops working | Plan |
| Crowding | One monster per cell, go around | They arrive spread out | Plan |
| Test aids | Headless check and a live debug minimap | Off-screen behaviour can't be judged by eye otherwise | Plan |

## Scope

**In scope:** static tiles, entity lists, projectile lifetime, area damage, busy monsters off-screen, the chase, recovery, the minimap, `AGENTS.md`.

**Out of scope:** idle roaming, off-screen attacks, monsters giving up, wake-up range, monster stats (that is `monster-balancing`).

## Architecture / Approach

The whole-map grid and three "in the game" lists are the truth. Every frame each monster is handled in one of three ways:

- **near** the hero: full update and drawn
- **far and busy** (dying, knocked back, held by a hole, in your sealed arena): full update, not drawn
- **far otherwise**: timers only; the 8 chosen chasers also move cell by cell

The chase rules go in a pure module (`far_rules.py`) with a runtime manager (`far_manager.py`), like the arenas.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Static tiles | Tiles uploaded once per floor | A wrong buffer binding garbles the tiles |
| 2. Entity lists | Matrices gone, near lists rebuilt each frame | Hidden code that relied on the old lists |
| 3. Projectiles and busy monsters | Black hole damage fixed | Full updates far from the hero are untested so far |
| 4. Debug minimap | `M` shows the whole floor | Small; only a debug tool |
| 5. Off-screen chase and recovery | Monsters hunt you across the floor | Difficulty goes up; visible hand-over at the screen edge |
| 6. Wrap-up | Clear names, docs, full play-through | Missed renames |

**Prerequisites:** none. Do this before `monster-balancing`.
**Estimated effort:** about 4-6 sessions, with your play-test after each phase.

## Open Risks & Assumptions

- The game gets harder on deep floors. `MAX_FAR_CHASERS` is the number to turn down if it is too much.
- Recovering elites also make it harder. That can be re-tuned in `monster-balancing`.
- Drawing a whole floor every frame should be cheap, but it hasn't been measured on your graphics card. The fallback is to draw it in blocks.

## Success Criteria (Summary)

- A black hole deals its full damage wherever you are.
- Woken monsters reach you from off-screen, at most 8 at a time, without popping in.
- Normal play near the hero feels the same as before, and nothing crashes.
