# Run Loop with Permadeath — Plan Brief

> Full plan: `context/changes/run-loop-permadeath/plan.md`

## What & Why

Roadmap slice S-01 (MS-01): a run must end for good when the hero dies, get a score, and lead straight into a fresh run. Without an ending a run isn't really a run, and every later roguelite slice (upgrades, shop, generated floors) builds on this start→end loop. It also fixes the nested game loops that grow the call stack on every floor and new game.

## Starting Point

Death sets `hero.is_dead` and nothing follows (only debug P revives). Every floor change and new game starts another `main_game_loop()` inside the current one. The only "scores" screen is a static victory image; no kills, floors or time are counted. New games start on the debug test map.

## Desired End State

Death → body lingers ~2 s → fade → "You have fallen" results screen with the score breakdown and a top-5 table (this run highlighted) → New run or Main menu. Winning uses the same screen with the victory image and a +5000 bonus. New Game opens a map-select screen (Floor 1–4, Test map) beside the top-5; only Floor-1 runs are saved, to `scores.json`. All new text is ComicRunes styled by a shader to match the existing runic text images.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Score formula | floors cleared × 1000 + kills (Ettin 10 / Bishop 25 / Lich 500, other 10) + gold + 5000 on a win | Rewards depth first, fighting second, loot third; tune by play-testing |
| Time | Shown and saved, not scored | No pressure to rush past fights |
| Persistence | Top-5 in gitignored `scores.json`; corrupt/missing → empty + warning | Gives "beat your best" feedback across sessions |
| Start map | Chosen on a map-select screen (Floor 1–4, Test map) | Keeps the debug map and later floors one click away |
| Ranked runs | Only Floor-1 starts are saved; others marked "Practice" | Keeps the table an honest comparison of full runs |
| Kills that count | Player damage, lava, summoned minions, win auto-kill — each monster once | User choice; exactly-once flag per monster |
| Run end | Death or win records; ESC → Leave Game abandons (no save) | No banking a score by quitting at a high point |
| Death flow | Linger ~2 s → fade → results; New run uses the same start map | Death reads clearly; retry is one click |
| Win screen | Victory image + results panel; top-5 also on map select | Keeps the victory art; shows the target before each run |
| New text | ComicRunes + new GUI-shader effect (gradient, bevel, outline, shadow, hover glow) | No new art needed; matches existing text images |
| Top-5 ties | New run must beat the 5th score strictly; equal scores keep the older run first | Planner's choice, easy to flip |

## Scope

**In scope:** flat outer game loop and in-place floor loading (+ HUD manager fix); run state (start, floors, kills, time); score + top-5 file; death linger/fade; results screen; map-select screen; runic text rendering and text buttons.

**Out of scope:** time bonus, saving practice/abandoned runs, carry-over between runs, new image art, run seeds, randomized spawns (S-02), between-floor screens (S-03), starting kit for later-floor starts.

## Architecture / Approach

Two new pure modules (`utilities/run_state.py`, `utilities/high_scores.py`) hold the run numbers, the score formula and the JSON table. They are checkable headlessly. `main()` becomes `while True: start_new_game(); main_game_loop()`, and the loop returns whenever a menu call asks for a new run. Monsters report their death once to `run_state`. `menu.py` gets two new states (results, map select) built from a new `utilities/runic_text.py` helper. The helper renders ComicRunes into a texture drawn through `GL_wraper` with a new effect 3 in the GUI fragment shader.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Flat run loop, run state, score | No nested loops, run tracking, death ends the run, top-5 saved; console summary | Breaking floor travel / win flow while flattening the loop |
| 2. Runic text rendering | Shader effect + text and text-button helper (temporary sample on main menu) | Shader look not matching the image text; touching the shared GUI shader |
| 3. Results screen | Death/win results with top-5 and New run / Main menu | Menu state-machine edge cases (ESC, fades, music) |
| 4. Map-select screen | Choose start map; practice runs unsaved | Starting mid-game floors with a fresh hero (accepted) |

**Prerequisites:** none (F-01 already done; S-01 has no roadmap prerequisites).
**Estimated effort:** ~3–4 sessions, one per phase, each followed by the user's play-test.

## Open Risks & Assumptions

- The ~2 s linger and score weights are first guesses for play-testing.
- The shader-styled text may need a couple of tuning passes to sit well next to the pre-made images.
- Pause-menu time adds up to 0.25 s per pause to the run clock (frame-time cap); acceptable for a display-only number.

## Success Criteria (Summary)

- Dying ends the run with a correct, readable results screen, and a new run is one click away, any number of times per session.
- Best Floor-1 runs persist across launches and are visible before and after each run.
- New text looks like it belongs with the existing menu art.
