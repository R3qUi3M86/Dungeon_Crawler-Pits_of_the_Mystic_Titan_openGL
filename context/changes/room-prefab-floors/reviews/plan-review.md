<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Room Prefab Floors

- **Plan**: context/changes/room-prefab-floors/plan.md
- **Mode**: Deep
- **Date**: 2026-12-14
- **Verdict**: REVISE (SOUND after the triage fixes)
- **Findings**: 1 critical, 5 warnings, 1 observation

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | WARNING |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | FAIL |

## Grounding

Paths ✓, symbols ✓, brief↔plan ✓, Progress section ✓. Read from the code and small headless scripts; the game was not launched.

## Findings

### F1 — Nine starter pieces can't fill floors 3-5

- **Severity**: ❌ CRITICAL
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Plan Completeness
- **Location**: Phase 2 — starter set and headless check
- **Detail**: No piece repeats within a floor and the starter set has 3 ordinary rooms. Floors 3 and 4 need 5 and floor 5 needs 7, so the Phase 2 and 3 checks can't pass.
- **Fix A ⭐ Recommended**: Make 7 ordinary rooms in Phase 2 (13 pieces)
- **Fix B**: Allow repeated pieces until Phase 5
- **Decision**: FIXED (Fix A)

### F2 — A printed seed won't always bring a floor back

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: End-State Alignment
- **Location**: Phase 3 — Building floors
- **Detail**: Pieces used on the previous floor get a lower weight, so a layout depends on its seed and on the floor before it. Forcing floor 3's seed also changes floors 1 and 2, so floor 3 can come out different.
- **Fix**: One seed per run; each floor's seed is derived from it and the depth. Print and force the run seed.
- **Decision**: FIXED (differently: the lower weight for the previous floor's pieces is dropped, so a floor's seed is enough)

### F3 — The new elite curve barely changes floor 5

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: End-State Alignment
- **Location**: Phase 3 — Elite curve
- **Detail**: A floor allows one champion (T7+) and lowers the rest to T6. Over 100 simulated floors of about 11 elites, T6 averaged 10.0 on the old curve and 10.1 on the planned one.
- **Fix A ⭐ Recommended**: Allow 3 champions from floor 5 on
- **Fix B**: T5-T9 on floor 5, one champion
- **Decision**: FIXED (Fix A)

### F4 — Very short runs break the Necrolight floor

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Generation rules — weapon floors; Phase 4
- **Detail**: Only when `GENERATED_FLOORS` is set below 4. The Necrolight then moves to a floor without runes, and its arena can need more monsters than the floor has (always on floor 1, about 10% of rolls on floor 2).
- **Fix**: Support 2-8 floors, with runes on the Necrolight's floor and a smaller wave bonus on small floors
- **Decision**: FIXED (differently: at least 4 generated floors, so the Necrolight is always on floor 4)

### F5 — Big maps do cost time during fights

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Performance Considerations; Phase 2 size limit
- **Detail**: Each summoned monster builds a grid of the whole map and each path search clears one: about 10 ms and 3 ms at 90 x 150 (measured headless), out of a 16.7 ms frame. That map has 2.7 times the cells of level 2.
- **Fix**: Limit floors to 10,000 cells as well as 90 x 150, print the average, correct the note
- **Decision**: FIXED (differently: no new size limit; Phase 3 shares the pathfinding grids between monsters)

### F6 — The skip key needs one more guard

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 — Skip-floor debug key
- **Detail**: Pressing `N` while a floor fades in opens the card screen at once, without the fade-out (`main.py:413`).
- **Fix**: Also ignore `N` while the screen is fading in or out
- **Decision**: SKIPPED

### F7 — Four small gaps the implementer would have to guess

- **Severity**: OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phases 2 and 3
- **Detail**: What follows the test map; its two names (`"test"`, `"test_map"`); the start cell must be plain floor; banners aren't wall decor.
- **Fix**: Settle all four in the plan
- **Decision**: FIXED
