<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Light Sources Fix & Dynamic Shadows

- **Plan**: context/changes/light-shadows-fix/plan.md
- **Scope**: Phases 1–4 of 4 (full plan)
- **Date**: 2026-12-03
- **Verdict**: REJECTED (one critical finding, fixable in one line)
- **Findings**: 1 critical, 3 warnings, 3 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | FAIL |
| Safety & Quality | FAIL |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | WARNING |

Automated checks run on 2026-12-03:
- `PITS_SMOKE=600` exits 0: `SMOKE OK frames=600 avg_frame_ms=5.07 shadow_ms=0.424 lights=6 shadow_ovals=15 silhouettes=5` (level 1, not the test map, see F3).
- Normal launch exits 124 with no traceback.
- `lighting.py` has no OpenGL import.
- No `lights_pos` is left.
- The old uniforms are gone.
- `glDepthMask` FALSE/TRUE sits in a `try/finally`.

Confirmed matches:
- Hero lantern at index 0 before the 100-light cap.
- numpy strength maths match `calcPointLight`.
- K=3 handoff, near-light fade, no NaN.
- No Python loop over lights.
- w/g sign convention.
- Light's-view sprite row.
- VAO/VBO counts.
- Type 5 in both vertex-shader branches.
- Primary-wall `z_offset`.
- Flicker computed from the base value, so it cannot drift.

## Findings

### F1 — Iron Lich max health left at debug value 10

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:47
- **Detail**: `MAX_HEALTH_DICT = {ETTIN:10, DARK_BISHOP:10, IRON_LICH:10}`. Before this change (0556794) it was `IRON_LICH:1666`. It was changed in 5f5cfb9, probably to test the death light quickly. The final boss now dies in a few hits.
- **Fix**: Set `IRON_LICH:1666` again.
- **Decision**: FIXED (restored IRON_LICH:1666)

### F2 — Random monster spawning turned off

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: utilities/entity_manager.py:96
- **Detail**: `fill_map_with_monsters(20)` is commented out (11739ec). This undoes the user's own WIP commit 0556794, and the plan never mentions it. Every level loses its 20 random monsters, which also keeps crowded scenes out of the shadow performance figures.
- **Fix**: Uncomment `fill_map_with_monsters(20)`. Or, if turning it off was intended, record that in the plan.
- **Decision**: SKIPPED (intentional: fill_map_with_monsters(20) spawns on ~20% of floor tiles, far too many)

### F3 — New games start on levels[0], against the plan's "NOT doing" list

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Scope Discipline
- **Location**: main.py:300
- **Detail**:
  - `start_new_game` now loads `levels[0]` instead of `test_map`. The plan (line 96) says explicitly not to change this.
  - The 4-torch and glowing-item showcase in `test_map_items` (level.py:46-54) can no longer be reached without editing code.
  - `PITS_SMOKE` now measures level 1: 6 lights, 0.42 ms. The Phase 4 perf gate was recorded on the test map at about 140 characters, so later runs no longer reproduce it.
  - The Phase 4 commit message mentions a "level-4 start line" by the user, so the switch may be intended.
- **Fix A ⭐ Recommended**: Keep `levels[0]` for normal play and add `PITS_MAP=test` (or have `PITS_SMOKE` imply the test map) so the smoke run and manual checks use the showcase.
  - Strength: Normal play starts on the real game, and the perf gate stays reproducible.
  - Tradeoff: One more env-var branch in `start_new_game`.
  - Confidence: HIGH — mirrors the existing `PITS_SMOKE` pattern in main.py.
  - Blind spot: Whether the user wants the test map as the default during development.
- **Fix B**: Go back to `test_map`, as the plan says.
  - Strength: Matches the plan exactly.
  - Tradeoff: Throws away what looks like a deliberate user edit.
  - Confidence: MEDIUM — depends on the user's intent.
  - Blind spot: The intent of the "level-4 start line".
- **Decision**: FIXED (variant of Fix A: normal play keeps levels[0]; PITS_SMOKE loads test_map — smoke now reports lights=33)

### F4 — Approved deviations and Phase 3/4 extras never written back into the plan; 3.3 and 3.4 ticked against the old text

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence / Success Criteria
- **Location**: context/changes/light-shadows-fix/plan.md (lines 48, 58-59, 87-89, 126-128, 304, 327, 354, 393, 399, 419, 528; Progress 3.3, 3.4)
- **Detail**: Of the approved changes, only the 3D light model is documented in the plan. Commit messages are the only record of the rest:
  - Projectiles cast no ovals, yet 3.3 and 3.4 ("Projectile ovals are tinted") are ticked.
  - Rubble casts an oval, and glowing pickups cast none.
  - Ambient light is 0.23, not 0.3.
  - The uniform is `lightPosRadiusHeight`, not `lightPosShape`.
  - Silhouette opacity uses `1−exp(−k·s)` instead of `min(s,1)`.
  - The oval feather is 0.4/0.42.
  - Added beyond the plan: lava lights and lava shader; Lich eye, death and impact lights; crossbow lights. These contradict the "NOT doing" items "Monster self-glow" and "Lava or tile-based lights".
- **Fix**: Add an "Implementation addenda" section to the plan listing each approved deviation with its commit. Annotate 3.3 and 3.4 as "verified against the revised intent: no projectile ovals".
- **Decision**: FIXED (Implementation Addenda section added to plan.md; 3.3/3.4 annotated)

### F5 — Shader-matching constants duplicated by hand

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: utilities/lighting.py:31, :128; utilities/shader.py (GROUND_SQUASH const, softness); entities/characters/monster.py:46
- **Detail**: 0.547 appears in three places and `LIGHT_SOFTNESS` in two, kept in step only by comments. Tuning one copy breaks the plan's "must match the shader" rule: silhouettes would stop matching the visible light pools.
- **Fix**: `monster.py` imports `GROUND_SQUASH` from `lighting`. The shader gets both values from the Python constants (a uniform, as `lightSoftness` already is, or an f-string into the source).
- **Decision**: FIXED (lighting.py is the single source; shader injects GROUND_SQUASH and uploads LIGHT_SOFTNESS from it; monster.py imports it)

### F6 — Instance counts are float counts in character/item/effect/projectile buffers (pre-existing)

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/instance_renderer.py:254, 291, 328, 355
- **Detail**: `*_inst_arr_len = len(buffer)` is taken on the flat Python list, so it counts floats. Draw calls request 31× too many instances and read past the VBO, which is undefined behaviour that the driver happens to tolerate. This predates the change, but this change rewrote these generators, and the new silhouette code already uses `// 31`.
- **Fix**: Use `len(buffer) // 31` in the four update functions (check the tile buffers too).
- **Decision**: FIXED (characters + projectiles now `// 31`; items, effects and tiles were already correct — they are lists of per-instance rows)

### F7 — Light cap sorted by screen distance, not ground distance

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/lighting.py:110
- **Detail**: The nearest-100 sort uses raw screen dy rather than dy / GROUND_SQUASH. With more than 100 lights, lights above or below the hero win over nearer lights to the side. Unlikely to show at current counts.
- **Fix**: Divide dy by `GROUND_SQUASH` in the sort key.
- **Decision**: FIXED (cap sort key uses dy / GROUND_SQUASH)
