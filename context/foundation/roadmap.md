---
project: Gorefall (formerly Pits of the Mystic Titan; OpenGL port)
version: 1
status: draft                    # draft | active | locked
created: 2026-12-03
updated: 2026-12-14
prd_version: —
main_goal: market-feedback       # "validate the fun fast" — feedback = the developer's own play-testing
top_blocker: decisions
milestone_id: roguelite-mode
milestone_seq: 1
milestone_status: open
---

# Roadmap: Gorefall

> Derived from the user's milestone description (design discussion, 2026-12-03) + auto-researched codebase baseline.
> Edit-in-place; archive when superseded.
> Slices below are listed in dependency order. The "At a glance" table is the index.

## Milestone

**M-1: Roguelite mode** — Status: open

- **Intent:** Turn the four fixed levels into replayable runs — runs that differ every time, offer build choices, and end for good on death — so the new combat (three weapons with alternative attacks) is tested from more angles than memorised levels allow.
- **Source materials:** user description (anchors below). No PRD.
- **Done when:** every F-NN and S-NN below is `done`.
- **Scope anchors:**
  - MS-01: A run ends when the player dies (permadeath); the run gets a score and the score screen shows real results instead of a static image.
  - MS-02: Monster and loot placement on the existing four maps is randomized per run.
  - MS-03: Player and weapon stats live in one place, so in-run upgrades can change them.
  - MS-04: Between floors the player picks 1 of 3 upgrades that change how the player or a weapon behaves (e.g. dash leaves fire, charged bolt splits, black hole deals damage).
  - MS-05: Gold has a use: a shop between floors.
  - MS-06: Elite monster variants, made from the existing monsters with tint, scale and one gameplay modifier (faster, shielded, explodes on death...).
  - MS-07: Arena encounters: rooms that lock until all monsters in them are dead.
  - MS-08: Generated floors built from hand-authored ASCII room pieces; only the boss floor stays handcrafted, the other handcrafted maps are retired as legacy.

## Vision recap

Gorefall (formerly Pits of the Mystic Titan) is a top-down action dungeon crawler whose combat recently got much deeper (sword dash, crossbow charged shot, necrolight black hole), but it has only four hand-placed levels that become repetitive once learned. The roguelite direction was chosen because it puts the most pressure on the core gameplay: every run must stay fun with different layouts, enemies and builds. A hand-authored "adventure mode" may come later and would reuse the systems built here.

## North star

**S-03: Player picks 1 of 3 upgrades after each floor** — the north star is the smallest playable piece that would prove the roguelite idea works, and is scheduled as early as its prerequisites allow because the rest only matters if it does. Here that is the build choice: if picking upgrades doesn't make runs feel different and fun, randomized maps alone won't save the game.

## At a glance

| ID   | Change ID              | Outcome (user can …)                                                        | Prerequisites | PRD refs     | Status   |
| ---- | ---------------------- | --------------------------------------------------------------------------- | ------------- | ------------ | -------- |
| F-01 | tunable-run-stats      | (foundation) player and weapon stats live in one place that modifiers can change | —             | MS-03        | done |
| S-01 | run-loop-permadeath    | die, see a game-over screen with the run's score, and start a fresh run      | —             | MS-01        | done |
| S-02 | randomized-spawns-loot | start a run and find monsters and loot placed differently on the four maps  | —             | MS-02        | done |
| S-03 | floor-upgrade-choice   | pick 1 of 3 upgrades after each floor and feel it change their weapons       | F-01          | MS-03, MS-04 | done |
| S-04 | gold-shop              | spend collected gold in a shop between floors                               | S-03          | MS-05        | done |
| S-05 | elite-monsters         | meet tinted, scaled elite monsters with one dangerous modifier each          | —             | MS-06        | done |
| S-06 | arena-encounters       | get locked in a room until every monster in it is dead                       | —             | MS-07        | done |
| S-07 | room-prefab-floors     | play generated floors built from room pieces, ending at the handcrafted boss floor | S-01, S-02    | MS-08        | done |

## Streams

Navigation aid — groups items that share a Prerequisites chain. Canonical ordering still lives in the dependency graph below; this table is the proposed reading order across parallel tracks.

| Stream | Theme              | Chain                      | Note                                                                 |
| ------ | ------------------ | -------------------------- | -------------------------------------------------------------------- |
| A      | Build choices      | `F-01` → `S-03` → `S-04`   | Leads to the north star; everything the player chooses goes through it. |
| B      | Run loop           | `S-01`                     | Gives a run a start and an end; S-07 joins here.                     |
| C      | Run variety        | `S-02` → `S-07`            | Joins Stream B at `S-01`; spawn randomization is reused on generated floors. |
| D      | Elite enemies      | `S-05`                     | Independent; can be played and tuned alongside any other stream.     |
| E      | Arena encounters   | `S-06`                     | Independent; pairs well with S-05 once both exist.                   |

