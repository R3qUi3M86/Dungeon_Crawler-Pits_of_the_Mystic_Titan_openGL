# Menu background blood VFX — Plan Brief

> Full plan: `context/changes/menu-background-blood-vfx/plan.md`

## What & Why

The new menu painting (the hero on a pile of bodies) is static. We make blood drip from the hero's sword, and the other
blood on the painting shimmer as if the fire's light changes, so the menu feels alive while staying slow and ceremonial.

## Starting Point

The background is a single 1480x854 quad drawn by the gui shader with no effect (`utilities/menu.py:213`). It pans
slowly, and every menu screen draws it. The gui shader has effects 1-3 (overlay, HP bar, runic text) and no time uniform.
The painting already has a blood strand hanging from the blade at x≈875.

## Desired End State

On every menu screen, the blood flickers subtly warm, strongest near the fire, with a slow drifting wet glint. Every 3-5 s
a trickle runs down the blade into the painted strand, a bead swells, breaks off, falls onto the pile and splashes. Each
drip is a little different, and all of it stays locked to the panning painting.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Where the effect lives | Gui shader effect 4 on the background quad, in image space, time in `effect_params[1]` | Follows the pan for free; no new render pass |
| Blood mask | `images/menu/main_blood.png` (R wet, G firelight) as layer 1 of the background's texture array | Lets the shader touch only blood |
| Mask workflow | Auto-generate first; the user cleans it in Photoshop between phases; the tool never overwrites without `--force` | Visible early, tuned on the final mask |
| Screens | Every screen that shows the background | One code path; no freeze when opening settings |
| Light strength | Subtle (about ±10-15% flicker, soft glint, slow swing) | Alive, not a filter; fits the menu mood |
| Drip rhythm | A 4 s slot with 0-1 s hashed jitter, giving 3-5 s intervals; size, swell and fall hashed per drip | Never reads as a loop; no Python state |
| Drip look | Trickle down the blade, bead, break, fall, small splash | The user wanted the trickle as well |
| Drip origin | The painted strand (x≈875, end y≈482, landing y≈510) | Agrees with the painting; a single source |

## Scope

**In scope:** mask generator tool, two-layer texture loader, gui shader effect 4 (light and drip), the background draw
call, docs (AGENTS.md, art-style.md).

**Out of scope:** changes to the painting (the painted drop at ~493 stays), a drip from the blade point, animating the
fire or smoke, the entity shader and the game world, per-screen toggles.

## Architecture / Approach

`menu_images.py` loads the painting and the mask into one `GL_TEXTURE_2D_ARRAY` (`texture_loader.get_texture_layers`).
`menu.draw_menu_elements` draws the background with `effect=(4, seconds, 0, 0)`. In `fragment_src2`, `MenuBlood(time)`
samples both layers and lights the masked blood (ember tint × G × flicker, a noise-band glint × R, a slow swing). It then
composites `SwordDrip(px, time)`, an analytic SDF drip in image pixels that is evaluated only in a box around the sword.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Blood mask and firelit blood | Mask tool + auto mask, two-layer texture, effect 4 light; then **the user's Photoshop gate** | The auto mask catches skin, so the early look is rough until cleanup |
| 2. Sword drip, final tune and docs | Trickle, bead, fall and splash; light re-tuned on the clean mask; docs | A drip a few px wide can shimmer while the background pans; needs soft edges of at least 1.5 px |

**Prerequisites:** none. The new painting is already in `images/menu/main.png`.
**Estimated effort:** about 2 sessions, plus the user's mask cleanup.

## Open Risks & Assumptions

- The sword coordinates were measured by eye on a zoomed crop; the implementer re-measures them before tuning.
- The fall is short (about 28 px), so the splash has to stay small to sit believably on the painted bodies.
- The menu is tested by the user only (no automated visual check). The automated checks cover only compilation, the
  mask tool and the menu text check.

## Success Criteria (Summary)

- The blood on the painting looks wet and firelit, never filtered. Stone, skin and gold are unchanged.
- A believable drip from the sword every few seconds, each a little different, locked to the painting as it pans.
