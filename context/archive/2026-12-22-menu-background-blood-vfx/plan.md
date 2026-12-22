# Menu background blood VFX Implementation Plan

## Overview

Bring the menu background painting (`images/menu/main.png`, the hero on a pile of bodies) to life. Blood drips from the
hero's sword: a trickle runs down the blade into the painted strand, a bead swells, breaks off, falls and splashes on the
pile. The rest of the blood shimmers subtly, as if lit by the fire on the right. Everything happens in the background's
own gui-shader pass in image space, so it follows the slow menu pan for free.

## Current State Analysis

- The background is one `GL_wraper` quad (`utilities/menu.py:39-43,193`). The quad is 1480x854, the size of the image
  (`menu_background_image` scales 1480x854 to 1480x854, so the scaling does nothing). It pans 200x134 px
  (`animate_background`, `menu.py:675-770`) and is drawn with `menu_bg_w.draw_object(1)`, i.e. effect `(0,0,0,0)`
  (`menu.py:213`) on every menu screen: main, settings, yes/no, upgrade, shop, pause and results.
- Its texture is a one-layer `GL_TEXTURE_2D_ARRAY` (`images/menu/menu_images.py:6-7`, `utilities/texture_loader.py:get_texture`),
  flipped on upload, so `v_texture.y = 1` is the top of the image.
- The gui shader (`utilities/shader.py:675-866`, `vertex_src2`/`fragment_src2`) takes `effect_params` at attribute 6.
  `effect_params[0]` picks the effect: 1 overlay, 2 HP bar, 3 runic text. **Effect 4 is free.** The shader has **no `time`
  uniform**. `GL_wraper.draw_object` always sends texture indices `(0, 0)`.
- Noise helpers (`lavaHash`/`lavaNoise`, `shader.py:208-217`) exist only in the entity shader string. The gui shader needs
  its own copy.
- The packaging step (`build.ps1:29-30`) copies every `.png` under `images/`, so a new mask PNG ships automatically.
- Sword geometry, measured from the painting (crop with a 20 px grid): the blade point is at about (842, 462). The blade's
  lower edge rises to the crossguard at about (977, 360). A painted blood strand hangs from the lower edge at **x≈875,
  y≈453→482**, with a painted drop below it at about (875, 493). The top of the pile below the strand is at about **y≈510**.
  The fire and its glow are on the right (x > ~900, y ~ 380-560).

## Desired End State

On every menu screen that shows the background:
- Blood on the painting (the sword, the pile, the floor pools) picks up a subtle, flickering warm firelight. A soft wet
  glint drifts slowly over it, and its brightness swings very slowly. The blood looks wet and lit, not filtered.
- Every 3-5 s (each interval different) a thin wet trickle slides down the blade's lower edge into the painted strand.
  A bead swells at the strand's end, stretches, breaks off, falls about 28 px and makes a small splash on the pile. Each
  drip differs a little in size, timing and fall.
- The animation is locked to the painting while it pans.

Verify by opening the game and looking at the main menu, settings, pause, upgrade and shop screens (the user tests;
see memory "user does all testing").

### Key Discoveries:

- UV ↔ image pixel: `px = vec2(v_texture.x * 1480, (1 - v_texture.y) * 854)` (the upload is flipped). The quad and the
  texture are the same size, so 1 image px = 1 screen px.
- `GL_wraper.draw_object(depth, alpha, switcher, effect)` already carries a 4-float effect (`opengl_menu_wraper.py:34`).
  The time can ride in `effect[1]` with no changes to the wrapper.
- Pattern to follow: the runic text effect: shader constants named in caps above the function (`RUNIC_*`,
  `shader.py:802-807`), one function per effect, dispatched in `main()` on `effectNo`.
- `pygame.time.get_ticks()` is already the menu's clock for the title pulse (`menu.py:246`).

## What We're NOT Doing

- No new painted art, and no change to `main.png` itself. The painted drop at about (875, 493) stays: the animated drops
  fall past it, so it reads as an earlier drop. The user may paint it out later; nothing here depends on it.
- No drip from the blade point (842, 462) and no second drip source.
- No animation outside the blood mask: no flicker of the fire, smoke or embers themselves.
- Nothing in the game world, and no change to the entity shader.
- No per-screen switch: the effect plays everywhere the background is drawn.
- No Python-side drip state: the drips come from the shader's time and a hash.

## Implementation Approach

