# Randomized Spawns and Loot — Plan Brief

> Full plan: `context/changes/randomized-spawns-loot/plan.md`

## What & Why

Roadmap slice S-02 (MS-02): monsters and loot on Floors 1–3 are placed differently on every run, with difficulty still rising floor by floor. It's the quickest fix for "the same every time", and its placement rules get reused by elites (S-05) and generated floors (S-07).

## Starting Point

Every monster and item is a hand-written coordinate in `entities/level/level.py`: F1 has 10 Ettins, F2 has 25 monsters, F3 has 60, and F4 has only the boss. Vases break into gold, and monsters drop nothing but the Lich Eye. An unused, Bishop-only random filler exists in `entity_manager`.

## Desired End State

Each run rolls Floors 1–3 from a fresh seed. Monster packs sit at random reachable spots away from the entrance and exit. Flasks, ammo and wall-side vase clusters are placed randomly with guaranteed minimums. Decor, lights, puzzle items, both weapon shrines, Floor 4 and the test map are unchanged. The console prints each floor's seed, and a forced seed replays it.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Placement model | Anywhere reachable, in packs of 1–5 | Real variety each run, group fights stay; works on S-07 floors |
| Difficulty | Per-floor range table centred on today's counts (F1 8–12, F2 22–28, F3 54–66) | Keeps the tuned curve, easy to edit |
| Fixed content | Decor + lights + puzzle, both weapon shrines, all of Floor 4 | Lighting, weapon progression and the boss fight stay as tuned |
| Randomized loot | Flasks, bolts, quivers, necro runes, vases | Amount and place vary; vase gold stays 1–25 |
| Fairness | No monster within 10 tiles of the entrance or 3 of the exit; packs ≥6 apart (relaxes 6→4→2) | Quiet start without emptying the map; lava banks still allowed |
| Loot rules | Per-floor ranges with minimums; ~half placed near packs | No starved floors; loot near danger feels earned |
| Monster drops | Not in this slice | Belongs with the shop (S-04) and elites (S-05) |
| Checking rolls | Per-floor seed in the console + committed headless rule check | Bad rolls are reproducible; rules are proven without playing |

## Scope

**In scope:** pure seeded planner module, per-floor tables, headless check script, F1–F3 data split, spawn hook in `entity_manager`, console seed/summary, removal of the dead filler.

**Out of scope:** Floor 4 / test map randomization, decor/shrine randomization, monster drops, run seeds in the UI, line-of-sight safety, elites.

## Architecture / Approach

`utilities/spawn_planner.py` is pure: it gets a layout, taken tiles, a table row and a `random.Random` and returns placements, with no game imports. Tables live in `level.py`. `entity_manager.initialize_game()` spawns fixed items and list monsters, then calls a new `generate_random_spawns()`. That function seeds the planner, plans and spawns through the existing `generate_monster` / `generate_item`. `tools/check_spawns.py` stubs `settings` to import the real maps headlessly and checks the rules over many seeds.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Planner, tables, headless check | Placement logic proven over F1–F3 × 1000 seeds; game untouched | Small floors (F1) running out of room under the spacing rules |
| 2. Wire into the game | Randomized F1–F3 in play; console seed line | Missing a shrine item in the data split, or a placement that looks odd in play |

**Prerequisites:** none (S-01 done; S-02 has no roadmap prerequisites).
**Estimated effort:** ~2 sessions, one per phase, Phase 2 followed by your play-test.

## Open Risks & Assumptions

- Table ranges and rule constants (10/3/6 tiles) are first guesses for play-testing.
- Straight-line safe radius: a pack just past 10 tiles but across water could still feel close.
- Starting a later floor from map select still gives a fresh hero (accepted in S-01).

## Success Criteria (Summary)

- Two runs on the same floor look different, and difficulty still climbs F1 → F3.
- No monster at the entrance or exit, no loot in walls, water, lava or pits, and every floor has healing and ammo.
- Shrines, decor, Floor 4 and the test map play exactly as before.
