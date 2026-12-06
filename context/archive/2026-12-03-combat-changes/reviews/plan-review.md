<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Combat Changes — Weapon Alt Attacks (RMB)

- **Plan**: context/changes/combat-changes/plan.md
- **Mode**: Deep
- **Date**: 2026-12-03
- **Verdict**: REVISE → SOUND after triage
- **Findings**: 1 critical, 3 warnings, 3 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | WARNING |
| Blind Spots | FAIL |
| Plan Completeness | WARNING |

## Grounding
- Paths: 8/8 ✓
- Symbols: 6/6 ✓
- Brief↔plan: ✓
- Also verified: RMB button-up events reach the game (menu uses them); `far_proximity_character_list` holds monsters only.

## Findings

### F1 — Firing the alt mid-shot can give infinite ammo

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 §1, Phase 2 §2, Critical Implementation Details
- **Detail**:
  - An LMB shot launches at attack index 1 but takes its 1 ammo at index 2 (`player.py:452-457`).
  - A black hole fired in between takes 3 → 0, then the decrement takes 0 → -1.
  - -1 means infinite ammo.
- **Fix**:
  - Both alts refuse while a ranged attack is in progress.
  - The ranged decrement is clamped to `max(ammo - 1, 0)`.
- **Decision**: FIXED — Phase 1 §2 (clamp), Phase 2 §1, Phase 3 §1 (guards), Critical Implementation Details.

### F2 — How the charge glow is drawn is undecided, and both options clash

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Architectural Fitness
- **Location**: Phase 2 §2
- **Detail**:
  - The hero's light is the scene lantern (radius 650, casts the shadows), so turning it green tints the whole screen.
  - The character shader reads no tint channel: only `a_color.r` (the hit flash) and `.a` are used.
- **Fix A ⭐ Recommended**: hero-only green mix by `a_color.g` in the shader; the charge sets `hero.color[1]`.
- **Fix B**: the lantern drifts slightly towards green and brightens.
- **Decision**: FIXED via Fix A — new Phase 2 §5 (shader), `shader.py` added to the Phase 2 compile check, note left for `hit-flash-variants`.

### F3 — The black hole's impact path isn't specified against the shared code

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 3 §2
- **Detail**:
  - The shared collision code gives every player projectile knockback.
  - `Projectile.update`'s `has_impacted` branch leads to disintegration.
  - The plan names neither hook.
- **Fix**:
  - Add a `PROJECTILE_BLACK_HOLE_DICT` flag.
  - Collision skips knockback when it's set.
  - `update` checks `has_impacted` and the flag first and enters the hole state.
  - The travel cap sets `has_impacted`, so it takes the same path.
- **Decision**: FIXED

### F4 — The Lich's drift is overwritten by its own movement

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Architectural Fitness
- **Location**: Phase 3 §3
- **Detail**: The AI sets `speed_vector` every frame, so a drift folded into it is lost or doubles the Lich's speed.
- **Fix**: The drift is a separate movement step (mirrors `update_knockback`), followed by the normal AI branch.
- **Decision**: FIXED

### F5 — A monster exactly at the core isn't flung by the collapse

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3 §2
- **Detail**: `apply_knockback` returns early for a zero-length direction (`monster.py:862`).
- **Fix**: Use a random unit direction when the monster is less than about 1 px from the core.
- **Decision**: FIXED

### F6 — Two ways of detecting the RMB release

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Lean Execution
- **Location**: Phase 2 §1
- **Detail**: The plan uses both the `MOUSEBUTTONUP` event and polling.
- **Fix**: Use only polling with an `rmb_was_down` edge, mirroring `lmb_was_down`.
- **Decision**: FIXED

### F7 — Dying while charging isn't handled by the reset_dash path

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 2 §2
- **Detail**: `take_damage` never calls `reset_dash`; only resurrect does.
- **Fix**: The charge tick cancels the charge when `not self.is_living`.
- **Decision**: FIXED