A two-layer texture array for the background: layer 0 is the painting, layer 1 the blood mask (R = how wet the blood is,
G = how much the fire lights it). New gui shader effect 4 (`MenuBlood`) samples both at the same UV and does two things:
1. **Light.** Where `mask.r > 0`: a warm ember-tinted gain scaled by `mask.g` and a flicker (a few incommensurate sines
   plus noise over time), a slow wet glint (a noise band drifting over the image, gated by `mask.r`), and a very slow
   brightness swing. All of it is subtle: the flicker is about ±10-15% on fully lit blood.
2. **Drip** (by formula, in image pixels). A fixed slot of 4 s per drip, and each slot starts its drip at a hashed jitter
   of 0-1 s, which gives intervals of 3-5 s. Within a slot: trickle (slides along the lower-edge line into the strand and
   down to its end, leaving a briefly wetter trail), then the bead swells, stretches, breaks off, falls under gravity and
   splashes. Size, swell time and fall length are hashed per slot. Drawn as small SDF shapes in a fresh-blood colour,
   with a fire highlight on the right side of the drop.

The mask comes from a tool script, auto-generated now. The user cleans it up by hand between the phases, and Phase 2
tunes the light on the cleaned mask.

## Critical Implementation Details

- **Precision of time.** Send `pygame.time.get_ticks() / 1000.0` (seconds since start). It stays a small float for hours,
  so float32 is fine. Compute the slot index with `floor(time / SLOT)` and hash that, never `time` itself.
- **The mask must never be overwritten by the tool once hand-edited.** The generator refuses to write over an existing
  `main_blood.png` unless `--force` is given, and says so.
- **Bilinear sampling and the drip.** The drip is analytic and does not use the texture, so it stays sharp. Keep its
  shapes at least 1.5 px wide with a soft edge (smoothstep over about 1 px). A thinner shape shimmers while the background
  pans by fractional pixels.

## Phase 1: Blood mask and firelit blood

### Overview

Generate the blood mask, load the background as a two-layer texture, and add gui shader effect 4 with the firelight,
sheen and swing. Visible right away on the auto mask.

### Changes Required:

#### 1. Mask generator

**File**: `tools/make_menu_blood_mask.py` (new)

**Intent**: Build `images/menu/main_blood.png` from the painting. It is the starting point for the hand cleanup, and it
can rebuild the mask if the painting changes.

**Contract**: Run from the repo root with `./venv/Scripts/python.exe tools/make_menu_blood_mask.py [--force] [--preview <path>]`.
Headless (`SDL_VIDEODRIVER=dummy`, like `tools/check_menu_text.py`). Output: RGB PNG, 1480x854.
- R (wetness): red-dominant pixels (red clearly above green and blue, saturation over a threshold), soft edged (a slight
  blur), with a few named exclusion rectangles over the hero's skin (torso, arms, face) and the gold belt. Constants are
  at the top of the file, each commented with what it covers.
- G (firelight): R times the fire's reach: strongest near the fire on the right (x ~900-1300, y ~380-560), falling off
  smoothly to near zero on the cold left side.
- B: 0, reserved.
- It refuses to overwrite an existing mask without `--force`. `--preview` writes the painting with the mask overlaid in
  bright green (for checking by eye; write the preview outside `images/`, or the build would ship it).

#### 2. Two-layer texture loader

**File**: `utilities/texture_loader.py`

**Intent**: Upload several same-sized surfaces as the layers of one `GL_TEXTURE_2D_ARRAY`, so the background and its
mask share one texture binding.

**Contract**: a new `get_texture_layers(surfaces, mode=GL_LINEAR)`. All surfaces have the same size (raise a
`ValueError` naming both sizes otherwise). Each is flipped like in `get_texture`. Layer i = surfaces[i]. Returns the
texture id. `get_texture` stays unchanged.

#### 3. Load the mask

**File**: `images/menu/menu_images.py`

**Intent**: Load `images/menu/main_blood.png` and build `menu_background_texel` from `[painting, mask]`.

**Contract**: `menu_background_texel` becomes the two-layer array (layer 0 the painting, layer 1 the mask). A short comment
says what the mask's channels mean and points to the tool.

#### 4. Gui shader effect 4: firelit blood

**File**: `utilities/shader.py` (`fragment_src2`)

**Intent**: Animate the masked blood as if the firelight changes.

**Contract**:
- Copy small hash and value-noise helpers into `fragment_src2`, with their own names (e.g. `bgHash`, `bgNoise`).
- Constants in caps above the function, in the `RUNIC_*` style, commented: image size (1480, 854), fire tint (Ember
  `#FF5C0D` and White heat `#FFDB73` from the art style), flicker depth, sheen strength, sheen drift speed, swing depth and
  period.
