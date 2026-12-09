<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Gold Shop Implementation Plan

- **Plan**: context/changes/gold-shop/plan.md
- **Mode**: Deep (claims verified inline against code)
- **Date**: 2026-12-09
- **Verdict**: REVISE → SOUND after triage
- **Findings**: 1 critical, 3 warnings, 0 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | FAIL |

## Grounding
16/16 paths ✓, 22/22 symbols ✓, brief↔plan ✓

## Findings

### F1 — Phase 4 Progress list is missing one manual check

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 4 Manual Verification ↔ Progress
- **Detail**: Phase 4 listed 11 manual checks, but Progress had only 10, because 4.11 merged the ghost look with "nothing behind the hero is cut out".
- **Fix**: Split 4.11 into separate items and renumber.
- **Decision**: FIXED

### F2 — Searching state relies on is_roaming = False, which the AI keeps resetting

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Phase 4 §1–2
- **Detail**:
  - `end_pathfinding` and `reset_obstacle_avoidance_flags` set `is_roaming = True` (`monster_ai.py:207, :212`).
  - They run on every knockback, deactivation and avoidance.
  - Roaming monsters face the hero 6 times out of 8 (`monster_ai.py:79-92`).
  - Result: a searching monster would turn back toward the hero after a bump or a knockback.
- **Fix**: Make `is_searching` the only gate:
  - `direction_change` and the avoidance helpers check `is_searching` before `is_roaming`.
  - `drop_all_aggro` reads `is_idle` before calling the reset helpers.
  - Add a manual check for searching monsters that are knocked back or bump into something.
  - Strength: one flag that no existing helper writes.
  - Tradeoff: touches 2–3 more functions.
  - Confidence: HIGH, verified in the code.
  - Blind spot: teleport-blur angles; these can't be reached, because abilities are skipped while searching.
- **Decision**: FIXED

### F3 — Ammo amount comes from item.ammo, not quantity

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 1 §4
- **Detail**: `give_item_to_player` adds `item.ammo`, which Item sets from its name: 5 or 10 (`item.py:279-283`).
- **Fix**: Grant ammo through one quiver or large-rune Item with `item.ammo` set to the ShopItem amount.
- **Decision**: FIXED

### F4 — AGENTS.md not updated for Phase 2 and 4 key changes

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phases 2, 5
- **Detail**: Only Phase 1 updated AGENTS.md. Phase 2 changes H→J and adds the H/Q/E/R hotkeys and the mouse wheel.
- **Fix**: Add AGENTS.md doc items to Phase 2 (keys) and Phase 5 (rendering notes).
- **Decision**: FIXED
