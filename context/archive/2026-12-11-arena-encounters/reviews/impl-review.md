<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Arena Encounters Implementation Plan

- **Plan**: context/changes/arena-encounters/plan.md
- **Scope**: Full plan (4 of 4 phases), commits dc61ed9..16fed0e
- **Date**: 2026-12-13
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 2 warnings, 2 observations

Reviewed inline by the session that wrote the code (no independent sub-agents), by reading the code and running the
headless checks. The game was not launched.

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | PASS |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

Automated criteria re-run: py_compile, all five tools/check_*.py, the greps of 1.4, 3.3 and 4.3: pass. Manual rows: all
confirmed by the user in play-tests.

## Findings

### F1 — Melee hits pass through the curtain

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/combat_manager.py:20, :83; utilities/monster_ai.py (monster_can_melee_attack_player)
- **Detail**: The plan says nothing crosses the curtain, but melee was never in its blocking list and has no check. Closest
  centres across a gate: 66 px at the vertical L2 gate, 48 px at a horizontal one. An Ettin outside reaches 85 px side-on, so
  it can hit the hero through the vertical gate. The hero's sword reaches 95 px side-on and 53 px up-down, so it hits
  monsters outside through every gate.
- **Fix**: Use `arena_manager.is_shut_out(monster)` in the three places: the sword skips such monsters, and they neither start
  nor land a melee attack.
- **Decision**: FIXED

### F2 — Changes asked for in play-tests aren't in the plan

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: context/changes/arena-encounters/plan.md
- **Detail**: The plan still describes the old L2 left gate (8,82)-(8,86), shrine waves of 5-10 inside the floor's budget, and a
  TAB key that doesn't affect the curtain. The code has the vertical gate (5,88)-(7,88), `wave_mult` 3 on top of the budget,
  and a foot-only curtain with the walls hidden. The vase gold change (entities/items/item.py) isn't mentioned at all.
  All four were user requests. The change `monster-balancing` will read these numbers.
- **Fix**: Add a short "Changes during implementation" section to plan.md, above Progress.
- **Decision**: FIXED

### F3 — arenas.validate doesn't check the reward ring

- **Severity**: 👁️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: tools/check_arenas.py (main), utilities/arenas.py (validate)
- **Detail**: The loot needs floor on both sides of the reward cell. Only check_arenas.py tests that, while the roadmap tells S-07
  to rely on `arenas.validate`. A generated room could drop loot inside a wall and still pass.
- **Fix**: Move the test into `validate` and drop it from check_arenas.py.
- **Decision**: FIXED

### F4 — The field's edge touches the gate tile's border

- **Severity**: 👁️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/arena_manager.py (FIELD_INSET)
- **Detail**: With an inset of 11 px and a body half height of 11 px, a character pressed against a gate from the south can stand
  exactly on the tile border, which counts as the gate tile. Monsters then can't see it there, and its shots can stop at
  once. It needs an exact position, so it is rare.
- **Fix**: Set FIELD_INSET to 10, which keeps 1 px of room.
- **Decision**: SKIPPED
