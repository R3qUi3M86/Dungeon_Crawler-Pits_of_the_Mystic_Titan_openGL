<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Combat Changes — Weapon Alt Attacks (RMB)

- **Plan**: context/changes/combat-changes/plan.md
- **Scope**: all phases, 3 of 3 (commits 40fee5e, 1c18c4f, bdb598b)
- **Date**: 2026-12-03
- **Verdict**: APPROVED (2 warnings, both because the plan text is out of date)
- **Findings**: 0 critical, 1 warning, 4 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | PASS |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

## Automated success criteria (re-run)

- `py_compile` on all 10 changed source files: ✓
- No remaining Pull references (`PULL_`, `pull_cooldown`, `def pull(`, `hero.pull(`): ✓. The only hits are the new `BLACK_HOLE_PULL_SPEED` and `pull_speed`.
- GLSL can't be checked offline; the user confirmed in play (3.7) that the game launched with no shader errors.
- All 20 Progress items are checked. Every manual item was confirmed by the user in-session after play testing.

## Findings

### F1 — The plan describes the original design, not what was built

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence / Scope Discipline
- **Location**: context/changes/combat-changes/plan.md (Phase 2 §4, Phase 3, What We're NOT Doing)
- **Detail**: Play testing changed the design on the user's direction, but the plan body still states the original. Drift, all user-directed:
  - **Pulled monsters:** they keep their full AI. The plan says normal monsters "can't attack" and only the Lich drifts.
  - **Damage source:** the hole deals no damage of its own, including on a direct hit. The collapse deals the damage of the absorbed necro shots.
  - **Scaling:** the hole scales with shots fed. Unfed is 25%, 3 shots is 100%, the cap is 6 shots. Size, pull reach and strength, core, and launch all scale.
  - **Cost:** settled at 3 after 3 → 6 → 3.
  - **Piercing bolt:** speed 26 rather than 16. It also smashes breakables and flies on, with an impact animation and sound per hit, where the plan has items stop it.
  - **Sounds:** four black-hole sounds from the unused `sounds/heretic/` pack, three of them boosted at load. This contradicts "No new sounds" in What We're NOT Doing.
  - **Effect 7 params:** now strength, age and energy rather than strength and phase.

  The commit messages record all of this. Future readers and the archive will see the plan as the ground truth.
- **Fix**: Append an "Implementation Addendum (play-test changes)" section to plan.md listing the above. Leave the Progress titles alone.
- **Decision**: FIXED

### F2 — Comment on the pierce flag is out of date

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: entities/projectiles/projectile.py:21
- **Detail**: `PROJECTILE_PIERCE_DICT` says "walls and items stop it". Breakable items now shatter and the bolt flies on (`collision_manager.py:164`).
- **Fix**: Change it to "walls and solid decor stop it; breakables shatter and it flies on".
- **Decision**: FIXED

### F3 — `get_aim_ground_direction()` is now dead code

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: main.py:200
- **Detail**: Only the removed `pull()` called it. The plan kept it "for the black hole", but the black hole aims through `combat_manager.launch_alt_projectile` (cursor angle). There are no callers.
- **Fix**: Delete the function.
- **Decision**: FIXED

### F4 — The hum isn't stopped when a hole vanishes without collapsing

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/projectiles/projectile.py (update: despawn branch), sounds/sound_player.py
- **Detail**: The hum fades out only in `collapse_black_hole`. A hole that despawns (hero runs off) or is cleared by a level change keeps humming until the sound ends, at most about 6.7 s (played twice). It's bounded by design, so this is only cosmetic.
- **Fix**: In `Projectile.update`'s removal branch, fade the hum out when `self.is_black_hole`. This covers the despawn; a level change remains bounded.
- **Decision**: FIXED

### F5 — The `hit-flash-variants` change doesn't know `a_color.g` is taken

- **Severity**: ℹ️ OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Architecture
- **Location**: context/changes/hit-flash-variants/change.md
- **Detail**: The charge glow now uses `a_color.g` on characters (`shader.py`, `v_charge`). Projectiles also render as type 1, with colour [0,0,0,1]. The pending hit-flash-variants change plans a red hero flash, and its notes don't mention the reserved channel.
- **Fix**: Add one line to its Notes: `a_color.r` = flash, `a_color.g` = crossbow charge glow; use `.b` or an effect param for a new tint.
- **Decision**: FIXED