## Baseline

What's already in place in the codebase as of `2026-12-03` (auto-researched + user-confirmed). The usual web layers (frontend/backend/auth) don't apply to this game; these are the game systems the slices build on.

- **Level flow:** present — 4 handcrafted ASCII maps in a fixed list (`utilities/level_painter.py:12`); `start_next_level` goes to the next index (`main.py:389`). Each level change, and each new game, starts another `main_game_loop()` inside the current one (`main.py:402`), so the call stack grows with every floor.
- **Spawns / loot:** present, fixed — per-level spawn lists (`entities/level/level.py`) loaded by `generate_monsters` / `generate_items` (`utilities/entity_manager.py:926`, `:990`); an unused random filler exists (`fill_map_with_monsters`, `:937`).
- **Run state:** partial — the hero object carries weapons, ammo and gold across levels; nothing is saved to disk.
- **Death / game over:** absent — `hero.is_dead` is set (`entities/characters/player.py:394`), but nothing follows; only the debug P key brings you back.
- **Score:** absent — the scores menu shows a static image (`images/menu/menu_images.py:23`); no score is tracked.
- **Economy:** partial — gold is picked up into `player.currency` and never spent.
- **Stats / tuning:** partial — player and weapon numbers are hard-coded across `player.py` and the projectile classes.
- **Enemy variety:** 2 regular types (Ettin, Dark Bishop) + Iron Lich boss; per-instance color and scale already go to the renderer.
- **Randomness:** ad-hoc `random.*` calls, no seeded generator.
- **Verification:** no tests; the developer play-tests every change by hand.

## Foundations

### F-01: Tunable run stats