- `vec4 MenuBlood(float time)`: samples layer 0 (`z_texture0`) and layer 1 at `v_texture`, then applies the light terms
  described in the Implementation Approach. The result never darkens the blood below its painted colour by more than the
  swing, and it never turns non-blood pixels (mask 0) any other colour.
- Dispatched in `main()` with `if (effectNo == 4) texel = MenuBlood(effect_params[1]);` before `DiscardTransparent`.
  The background is opaque, so nothing is discarded.
- Note effect 4 = menu background in the comment block above `main()` (or next to the dispatch).

#### 5. Draw the background with effect 4

**File**: `utilities/menu.py`

**Intent**: Pass the effect and the time when the background is drawn.

**Contract**: `draw_menu_elements` calls `menu_bg_w.draw_object(1, effect=(4, pygame.time.get_ticks() / 1000.0, 0, 0))`.
It is the only background draw call, so every screen gets the effect.

### Success Criteria:

#### Automated Verification:

- The mask tool runs and writes a 1480x854 RGB mask: `./venv/Scripts/python.exe tools/make_menu_blood_mask.py --preview <scratch>/blood_preview.png`
- Running the tool again without `--force` refuses and leaves the file as it was
- The changed modules compile: `./venv/Scripts/python.exe -m py_compile utilities/texture_loader.py utilities/shader.py utilities/menu.py images/menu/menu_images.py tools/make_menu_blood_mask.py`
- Menu text check still passes: `./venv/Scripts/python.exe tools/check_menu_text.py`

#### Manual Verification:

- The game starts to the main menu with no shader-compile error (`crash.log` empty)
- On the main menu, the blood on the pile and the sword flickers softly warm, strongest near the fire; a slow wet glint
  drifts over it; the left side's floor pools barely change
- The painting outside the blood (stone, skin, the gold belt) looks exactly as before
- Settings, pause, upgrade and shop screens show the same effect; the animation stays fixed to the painting while it pans
- **Gate: the user cleans up `images/menu/main_blood.png` in Photoshop** (removes skin and leftover false hits, paints
  in the dark floor pools, adjusts G where the fire should reach) and commits it before Phase 2

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual
confirmation from the human that the manual testing was successful and the hand-cleaned mask is in place before
proceeding to the next phase.

---

## Phase 2: Sword drip, final tune and docs

### Overview

Add the analytic drip (trickle, bead, fall, splash) to effect 4. Tune the light on the hand-cleaned mask. Update the docs.

### Changes Required:

#### 1. The drip

**File**: `utilities/shader.py` (`fragment_src2`)

**Intent**: Blood keeps dripping from the sword: a wet trickle down the blade's lower edge into the painted strand, a
bead swelling at the strand's end, breaking off, falling onto the pile and splashing.

**Contract**:
- Constants in image pixels, commented with what they are. Measure them on a zoomed crop of `main.png` before tuning.
  The values found while planning: the trickle starts on the lower edge at about (925, 412). The lower edge meets the
  strand at about (875, 452). The strand ends at about (875, 482). The landing is at about y 510. The slot is 4 s, with a
  jitter of 0-1 s.
- `vec4 SwordDrip(vec2 px, float time)` returns a straight-alpha colour. `MenuBlood` composites it over the lit painting
  with `Over`. Per slot `n = floor(time / 4.0)`, hash `n` for: start jitter (0-1 s), bead size (about 2.5-4 px radius at
  break-off), swell time (about 0.6-1.0 s), fall length (±4 px around the landing).
- Phases in a slot, after the jitter:
  - **trickle**: about 0.8-1.2 s. A small elongated wet blob along the lower-edge segment, then down the strand, leaving
    a trail. The trail is a slightly darker, glossier line along the path, fading over about 1.5 s.
  - **swell**: the bead grows at the strand's end.
  - **stretch and break**: the bead elongates downward and the neck thins to nothing, about 0.15 s.
  - **fall**: gravity, `y = y0 + 0.5 * g * t^2`, with g chosen so the 28 px fall takes about 0.2-0.25 s. The drop is
    slightly elongated along its motion.
  - **splash**: about 0.3 s. A tiny flattened ring and 2-3 droplets kicked up a few px, fading out.
- Colours from the art style: fresh blood `#8E0F0F` body, old blood `#3D0806` rim. Hit red `#CC1A1A` to White heat
  highlight on the fire side (right) of the bead and drop, scaled by the same flicker as the light, so the drip and the
  pile flicker together.
- Every shape has a soft edge of about 1 px and is at least 1.5 px wide (see Critical Implementation Details).

#### 2. Final light tune on the hand mask

