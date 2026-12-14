<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Room Prefab Floors

- **Plan**: context/changes/room-prefab-floors/plan.md
- **Scope**: All 5 phases (ae448b7..c509cef)
- **Date**: 2026-12-14
- **Verdict**: APPROVED
- **Findings**: 0 critical, 2 warnings, 2 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | PASS |
| Scope Discipline | PASS |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | WARNING |

## Grounding

Every changed file is named in the plan. py_compile passes and all check scripts pass; `check_floors.py 5000 --probe 500` passed on
the same code before the last commit. Two review agents read the diff (plan drift; safety and quality). The game was not launched.
The pedestal fix (76a402a) and the 2x2 wall rule came from the user's play-tests.

## Findings

### F1 — Flying monsters over a pool don't count as inside the sealed arena

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Safety & Quality
- **Location**: utilities/arena_manager.py:108, :113, :210 (with utilities/arenas.py `room_cells` and the piece "drowned court")
- **Detail**: `room_cells` holds floor cells only. "Drowned court" is the only arena with liquid: 16 pool cells that belong to neither side. A Dark Bishop hovering over a pool when the gates close isn't locked in: the hero's melee passes through it and it doesn't chase, but it can still shoot and be shot. A Blinker from outside may also blink onto a pool cell inside the sealed room. The room still clears, so nobody gets stuck. Read from the code, not reproduced in the game. No check catches it.
- **Fix A ⭐ Recommended**: Give `Arena` a set of all cells enclosed by the gates, liquid and pits included, and use it for membership, blinks and summons. Keep `room` for the trigger, waves and loot, and let the check scripts cover the new set.
  - Strength: Fixes the cause; later arena pieces can have pools.
  - Tradeoff: Touches three places in arena code that also runs the old levels' arenas.
  - Confidence: HIGH — those arenas have no liquid beside the room, so nothing changes there.
  - Blind spot: A bishop over a pool at the seal needs a play-test.
- **Fix B**: Remove the pools from "drowned court" and make the piece check reject liquid in arena pieces.
  - Strength: Data only, no change to arena code.
  - Tradeoff: The room loses what makes it different, and arenas can never have liquid.
  - Confidence: HIGH — every other arena piece is free of liquid.
  - Blind spot: None significant.
- **Decision**: FIXED (Fix A)

### F2 — The play-test goals were ticked before two full runs were possible

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Success Criteria
- **Location**: context/changes/room-prefab-floors/plan.md, Progress 5.4-5.7
- **Detail**: 5.4 asks for two full runs and 5.5 targets about 25 minutes each. The final 24 rooms existed for about half an hour when testing was reported complete, and the Phase 5 checklist had not been posted yet. "Manual testing complete" was read as covering these four rows too.
- **Fix**: Confirm that 5.4-5.7 hold on the final rooms, or untick the ones that still need a run.
- **Decision**: ACCEPTED (the user confirmed that all four hold)

### F3 — Three small gaps in check_floors.py

- **Severity**: 👁 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Success Criteria
- **Location**: tools/check_floors.py (check_floors, check_arena_rules)
- **Detail**: (1) At the default 1000 seeds the arena share may be off by 6.3 points; the plan says 5. (2) The "same seed, same floor" check compares layout, items and rooms, but not the arenas. (3) Nothing asserts that the wave-tile check met every arena piece and mirroring. All three hold today.
- **Fix**: Use 5 points from 1000 seeds on, add `arenas` to the comparison, and fail if an arena piece or its mirror image was never checked (from 200 seeds on).
- **Decision**: SKIPPED

### F4 — The crash guard covers only missing sprites

- **Severity**: 👁 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/level/tile.py:49
- **Detail**: The guard handles a `None` sprite, as the plan's contract says. The picker also reads two and three rows below a tile without a bounds check, which would still crash near the bottom edge of a map. The generator's wall margin prevents it, and the sprite probe reports it as a failure.
- **Fix**: Nothing now; revisit only if the wall margins shrink.
- **Decision**: SKIPPED
