<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Floor Upgrade Choice

- **Plan**: context/changes/floor-upgrade-choice/plan.md
- **Scope**: Phases 1-3 of 3 (full plan)
- **Date**: 2026-12-08
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 3 warnings, 4 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | PASS |
| Scope Discipline | WARNING |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

Automated checks re-run: compile OK, `tools/check_upgrades.py` exit 0 (19 cards), upgrades.py pure imports, roadmap note present. All manual rows confirmed by the user in session. Every planned item is implemented; every deviation except those in F2 is recorded in change.md and verified in code.

## Findings

### F1 — Open black hole draws over wall bases

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/instance_renderer.py:71 (BLACK_HOLE_FLOOR_DEPTH = 20); entities/level/tile.py:271-275
- **Detail**: The floor depth 20 was chosen as "above the floor tiles (10-15)", but z 15 is the PRIMARY_OVERLAY layer, which includes the lower wall base pieces (texture [4,18]). A hole opened next to a wall (it is up to ~550 px wide) draws over those wall bases; the secondary-overlay walls (10000-y+48, 9950) still cover it.
- **Fix**: Set BLACK_HOLE_FLOOR_DEPTH to 12 (above the base floor at 10, below the primary overlays at 15) and update its comment.
- **Decision**: FIXED (BLACK_HOLE_FLOOR_DEPTH 20 -> 12)

### F2 — Three undocumented deviations

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: utilities/menu.py:1040-1069; utilities/upgrades.py:97; main.py:398
- **Detail**: (a) The plan said to keep the card buttons away from the volume slider rects; instead slider-pip clicks are now ignored outside the settings menu in every state (main and pause menus too), and LEFT/RIGHT cycle cards on the upgrade screen. Safe, arguably better, but changes slider behaviour outside this feature. (b) The merged Impaler has weight 8 (plan: 6 + 6 for the two cards). (c) The console line is `[upgrade] {title}: offer ... -> picked ...` (title prefix added). None is in change.md.
- **Fix**: Record the three in change.md notes.
- **Decision**: FIXED (recorded in change.md)

### F3 — Stale notes and comments

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: context/changes/floor-upgrade-choice/change.md (Phase 3 notes); utilities/shader.py:193-196, 364; entities/projectiles/projectile.py collapse_black_hole docstring
- **Detail**: change.md still says the slam visual goes through `combat_manager.spawn_impact_visual`, which was removed by the slam rework. Shader comments still describe the old procedural vortex (halo, cool/warm gas). The collapse docstring describes an "unfed" hole that can no longer happen (black_hole_prefed minimum is 1).
- **Fix**: Mark the change.md note superseded; refresh the shader comments; note in the docstring that an unfed collapse can't happen since Deep void's minimum.
- **Decision**: FIXED (change.md note marked superseded, shader comments and collapse docstring refreshed)

### F4 — A killing bite shows only the soft tick flash

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: entities/projectiles/projectile.py (bite_monsters_in_black_hole)
- **Detail**: Bites use with_feedback=False then feedback.monster_tick, so a bite that kills gets the 0.5 tick flash instead of the kill flash every other killing hit gets.
- **Fix**: When the bite kills, flash with the kill flash (feedback.flash with FLASH_KILL_*) but still no hit-stop or shake.
- **Decision**: FIXED (feedback.monster_tick(killed=...) uses the kill flash, no hit-stop)

### F5 — Slam blast also hits the slammed monster's body after a killing slam

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:977
- **Detail**: If the slam's own 3 damage killed the monster, `self.take_damage(blast)` still lands on the dying body and can push it into an overkill (gib). Possibly a welcome effect.
- **Fix**: Keep it (gibbing on a big slam reads well), or guard with `if self.is_living`.
- **Decision**: SKIPPED (a gib on a big slam reads well)

### F6 — Disc texture mip seam at the centre and horizon

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/shader.py:215-217
- **Detail**: The disc's texture coordinates jump at r→0 and at the piecewise radius remap (rn = CORE), so the GPU may pick tiny mips there: a blurry speck at the centre or a one-pixel seam at the horizon. The black core and photon ring mostly hide both.
- **Fix**: Only if visible: sample with textureGrad using gradients derived from p.
- **Decision**: SKIPPED (not visible in testing)

### F7 — Black hole layers scaled before premultiplying

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: images/projectiles/black_hole_images.py (to_layer)
- **Detail**: smoothscale runs on straight-alpha pixels, so transparent pixels' colour can bleed into the downscaled edges before premultiplying.
- **Fix**: Premultiply first, then smoothscale (swap the two calls in to_layer).
- **Decision**: FIXED (premultiply, then smoothscale)
