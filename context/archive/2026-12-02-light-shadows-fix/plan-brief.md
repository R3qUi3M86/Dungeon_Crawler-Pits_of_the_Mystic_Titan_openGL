# Light Sources Fix & Dynamic Shadows — Plan Brief

> Full plan: `context/changes/light-shadows-fix/plan.md`
> Research: `context/changes/light-shadows-fix/research.md`

## What & Why

The lights added in commit `c2ebb02` make **every** item glow, including coins, corpses and vase rubble. Shadows were dropped during the OpenGL port and never came back. This change:
- limits light to real light sources and makes lights look right (colour, no white blow-out, light on the flame);
- brings back shadows that react to those lights: ovals for everything, plus animated character silhouettes that lean away from nearby lights.

## Starting Point

- Lights are collected as a side effect of building the instance buffers, uncapped, with no brightness limit.
- `item.py:113-115` sets `is_light_source = True` for every item.
- Shadow size tables, empty `### Shadows ###` placeholders and the 16 old oval PNGs are left over from the pygame version, all unused.

## Desired End State

- Only torches, flame pedestals, necro items, the Lich Eye, the full ruby pedestal, flasks, the player's lantern, magic projectiles and portal/summon effects emit light. Each light has a colour, and overlaps brighten smoothly.
- Every entity has an oval shadow. Projectiles get tinted glow ovals on the floor.
- Characters also cast up to 3 animated silhouettes leaning away from their strongest lights. They fade smoothly between lights.
- Shadows darken whatever stands behind their caster.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
|---|---|---|---|
| Which items glow | Torches, flame pedestals, necro items, Lich Eye, full ruby pedestal, quartz flask | Fire plus magic and puzzle objects; everything else stays dark | Research + Plan |
| Light config | Per-name dicts (like `ITEM_DISPLAY_CORRECTION`) | Follows the existing codebase convention | Research |
| Light collection | New GL-free `utilities/lighting.py`, run before buffer building, capped at 100 (nearest first) | Fixes the ordering problem and the uncapped shader loop | Research + Plan |
| Projectile/effect lights | NECRO_BALL, MAGIC_MISSILE, RED_ORB, portal, summon | Big visual payoff in dark corridors; count is capped | Plan |
| Brightness limit | Soft curve `1 − e^(−k·sum)` above ambient | Overlaps brighten but never wash out | Plan |
| Light colour | Per-light colour, packed into 2 `vec4[100]` uniforms | Atmosphere at low cost; packing keeps it portable | Plan |
| Shadow technique | Ovals for all + per-light character silhouettes (max 3) + faint contact oval | Plausible with several lights, no cancel-out special cases | Plan |
| Multiple lights | Each of the 3 strongest lights casts its own silhouette; smooth fade on rank changes | Avoids popping in torch-lined halls | Plan |
| Silhouette geometry | Full ground rotation (width axis ⟂ shadow direction) + the directional sprite row the light sees | A plain slant collapses side shadows to a line; the light's-view row gives correct profiles and is never mirrored | Plan (post-review question) |
| Player lantern | Never shadows the player; does cast monsters' shadows | The player's own direction is undefined; lantern shadows add atmosphere | Plan |
| Shadow receivers | Caster-depth shadows (pass after entities, depth writes off) | Shadows fall on characters, items and back walls behind the caster at no GPU cost | Plan |
| Item / projectile shadows | Items: ovals only. Projectiles: tinted glow ovals | Cheap, grounded; restores the old glow-shadow look | Plan |
| Special states | Dying keep silhouettes, corpses keep the oval, rubble none, wall torches none, boss shadow dissolves with the boss | Matches what the player expects visually | Plan |
| Verification | Debug keys L/H/I + test-map showcase + `PITS_SMOKE` autostart run | No test suite; this gives repeatable checks | Plan |
| Performance | numpy only for light maths; light + shadow work ≤ 1.0 ms/frame (`shadow_ms`) | Measured 0.3 ms with numpy vs 1.8 ms in pure Python | Plan (benchmark) + review F4 |

## Scope

**In scope:**
- the item light fix;
- the lighting module and 100-light cap;
- light colour, the soft curve, flame placement and flicker;
- projectile and effect lights;
- the oval shadow pass;
- character silhouettes;
- debug keys, the test map and the smoke run.

**Out of scope:**
- light occlusion (shadow maps or ray casting);
- silhouettes for items or projectiles;
- monster self-glow;
- lava or tile lights;
- pytest;
- unrelated bugs (`gui_manager` global, list mutation, `test_map` default).

## Architecture / Approach

Per frame:
1. update the entities;
2. `lighting.collect()` builds the light set (numpy, capped);
3. the instance buffers are built, including a shadow buffer whose silhouettes are weighted by lighting;
4. draw tiles, then entities (depth writes on), then the **shadow pass** (depth writes off; each shadow at its caster's depth − 0.5).

The existing `GL_LESS` depth test places each shadow on whatever is farther away than its caster.

Silhouettes reuse the character texture array, picking the directional sprite row the light sees. A feet-pivoted ground projection in the vertex shader (pivot = IMAGE_DISPLAY_CORRECTION / 256) rotates and flattens each one onto the floor, with the sprite's width kept perpendicular to the shadow direction. Shadow fragments skip lighting.

## Phases at a Glance

| Phase | What it delivers | Key risk |
|---|---|---|
| 1. Lighting core + debug tooling | Only real lights glow; capped; light loop after discard; L/I keys, test map, smoke run | Smoke autostart must not break the normal menu flow |
| 2. Light look | Colour, soft ceiling, flame offset and flicker, projectile and effect lights | Colour and softness need eyeball tuning |
| 3. Oval shadow pass | Ovals for all entities, tinted projectile ovals, caster-depth pass, H key | Depth epsilon and depth-mask state handling |
| 4. Character silhouettes | Up to 3 per-light silhouettes with smooth handoff, light's-view sprite rows, rotation projection; perf check | Sector-to-row rotation sign (verified by the east-side test); odd shapes in attack and death frames |

**Prerequisites:** commit or stash the existing unrelated working-tree edits (`main.py`, `sound_player.py`, `entity_manager.py`).
**Estimated effort:** about 3–4 sessions across 4 phases. Phase 4 is the largest.

## Open Risks & Assumptions

- Silhouettes from attack-swing and death frames may look noisy. Mitigation: opacity and length tuning; the fallback is to reduce K or shorten the length.
- Light colours, softness `k`, and shadow opacity and lengths are starting values that need in-game tuning.
- The test map's tile coordinates for the showcase must land on valid floor and wall-adjacent tiles.
- Assumes the numpy light maths exactly mirrors `calcPointLight`; a mismatch makes shadows disagree with the visible light pools.
- A light sitting on a caster (a projectile flying through it, a pickup under it) gives that light no silhouette, fading out within ~24 px (review F1).

## Success Criteria (Summary)

- Only intended objects glow, in colour; there is no white blow-out, and the light count stays ≤ 100.
- Every entity is grounded by a shadow. Characters cast animated shadows that lean away from nearby lights, fade smoothly, and darken whatever is behind them.
- The `PITS_SMOKE` run passes every phase, and `shadow_ms` stays ≤ 1.0 ms.
