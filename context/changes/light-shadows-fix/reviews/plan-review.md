<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Light Sources Fix & Dynamic Shadows

- **Plan**: context/changes/light-shadows-fix/plan.md
- **Mode**: Deep
- **Date**: 2026-12-03
- **Verdict**: REVISE → SOUND after triage (all 5 findings fixed in plan)
- **Findings**: 0 critical, 3 warnings, 2 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING (resolved) |
| Plan Completeness | WARNING (resolved) |

## Grounding

10/10 paths ✓ (`utilities/lighting.py` is new, as planned), 10/10 symbols ✓, brief↔plan ✓, Progress↔Phase ✓.

Claims checked against the code and confirmed:
- character, item and projectile depths;
- re-uploading the buffers each frame is safe;
- the feet pivot f = IDC/256;
- `model[3]` is unused;
- the smoke autostart is feasible;
- the wall-torch (row, col) format;
- GUI, cursor and fade draw through `gui_shader` after the entity pass.

## Findings

### F1 — Shadow direction undefined when a light sits on the caster

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Phase 4 — Per-caster light selection
- **Detail**: numpy `shadow_casts()` normalises (caster − light). That degenerates when projectile lights fly through characters, when pickups lie under monsters, or when a monster stands on a torch's ground point. Strength is highest at distance 0, so the result is NaN or a silhouette that spins 180° and flashes at full strength.
- **Fix**: NaN-safe directions; opacity × smoothstep(0, NEAR_FADE≈24 px, ground distance); a manual check.
  - Strength: about 2 lines of numpy; removes the worst artefact class.
  - Tradeoff: a light directly overhead gives only the contact oval.
  - Confidence: HIGH — the d=0 peak in calcPointLight guarantees the flash otherwise.
  - Blind spot: the NEAR_FADE value needs in-game tuning.
- **Decision**: FIXED — Critical Implementation Details (near-light fade), Phase 4 §1 contract, manual criterion and Progress 4.12 added.

### F2 — Phase 3 VAO/VBO and shader wiring under-specified

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 3 — §1, §2
- **Detail**:
  - The 6th VAO needs `glGenBuffers(7)`; otherwise `VBO[i+1]` raises an IndexError.
  - `get_array_texture(5)` returns an empty texture.
  - `bind_*()` never calls `glBindBuffer`, so VAOs share the last-bound buffer.
  - Type 5 must go into both vertex-shader branches (`shader.py:59` and `:77`).
- **Fix**: Spell these out in the Phase 3 contracts.
- **Decision**: FIXED — Phase 3 §1 and §2 contracts updated.

### F3 — `lightingEnabled` uniform defaults to 0 (fullbright)

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 1 — §4 Shader: light loop after discard
- **Detail**: GLSL uniforms start at 0. Without explicit initialisation the game renders fullbright, and the smoke run still passes.
- **Fix**: Set it to 1 in `prepare_GL_env` while `entity_shader` is in use.
- **Decision**: FIXED — Phase 1 §4 contract updated.

### F4 — Phase 4 automated perf checks unreliable

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 4 — Success Criteria 4.2, 4.3
- **Detail**: The grep can't limit itself to one function, and a single `avg_frame_ms` comparison against a separate baseline run is noisy.
- **Fix**: The smoke run prints `shadow_ms`. 4.2 gates on `shadow_ms` ≤ 1.0 ms; 4.3 becomes a code-review check.
- **Decision**: FIXED — Phase 1 §7 contract, Phase 4 criteria and §4, Desired End State and brief updated. Progress titles kept, with notes in the phase block.

### F5 — Existing depth quirks change where shadows land

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 3/4 — "shadows climb back walls"
- **Detail**: The primary-wall ADD path uses `10000 − map_y` (`instance_renderer.py:170`), while the generate path uses `tile.z_offset` (`:142`). Portals sit at z_offset −100.
- **Fix**: Use `tile.z_offset` in the ADD path, plus a manual check. Portals are left as they are.
- **Decision**: FIXED — Phase 3 §4 added, manual criterion and Progress 3.9 added.

## Post-triage revision (user question)

- **Question**: How do silhouettes look when the light is to the left or right? Is the correct directional sprite picked?
- **Finding**: The plan's shear projection (`x' = x + d·g.x`, `y' = f + d·g.y`) collapses to a horizontal line for side lights, because the sprite's width stays on screen x.
- **Decision**: FIXED.
  - The projection is now a full ground rotation `p' = (0,f) + x·w + d·g`, with `w ⟂ g` and the sign convention `w_ground = (u.y, −u.x)`.
  - The shadow uses the directional sprite row as seen from the light, through a shared `texture_layer(row, anim, frame)`.
  - Death and overkill keep the current frame.
  - Manual checks 4.13 and 4.14 were added.
