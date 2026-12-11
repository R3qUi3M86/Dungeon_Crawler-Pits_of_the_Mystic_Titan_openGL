<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Elite Monsters Implementation Plan

- **Plan**: context/changes/elite-monsters/plan.md
- **Mode**: Deep
- **Date**: 2026-12-09
- **Verdict**: REVISE → SOUND after triage (all 7 findings fixed)
- **Findings**: 2 critical, 2 warnings, 3 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | WARNING |
| Lean Execution | PASS |
| Architectural Fitness | FAIL |
| Blind Spots | WARNING |
| Plan Completeness | WARNING |

## Grounding

10/10 paths ✓, 4/5 symbols ✓ (`launch_spike_shards` is a Projectile method), brief↔plan ✓, Progress↔Phases ✓

## Findings

### F1 — The tint slots in the plan feed the sprite's rotation

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Architectural Fitness
- **Location**: Phase 2 §1
- **Detail**: Instance floats 11–13 are `model[1].xyz`, which the vertex shader turns into the rotation (`shader.py:73-75`). The truly free floats are 10, 14, 18 and 22, the `.w` components.
- **Fix**: Tint RGB in floats 10/14/18, strength in float 22.
- **Decision**: FIXED

### F2 — Only the flask can drop as an elite's consumable

- **Severity**: ❌ CRITICAL
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: End-State Alignment
- **Location**: Phase 2 §4
- **Detail**: The thunder stone, ward stone and invisibility elixir had no world sprite (`item.py:18`), so the "drop a flask instead" fallback covered 3 of the 4 types.
- **Fix A ⭐ Recommended**: Grant the consumable straight to the hero on the kill.
- **Fix B**: Give the three shop consumables world sprites and drop them.
- **Decision**: FIXED (differently): world pickups that reuse the `gui_consumables.png` icons (cells 6–8), each with a light glow: cyan for the ward stone, yellow for the thunder stone, white for the elixir. New Phase 2 §5.

### F3 — Undying's "fallen" state collides with the overkill and vaporise code

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Phase 5 §2 + Critical Implementation Details
- **Detail**: An overkill vaporises and removes Bishops (`monster.py:274-281`). The plan pointed at "floor-clear and win checks" that don't exist.
- **Fix**: List the real `is_fallen` sites; a fallen monster ignores damage, overkill and knockback until it rises.
- **Decision**: FIXED, plus the user's rule: an overkill or vaporise is a final death (no rise).

### F4 — Splinter can't call launch_spike_shards from a corpse

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 5 §2
- **Detail**: `launch_spike_shards` is a Projectile method (`projectile.py:619`).
- **Fix**: A shared `entity_manager.launch_shard_ring(pos, tile, count, launched_by)` helper, also used by the spike ball.
- **Decision**: FIXED

### F5 — Elite rolls change the layouts of existing seeds

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 1 §2
- **Detail**: Elite draws in the middle of placement would shift every later draw.
- **Fix**: Roll elites at the end of `plan_floor`, after all placement; `check_spawns` asserts the layouts are identical.
- **Decision**: FIXED

### F6 — The Bulwark "turn rate" clause does nothing

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 4 §2
- **Detail**: Facing snaps instantly; there is no turn rate.
- **Fix**: Drop the clause and name the real counters.
- **Decision**: FIXED

### F7 — Choices left open in the contracts

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phases 2–3
- **Detail**: Hiding labels while cloaked, the Blinker trigger, Swift's trail and Anchored's footstep were left undecided.
- **Fix**: Labels stay visible; Blinker triggers on ranged hits only; Swift's trail only if effect 6 works on monsters; no footstep change.
- **Decision**: FIXED
