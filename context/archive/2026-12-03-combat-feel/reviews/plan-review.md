<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Combat Feel Implementation Plan

- **Plan**: context/changes/combat-feel/plan.md
- **Mode**: Deep
- **Date**: 2026-12-03
- **Verdict**: REVISE → SOUND after triage (all 5 findings fixed)
- **Findings**: 2 critical, 3 warnings, 0 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | WARNING |
| Blind Spots | FAIL |
| Plan Completeness | WARNING |

## Grounding

- **Paths:** 14/14 present.
- **Symbols:** 6/6 found: `take_damage` ×2, `update_camera`, `adjust_delta_time`, `bump_entity_back`, `projectile_vs_entity_collision`.
- **Brief ↔ plan:** consistent.
- **Progress ↔ Phase:** 4/4 phases, 35/35 criteria mirrored at review time (39/39 after the F5 fix).

## Findings

### F1 — Hit-stop with dt = 0 crashes bump_entity_back

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Critical Implementation Details (Hit-stop timing); Phase 1 §5
- **Detail**: The plan scales `t_ctrl.dt` "toward 0" during hit-stop. `collision_manager.py:464` divides by it: `entity_sprite.speed_vector = bounce_vector[0]/t_ctrl.dt, ...`. With a full freeze (dt = 0), the hero bumping into a monster during a hit-stop raises ZeroDivisionError. This is the most common situation in melee.
- **Fix**: Floor the hit-stop time scale at a small positive value (e.g. 0.05, a "near-freeze"). Add "never let dt reach 0, because `bump_entity_back` divides by it" to Critical Implementation Details.
- **Decision**: FIXED (time scale floored at HITSTOP_TIME_SCALE = 0.05; noted in Critical Implementation Details)

### F2 — Hit-flash via v_color.r would turn every tile white

- **Severity**: ❌ CRITICAL
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Architectural Fitness
- **Location**: Phase 1 §4–5 (Feedback module contract, shader wiring)
- **Detail**: The plan mixes the lit output toward white by `v_color.r`, assuming the rgb is unused, and claims "nothing changes visually until a flash is set". That is not true:
  - Tiles are created with `color = [1,1,1,1]` (`entities/level/tile.py:34`) and render through the same lit path.
  - The flash would therefore be fully on for the whole level.
  - The fragment shader can't tell object types apart: there is no type varying, and tiles and characters both reach the lit branch.
- **Fix**: In the vertex shader, add a dedicated `v_flash` varying: `a_color.r` for object type 1 (characters), 0 for everything else. Mix by `v_flash` in the fragment shader. Keep using `sprite.color[0]` as the flash value on characters; it stays independent of `effect_params`, which the dash blur also uses on the hero.
- **Decision**: FIXED (characters-only v_flash varying; plan Current State, Key Discoveries and Phase 1 §4–5 updated)

### F3 — Lava sink can't reuse the Lich's portal alpha-map

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Plan Completeness
- **Location**: Critical Implementation Details (Lava entry); Phase 2 §7
- **Detail**:
  - The plan reuses alpha-map layer 243 with a ramping `alpha_thresh` to dissolve a monster into lava.
  - Layer 243 is the Iron Lich's portal-exit reveal (`cutscene_manager.py:103`). It is a one-off mask authored for that sprite and that moment (user's note), not a generic sink.
  - On an Ettin or Bishop it would produce the wrong shape, or nothing.
  - The user is open to any other shader solution.
- **Fix A ⭐ Recommended**: A procedural sink effect on the character path (`effect_params.w == 5`), with sink depth in `.x` and the feet pivot in `.y`.
  - The fragment shader discards texels below a cut line that rises from the feet over about 0.6 s, and adds a hot orange emissive rim just above the cut.
  - The sprite drifts slightly down and towards the lava, and an impact light flashes.
  - Shadows are suppressed while sinking.
  - Strength: works for any sprite with no art, reads clearly as "sinking into lava", and fits the existing `effect_params.w` dispatch (1 blur, 2 silhouette, 3 oval, 4 lava).
  - Tradeoff: one more shader branch (about 10 lines) and an effect id to document.
  - Confidence: HIGH, because the character quad's local y and the feet pivot (`IDC/256`) are already used by the silhouette path.
  - Blind spot: the cut line is horizontal in quad space. That's fine for upright sprites; for dying-pose frames it may look slightly off.
- **Fix B**: Tint and fade: ramp the sprite towards hot orange through the new flash varying (F2), and fade alpha via `color[3]`, as the summon fade does. No new effect id.
  - Strength: reuses F2's varying plus an existing alpha path; minimal shader work.
  - Tradeoff: reads as "burned up" rather than "sank in"; less satisfying.
  - Confidence: HIGH, since both channels already exist.
  - Blind spot: `color[3]` also scales the shadows, which is fine because they're suppressed anyway.
- **Decision**: FIXED via Fix A (procedural cut-line sink, effect id 5; plan, Progress 2.7 and brief updated)

### F4 — Projectile pass-through guard placed at the wrong level

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 1 §2 (Invulnerability and pass-through)
- **Detail**:
  - The plan adds "a guard in the projectile-vs-hero check, before `has_impacted`".
  - `projectile_vs_entity_collision` (`collision_manager.py:99-111`) is generic: it loops over `direct_proximity_characters` and is called from three places — monster movement (`monster.py:335`), hero movement (`player.py:207`) and the projectile's own update (`projectile.py:187`).
  - A guard on the hero-movement call alone would miss the projectile-driven check, so projectiles would still burst on a dashing hero.
- **Fix**: Put the guard inside the per-character loop of `projectile_vs_entity_collision`: skip a character that `is_invulnerable()`. This covers all three call sites.
- **Decision**: FIXED (guard moved inside projectile_vs_entity_collision loop; Phase 1 §2 updated)

### F5 — New input-driven paths have no automated coverage

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Blind Spots
- **Location**: Testing Strategy; every phase's Automated Verification
- **Detail**:
  - `PITS_SMOKE` never presses keys, so it never runs any of the new code: dash, i-frames, knockback, slams, stun, lava sink, pull, recovery, combo chain, dash-attack and swap follow-ups.
  - Every automated check after Phase 1 is the same smoke run, so crashes in these paths (the far-proximity list edge cases and empty paths the plan itself flags) surface only during manual play.
- **Fix**: Add a scripted autoplay mode to the smoke run in Phase 1, extended each phase (e.g. `PITS_SMOKE_AUTOPLAY=1`):
  - The hero aims at the nearest monster, attacks and presses on the combo window, dashes every N frames and pulls on cooldown.
  - From Phase 2 it also teleports a monster next to the lava pool and launches it.
  - Each phase's automated criteria then run with autoplay.
  - Strength: fits the existing smoke harness (no test framework), and exercises every new path headless in about 10 s.
  - Tradeoff: about 40–60 lines of debug-only input code to keep in step with new mechanics.
  - Confidence: MED. It won't judge feel, but it catches exceptions.
  - Blind spot: a random-ish autoplay may not hit rare orderings (e.g. death mid-combo); a seeded sequence helps.
- **Decision**: FIXED (seeded PITS_SMOKE_AUTOPLAY mode added in Phase 1 §7 and extended per phase; automated criteria and Progress updated)