- **Outcome:** (foundation) the player's and weapons' gameplay numbers (damage, rate, speed, ammo, alt-attack parameters) are read from one place that an upgrade can change during a run, with unchanged default behaviour.
- **Change ID:** tunable-run-stats
- **PRD refs:** MS-03
- **Unlocks:** S-03 (upgrades change these stats), S-04 (shop items change them too).
- **Prerequisites:** —
- **Parallel with:** S-01, S-02, S-05, S-06
- **Blockers:** —
- **Unknowns:**
  - Which numbers should upgrades be able to touch? Only the ones the first upgrade pool needs, or every weapon number? — Owner: user. Block: no (default: only what S-03's first upgrades need).
- **Risk:** Sequenced first in its stream because S-03 can't be planned on top of scattered magic numbers. Scope is capped: monster stats are not included (S-05 handles its own), and nothing in play should change. The risk is turning a minimal refactor into a full rewrite.
- **Status:** done

## Slices

### S-01: Run loop with permadeath

- **Outcome:** user can die, see a game-over screen with the run's score, and start a fresh run from floor 1.
- **Change ID:** run-loop-permadeath
- **PRD refs:** MS-01
- **Prerequisites:** —
- **Parallel with:** F-01, S-02, S-05, S-06
- **Blockers:** —
- **Unknowns:**
  - What makes up the score (floors cleared, kills, gold, time)? — Owner: user. Block: no (plan can propose a simple formula).
  - Are best scores kept between game launches (a small file on disk) or only for the session? — Owner: user. Block: no.
- **Risk:** Comes first because without an ending a run isn't really a run. It touches the restart flow where loops are started inside each other (Baseline: Level flow); repeated restarts make that worse, so it should be fixed here.
- **Status:** done

### S-02: Randomized spawns and loot

- **Outcome:** user can start a run and find monsters and loot placed differently on each of the four maps, with difficulty still increasing floor by floor.
- **Change ID:** randomized-spawns-loot
- **PRD refs:** MS-02
- **Prerequisites:** —
- **Parallel with:** F-01, S-01, S-05, S-06
- **Blockers:** —
- **Unknowns:**
  - What stays hand-placed (torches, decor, puzzle items, the Lich Eye key) and what is randomized? — Owner: user. Block: no (default: decor and puzzle items stay fixed).
- **Risk:** The quickest fix for "the same every time". The risk is random placement making unfair spots, such as monsters on the entrance or loot inside walls or lava, so it needs placement rules.
- **Status:** done

### S-03: Upgrade choice after each floor

- **Outcome:** user can pick 1 of 3 upgrades when leaving a floor, and the chosen upgrades visibly change how their weapons and hero play for the rest of the run.
- **Change ID:** floor-upgrade-choice
- **PRD refs:** MS-03, MS-04
- **Prerequisites:** F-01
- **Parallel with:** S-01, S-02, S-05, S-06
- **Blockers:** —
- **Unknowns:**
  - The first upgrade list: which upgrades, and how many per weapon? — Owner: user. Block: no (plan can propose a starter list of ~8–12 for approval).
  - Do upgrades only add numbers (+damage) or also change behaviour (dash leaves fire)? — Owner: user. Block: no (recommended: at least half change behaviour).
- **Risk:** The north star; it is scheduled right after F-01. The risk is a list of dull "+10%" upgrades that technically work but don't change how a run plays.
- **Status:** done

### S-04: Gold shop between floors

- **Outcome:** user can spend the gold they collected in a shop between floors (healing flasks, crossbow and necrolight ammo, and three new consumables: thunder stone, ward stone, invisibility elixir; no rerolls and no bought upgrades).
- **Change ID:** gold-shop
- **PRD refs:** MS-05
- **Prerequisites:** S-03
- **Parallel with:** S-05, S-06, S-07
- **Blockers:** —
- **Unknowns:**
  - Is the shop a screen between floors or a merchant placed inside the level? — Owner: user. Block: no (a screen reuses S-03's choice screen).
- **Risk:** Placed after S-03 because the shop sells from the same upgrade list and screen. Prices need tuning against how much gold a floor drops.
- **Status:** done

### S-05: Elite monsters

- **Outcome:** user can meet elite versions of Ettins and Dark Bishops, recognizable by tint and size, each with one modifier that changes how to fight them (faster, shielded from the front, explodes on death...).
- **Change ID:** elite-monsters
- **PRD refs:** MS-06
- **Prerequisites:** —
- **Parallel with:** F-01, S-01, S-02, S-03, S-04, S-06
- **Blockers:** —
- **Unknowns:**
  - The first set of elite modifiers, and how often elites appear per floor. — Owner: user. Block: no.
- **Risk:** No new art is needed, since tint and scale are already passed per instance. The risk is modifiers that only add HP, which makes fights longer, not more interesting.
- **Status:** done

### S-06: Arena encounters

- **Outcome:** user can walk into a room that seals behind them and only reopens when every monster inside is dead.
- **Change ID:** arena-encounters
- **PRD refs:** MS-07
- **Prerequisites:** —
- **Parallel with:** F-01, S-01, S-02, S-03, S-04, S-05
- **Blockers:** —
- **Unknowns:**
  - How does a sealed exit look without new art: reusing an existing tile, effect or item as a barrier? — Owner: user. Block: no (plan investigates existing assets).
- **Risk:** Arenas also respect the engine's limit (only things near the player are updated), so they are a safe way to put more monsters on screen. The risk is that blocking tiles at runtime conflicts with pathfinding and wall-hiding.
- **Status:** done

### S-07: Generated floors from room pieces

- **Outcome:** user can play a run of generated floors assembled from hand-made ASCII room pieces, always connected from entrance to exit, with the handcrafted boss floor ending the run.
- **Change ID:** room-prefab-floors
- **PRD refs:** MS-08
- **Prerequisites:** S-01, S-02
- **Parallel with:** S-03, S-04, S-05, S-06
- **Blockers:** —
- **Unknowns:**
  - ~~Run structure: how many floors per run, and where do the handcrafted maps go?~~ — **Answered 2026-12-13:** six floors, five generated and then the handcrafted boss floor. Levels 1-3 are retired: first kept as unranked legacy maps in the start-map menu, deleted once the generated floors have proven themselves.
  - ~~Which generated floors hold the crossbow and the Necrolight, which today lie only on levels 2 and 3?~~ — **Answered 2026-12-14:** the crossbow on floor 2, the Necrolight on floor 4 inside an arena, both in rooms that can't be bypassed.
  - ~~Can the wall/floor sprite picker (`tile.py`) handle the joints between room pieces without visual glitches?~~ — **Answered 2026-12-14:** yes for joints of wall and floor. Only some liquid shapes against wall corners have no sprite; `tools/check_floors.py` finds them in the pieces.
  - ~~Monster depth scaling~~ — **Moved 2026-12-14** to the change `monster-balancing`, so the numbers are tuned once, on real floors. The question: the linear upgrade cards (Vitality, Keen edge, Heavy bolts, Grave power; from floor-upgrade-choice) stack without a cap, so endless floors need monsters that keep up. Starting proposal: monster HP about +10% per depth in `Monster.__init__`, damage via `base_damage` (fractional). — Owner: user. Block: no.
- **Risk:** The biggest and riskiest slice, sequenced last so play-testing of the cheaper slices first shows whether endless floors are needed. It reuses S-02's placement rules and S-01's floor-by-floor run flow. Arenas (S-06) carry over: a room piece can hold `LEVEL_ARENAS`-shaped data (a seed cell, a reward cell and straight gates across its doorways), and `arenas.validate` checks it on the assembled floor.
- **Status:** done

## Backlog Handoff

| Roadmap ID | Change ID              | Suggested issue title                                       | Ready for `/10x-plan` | Notes |
| ---------- | ---------------------- | ----------------------------------------------------------- | --------------------- | ----- |
| F-01       | tunable-run-stats      | Gather player and weapon stats in one place for upgrades    | yes                   | Run `/10x-plan tunable-run-stats`; unlocks the north star S-03 |
| S-01       | run-loop-permadeath    | Permadeath: game-over screen with run score, new run        | yes                   | Run `/10x-plan run-loop-permadeath` |
| S-02       | randomized-spawns-loot | Randomize monster and loot placement on the four maps       | yes                   | Run `/10x-plan randomized-spawns-loot` |
| S-03       | floor-upgrade-choice   | Pick 1 of 3 upgrades after each floor                        | no                    | Needs F-01 done |
| S-04       | gold-shop              | Spend gold in a shop between floors                          | no                    | Needs S-03 done |
| S-05       | elite-monsters         | Elite monster variants (tint, scale, one modifier)           | yes                   | Run `/10x-plan elite-monsters` |
| S-06       | arena-encounters       | Rooms that lock until all monsters inside are dead           | yes                   | Run `/10x-plan arena-encounters` |
| S-07       | room-prefab-floors     | Generate floors from hand-made room pieces                   | yes                   | Run `/10x-plan room-prefab-floors` |

## Open Roadmap Questions

1. ~~**Run structure: how many floors per run, and where do the four handcrafted maps and the boss floor sit?**~~ — **Answered 2026-12-13:** six floors, five generated and then the handcrafted boss floor; levels 1-3 are retired as legacy maps (see S-07).
2. **Does anything carry over between runs (unlocks, starting weapons), or is every run a clean start?** — Owner: user. Block: roadmap-wide (decides whether a follow-up milestone is needed; parked for now).
3. ~~**Should the open `hit-flash-variants` change be finished before this milestone starts?**~~ — **Answered 2026-12-07: yes.** Finished first: archived at `context/archive/2026-12-03-hit-flash-variants/`, merged to `main` in PR #1.

## Parked

- **Diablo-style stat loot and an inventory** — Why parked: lots of UI and number tuning, and it pulls attention away from combat (design discussion).
- **Crafting** — Why parked: out of scope for the roguelite loop (design discussion).
- **Open world** — Why parked: too big for this engine's per-level, near-the-player update model (design discussion).
- **Hand-authored adventure / campaign mode** — Why parked: explicitly later; it would reuse this milestone's systems.
- **Run seeds (share or replay a run)** — Why parked: optional; only meaningful once S-02 and S-07 exist.
- **Permanent unlocks between runs** — Why parked: waiting on Open Question 2; can hide weak runs if added too early.
- **New monster types with new art** — Why parked: art is the bottleneck; S-05 gets variety from existing sprites first.

## Milestone History

## Done

- **F-01: (foundation) the player's and weapons' gameplay numbers (damage, rate, speed, ammo, alt-attack parameters) are read from one place that an upgrade can change during a run, with unchanged default behaviour.** — Archived 2026-12-07 → `context/archive/2026-12-04-tunable-run-stats/`. Lesson: —.
- **S-01: user can die, see a game-over screen with the run's score, and start a fresh run from floor 1.** — Archived 2026-12-07 → `context/archive/2026-12-07-run-loop-permadeath/`. Lesson: —.
- **S-02: user can start a run and find monsters and loot placed differently on each of the four maps, with difficulty still increasing floor by floor.** — Archived 2026-12-08 → `context/archive/2026-12-07-randomized-spawns-loot/`. Lesson: —.
- **S-03: user can pick 1 of 3 upgrades when leaving a floor, and the chosen upgrades visibly change how their weapons and hero play for the rest of the run.** — Archived 2026-12-08 → `context/archive/2026-12-08-floor-upgrade-choice/`. Lesson: —.
- **S-04: user can spend the gold they collected in a shop between floors (healing flasks, crossbow and necrolight ammo, and three new consumables: thunder stone, ward stone, invisibility elixir; no rerolls and no bought upgrades).** — Archived 2026-12-09 → `context/archive/2026-12-08-gold-shop/`. Lesson: —.
- **S-05: user can meet elite versions of Ettins and Dark Bishops, recognizable by tint and size, each with one modifier that changes how to fight them (faster, shielded from the front, explodes on death...).** — Archived 2026-12-11 → `context/archive/2026-12-09-elite-monsters/`. Lesson: —.
- **S-06: user can walk into a room that seals behind them and only reopens when every monster inside is dead.** — Archived 2026-12-13 → `context/archive/2026-12-11-arena-encounters/`. Lesson: —.
- **S-07: user can play a run of generated floors assembled from hand-made ASCII room pieces, always connected from entrance to exit, with the handcrafted boss floor ending the run.** — Archived 2026-12-14 → `context/archive/2026-12-13-room-prefab-floors/`. Lesson: —.