**File**: `utilities/shader.py`

**Intent**: Re-tune the Phase 1 light constants on the cleaned mask until the result reads as "subtle" (the user's choice):
alive, never a filter.

**Contract**: only the constant values of effect 4 change.

#### 3. Docs

**Files**: `AGENTS.md`, `context/foundation/art-style.md`

**Intent**: Record the new pieces where the next agent looks for them.

**Contract**:
- AGENTS.md, Layout: mention under `menu.py` / `menu_images.py` that the background is a two-layer texture (painting
  plus `main_blood.png` mask, R wet / G firelight) drawn with gui shader effect 4 (firelit blood and the sword drip),
  and list `tools/make_menu_blood_mask.py` (refuses to overwrite a hand-edited mask without `--force`). In "Rendering
  pipeline", give the gui shader's effect numbers: 1 overlay, 2 HP bar, 3 runic text, 4 menu background.
- art-style.md: in the "What exists today" table, the menu background row now notes the new painting with the animated
  blood and drip.

### Success Criteria:

#### Automated Verification:

- The changed modules compile: `./venv/Scripts/python.exe -m py_compile utilities/shader.py`
- Menu text check still passes: `./venv/Scripts/python.exe tools/check_menu_text.py`

#### Manual Verification:

- A trickle runs down the blade's lower edge into the painted strand. A bead swells at its end, breaks off, falls onto
  the pile and splashes, every 3-5 s, each drip a little different
- The drip stays sharp and fixed to the sword while the background pans (no shimmer, no sliding)
- The bead's highlight flickers with the firelight on the pile
- The blood light looks right on the hand-cleaned mask: subtle, warm, strongest near the fire
- No regressions: the runic title and buttons, the sliders, and the upgrade and shop screens look and work as before

**Implementation Note**: After completing this phase and all automated verification passes, pause for the human's final
look.

---

## Testing Strategy

### Unit Tests:

- None (no test suite). The mask tool's output size and its refusal to overwrite are checked by running it.

### Manual Testing Steps:

1. Start the game and wait on the main menu for 20 s: watch at least 4 drips and check that their timing and size vary.
2. Watch the pile and the sword for the warm flicker and the glint, and compare the left floor pools with the right.
3. Open settings, the yes/no prompt, a run's pause menu, the floor upgrade (U in game) and the shop (O in game): the effect
   is on each.
4. Check that the stone, the skin and the gold look like the static painting.

## Performance Considerations

A single full-screen quad. The extra cost is one more texture sample, a few noise calls and a few SDF shapes per pixel.
That is negligible, and the menu caps at 60 fps. Evaluate the drip SDFs only inside a bounding box around the sword and
the landing (about x 860-940, y 400-520), with an early return elsewhere.

## References

- Change notes: `context/changes/menu-background-blood-vfx/change.md`
- Effect pattern to follow: runic text, `utilities/shader.py:796-844`
- Noise helpers to copy: `utilities/shader.py:208-217`
- Background draw: `utilities/menu.py:193,213`; pan: `utilities/menu.py:675-770`
- Palette: `context/foundation/art-style.md` §3

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Blood mask and firelit blood

#### Automated

- [x] 1.1 The mask tool runs and writes a 1480x854 RGB mask — 6beafba
- [x] 1.2 Running the tool again without --force refuses and leaves the file as it was — 6beafba
- [x] 1.3 The changed modules compile — 6beafba
- [x] 1.4 Menu text check still passes — 6beafba

#### Manual

- [x] 1.5 The game starts to the main menu with no shader-compile error — 6beafba
- [x] 1.6 Blood on the pile and the sword flickers softly warm, strongest near the fire, with a slow drifting glint — 6beafba
- [x] 1.7 The painting outside the blood looks exactly as before — 6beafba
- [x] 1.8 Every background screen shows the effect, fixed to the painting while it pans — 6beafba
- [x] 1.9 Gate: the user has cleaned up and committed the blood mask — 6beafba

### Phase 2: Sword drip, final tune and docs

#### Automated

- [x] 2.1 The changed modules compile — 41b2215
- [x] 2.2 Menu text check still passes — 41b2215

#### Manual

- [x] 2.3 Trickle, bead, break, fall and splash every 3-5 s, each drip different — 41b2215
- [x] 2.4 The drip stays sharp and fixed to the sword while the background pans — 41b2215
- [x] 2.5 The bead's highlight flickers with the firelight — 41b2215
- [x] 2.6 The blood light looks right on the hand-cleaned mask — 41b2215
- [x] 2.7 No regressions in the menu text, sliders, upgrade and shop screens — 41b2215
