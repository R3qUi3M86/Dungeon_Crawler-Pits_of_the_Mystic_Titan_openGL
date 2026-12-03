# Light Sources Fix & Dynamic Shadows Implementation Plan

## Overview

Make only real light sources glow, give lights colour and a soft brightness ceiling, and let magic projectiles and spell effects carry light. Then bring back shadows:
- procedural oval shadows for every entity;
- per-light character silhouette shadows: the current animation frame, flattened onto the floor and leaning away from each of the up to 3 strongest lights, with smooth handoff between lights;
- every shadow drawn at its caster's depth, so it falls onto characters, items and back walls behind the caster.

## Current State Analysis

**Lights**
- Lighting was added in `c2ebb02` as a side effect of building instance buffers. `generate_character_instance_buffer` and `generate_item_instance_buffer` append position, shape and intensity to module lists in `instance_renderer.py`. `set_lights()` uploads them; `reset_lights()` clears them after drawing.
- `Item.__init__` makes **every** item a light (`entities/items/item.py:113-115`), including vase rubble, which is never removed from the lists (`item.py:395-403`).
- Projectiles and effects have no light attributes, and their generators collect no lights.
- Python never caps the light count. The shader arrays hold 100 (`utilities/shader.py:107-112`).
- The summed light has no upper clamp (`shader.py:154-158`).
- `lightColor` is a dead uniform.
- The fragment shader runs the light loop for every fragment **before** the transparency discard (`shader.py:154-158` vs `:170-175`).

**Shadows**
- Shadows were removed during the GL port (ff736e7, 8b94328, 82e1527).
- Still present but unused:
  - `MONSTER_SHADOW_SIZE` (`monster.py:27`);
  - `PROJECTILE_SHADOW_SIZE_DICT` (`projectile.py:22`);
  - `Item.get_shadow_size()` (`item.py:214-219`);
  - `SIZE_*` (`constants.py:24-27`);
  - empty `### Shadows ###` placeholders (`player.py:55`, `monster.py:85`, `item.py:117`).
- Old pixel sizes: tiny 27×14, small 40×22, medium 60×33, large 80×44.
- Old projectile glow colours: `PROJECTILE_GLOW_DICT` at `87b058e:entities/projectiles/projectile.py:23`. Bolt green, NECRO_BALL red, MAGIC_MISSILE green, SPIKE_BALL and SPIKE_SHARD blue, RED_ORB red, WHIRLWIND none.

**Pipeline constraints** (full detail in `research.md` §4)
- One instanced draw call per object type, rebuilt every frame from Python. The per-instance layout is 31 floats (124 B) through `bind_atrib_pointers()` (`instance_renderer.py:371-400`).
- For object types 1, 2 and 4, `model` is packed: translation `model[0]`, rotation `model[1].z`, scale `model[2]`. `model[3]` is free.
- Depth is `a_offset.z = 10000 − map_y` (larger is closer). Floor tiles are z = 10, back walls z = 15. `GL_LESS`, with depth writes always on.
- Quad sizes: characters 256×256 (`player.py:20`, `monster.py:51`); items and projectiles 128×128.
- Feet sit `IMAGE_DISPLAY_CORRECTION` (IDC) px above the quad bottom:
  - player 72;
  - Ettin 85, Bishop 88, Lich 88;
  - items: per-name table (`item.py:16`);
  - projectiles −36, drawn above their ground point.
- No test suite. The game launches cleanly with `./venv/Scripts/python.exe main.py`.
- Dev GPU: RTX 3070 Ti, 4096 fragment uniform components, 16 vertex attributes.

## Desired End State

**Lighting**
- Only torches, flame pedestals, necro items, the Lich Eye, the full ruby pedestal, quartz flasks, the player's lantern, magic projectiles (NECRO_BALL, MAGIC_MISSILE, RED_ORB) and portal/summon effects emit light.
- Each light has a colour. Torch lights sit on the flame and flicker in brightness with the flame animation.
- Overlapping lights brighten smoothly but never wash out to white.
- At most 100 lights reach the shader, nearest to the hero first.

**Shadows**
- Every character has a faint contact oval and up to 3 silhouette shadows, each leaning away from one of its strongest lights.
- A silhouette's darkness follows that light's strength at the character, and its length grows with distance.
- Silhouettes fade in and out smoothly when light ranks change; nothing pops.
- The player's lantern does not shadow the player, but it does cast monsters' shadows.
- Items get ovals: none for wall torches or rubble.
- Projectiles get tinted glow ovals on the floor under them.
- Shadows darken whatever lies behind their caster (floor, characters, items, back walls), never the caster itself or things in front of it.
- Dying characters keep their silhouettes; corpses keep only the contact oval. The boss's shadow dissolves with the boss in the entry cutscene.

**Tooling**
- Debug keys: L toggles lighting, H toggles shadows, I prints light and shadow counts.
- The test map showcases every case.
- An autostart smoke run (`PITS_SMOKE=<frames>`) renders real game frames and exits 0, printing the average frame time.

**Performance**
- Light collection plus shadow work costs ≤ 1.0 ms per frame (`shadow_ms` in the smoke run), and the test map holds 60 fps.

### Key Discoveries:

- `entities/items/item.py:113-115`: the unconditional `is_light_source = True` that causes the reported bug.
- `entities/items/item.py:16-27`: per-name dict convention (`ITEM_DISPLAY_CORRECTION`, `item_anim_len`) to follow for light and shadow tables.
- `entities/items/item.py:376-379`: torch and pedestal random-frame flicker, the hook for intensity flicker.
- `utilities/instance_renderer.py:225-354`: per-type buffer generators. Lights are currently collected inside the character and item generators.
- `utilities/entity_manager.py:341-372`: per-frame update, then `generate_*`. The new light collection goes between them.
- `utilities/shader.py:53-86`: vertex shader. The type 1/2/4 packed-TRS branch, and `effect_params` zeroed for types above 4 (`:81-85`).
- `utilities/shader.py:104-180`: light uniforms, `calcPointLight`, combine, switcher paths. `dirBlur` uses `effect_params.w == 1`.
- `main.py:213-228`: `draw_sprites` order. The shadow pass goes after `render_projectiles()`, before `reset_lights()` (which is removed).
- `utilities/cutscene_manager.py:103-117`: boss dissolve via alpha-map layer 243 and `alpha_thresh` 0.58→0.
- Benchmark (this session, the game's venv): numpy light strengths plus top-3 for 40 characters × 60 lights takes 0.10 ms; 160 extra shadow instances take 0.19 ms. The same maths in pure Python takes 1.83 ms, which is why numpy is mandatory.

## What We're NOT Doing

- **Light occlusion.** Characters and walls do not block light; there are no shadow maps or 2D ray casting.
- **Silhouette shadows for items or projectiles.** Items get ovals only; projectiles get tinted ovals only.
- **Monster self-glow.** Dark Bishop and Iron Lich do not emit light.
- **Lava or tile-based lights.** No emissive tiles.
- **Shadows wrapped over a receiving sprite's body.** A shadow on a character is a flat patch.
- **pytest or a GL-free test suite.** Verification is the smoke run, debug keys and manual checks.
- **Rewriting the item buffer from `np.hstack` to list concatenation.** Only if Phase 4's performance check fails.
- **Fixing unrelated bugs found during research:**
  - `start_next_level` is missing `global gui_manager`;
  - the list is mutated while it is being iterated in `update_all_objects_in_far_proximity`;
  - new games start on `test_map` instead of `levels[0]`.

## Implementation Approach

Separate "what lights exist this frame" from "how buffers are built":
- A new GL-free module `utilities/lighting.py` collects all lights once per frame, before any instance buffer is generated. It caps them and exposes numpy arrays.
- The shader upload and the shadow generators both read from it. This fixes the current ordering problem: item lights used to be unknown while character buffers were being built.

Shadows are one extra pass after all entities, with depth writes off. Each shadow sits at its caster's depth minus a small epsilon, so the existing `GL_LESS` test places it correctly:
- it lands on anything farther away (floor, back walls, characters and items behind);
- it is hidden by anything closer (the caster itself, things in front, front walls).

Ovals come first (Phase 3) and are the robust baseline. Character silhouettes (Phase 4) build on the same pass. They reuse the character texture array, picking the directional sprite row the light sees. A feet-pivoted ground projection in the vertex shader then rotates and flattens them onto the floor.

## Critical Implementation Details

**3D light model.** *(Adapted during Phase 2 implementation, approved by the user: the original flat on-screen ellipses, raised by `light_offset_y`, made the scene look flat.)*
- Each light has a ground point (`map_position`), a `light_radius` (true ground distance) and a `light_height` above the floor:
  - torches 60 px; flame pedestals 65 px;
  - projectiles 36 px, their flight height;
  - the lantern 40 px; pickups about 10 px.
- Each lit point has a ground position and a height:
  - floor (tiles, effects): screen position, height 0;
  - upright sprites (characters, items, projectiles): ground y = the sprite's `map_position[1]`, passed as `model[3] = (ground_y, 1, 0, 0)`, with height = `crnt_pos.y − ground_y`.
- Strength = `(intensity · max(1 − d3/radius, 0))²`, where `d3 = sqrt(dx² + (dy/0.547)² + (height − light_height)²)`.
- Uniforms are `lightPosRadiusHeight` (x, y, radius, height) and `lightColorIntensity`.
- Silhouette instances override `model[3]` and skip lighting, so they don't conflict.

**Light-strength maths must match the shader.** The numpy strength function in `lighting.py`, used to pick and weight silhouettes, must reproduce `calcPointLight` exactly, before the soft curve. Otherwise shadows will not match the visible light pools. Put a cross-reference comment on both sides. The player's lantern is always collected first, at index 0, so the player's own silhouettes can exclude it.

**Uniform packing.** Replace the four separate light arrays with two `vec4[100]` arrays:
- `lightPosShape` = (x, y, a, b);
- `lightColorIntensity` = (r, g, b, intensity).

Many drivers pad each `float` or `vec2` array element to a full vec4. The current scalar arrays plus a colour array would need about 400 vectors, while the packed form needs 200. That keeps the shader portable to GPUs at the GL 3.3 minimum of 1024 fragment uniform components.

**Depth for shadows.** Shadow instance depth = caster depth − 0.5:
- characters: `10000 − map_y`;
- items: plus `z_offset`;
- projectiles: `10000 − map_y`, the ground point.

`a_offset` is multiplied by the model scale (`calc_model * (a_position + a_offset)`), so the shadow instances' `scale.z` must stay 1. Wrap the shadow pass in `glDepthMask(GL_FALSE)` … `glDepthMask(GL_TRUE)` and restore it even when the pass is toggled off.

**Silhouette ground projection: a rotation, not a shear.** *(Revised after plan review.)* A shear that keeps the sprite's width along screen x collapses to a flat line for side lights. Instead, both sprite axes are mapped onto the floor:
- In local quad space (y from 0 to 1 after the +0.5 offset), the feet pivot is `f = IDC / 256`, at x = 0.
- With `d = p.y − f` (height above the feet):
  - `p' = (0, f) + p.x·w + d·g`
- `u` = unit light-to-caster direction in **true ground space**: take the world difference and divide its y by 0.547, the lights' ellipse squash.
- `g` = `u · length`, converted to screen space by multiplying y by 0.547. Length grows with distance (LEN_MIN to LEN_MAX).
- `w` = unit perpendicular of `u`, using exactly `w_ground = (u.y, −u.x)`, then converted to screen by multiplying y by 0.547.
- **Sign convention:** with a light due south (shadow points north, `u = (0, 1)`), `w = (1, 0)` and the projection reduces to a squash of the unmodified sprite. With this sign convention, together with the light's-view row below, the shadow is never mirrored. Invariant: *the character's east side always casts onto the east side* (sword-hand check).
- The fragment shader discards `d < 0` (pixels below the feet), which would otherwise flip to the wrong side.
- Data slots:
  - pass `g` and `w` in the free `model[3]` as `(g.x, g.y, w.x, w.y)`;
  - mark silhouettes with `effect_params.w = 2`, opacity in `effect_params.x` and `f` in `effect_params.y`.

**Light's-view sprite row.** A real shadow is the outline *as the light sees it*. For example, a camera-facing character lit from its left casts its side profile.
- **Sheet layout:** `texture_index[1]` is the direction row (0–7), `[2]` the animation type (walk, pain, attack) and `[3]` the frame, mapped to a layer by `update_texture_no` (`player.py:251-259`, `monster.py:359-373`).
- **Choosing the row:** keep the same animation type and frame. Use the facing direction rotated by the angle between the camera's view (sheets are drawn as seen from the south, looking north) and the light's view (along `u`), snapped to 45° (one sector).
- **Exception:** death and overkill (rows 8 and 9) have no directional rows; their shadows reuse the current layer.
- **Implementation:** factor the layer computation into a pure `texture_layer(row, anim, frame)` per character class, so the sprite and its shadows share it.
- **Verify first:** the sector → row mapping and the rotation's sign must be checked against how `texture_index[1]` is assigned from `facing_direction` in `player.py` and `monster.py`. The east-side invariant above is the in-game test.

**Smooth handoff.**
- Sort a character's light strengths `s1 ≥ s2 ≥ … `. Silhouette `i` (i ≤ K = 3) gets `opacity_i = SHADOW_MAX · min(s_i, 1) · smoothstep(0, HANDOFF_WIDTH, s_i − s_{K+1})`, where `s_{K+1} = 0` if there are fewer lights.
- Lights below a minimum strength produce no silhouette.
- **Near-light fade.** Light strength is highest at distance 0, but the shadow direction is undefined there. This happens often: projectile lights fly through characters, glowing pickups lie under monsters, monsters stand on a torch's ground point. So multiply each silhouette's opacity by `smoothstep(0, NEAR_FADE, ground_distance)` (NEAR_FADE ≈ 24 px), and compute directions NaN-safe (zero-length → zero vector, opacity already 0). A light directly on the caster therefore leaves only the contact oval.

**Pre-existing uncommitted edits.** `main.py`, `sounds/sound_player.py` and `utilities/entity_manager.py` carry the user's unrelated working-tree edits. Commit or stash them before Phase 1 so phase commits contain only this change.

---

## Phase 1: Lighting core and debug tooling

### Overview

Replace light collection as a side effect of buffer building with a dedicated per-frame collection step. Only real light sources emit. Cap at 100 lights. Stop running the light loop for discarded fragments. Add the debug keys, test-map showcase and autostart smoke run that every later phase uses for verification.

### Changes Required:

#### 1. Lighting module

**File**: `utilities/lighting.py` (new)

**Intent**: Own the per-frame light set: collect from the hero, far-proximity characters and items, sort by distance to the hero, cap at 100, and expose arrays for the shader upload and (later) the shadow maths. No OpenGL imports.

**Contract**:
- `collect(hero, characters, items, projectiles, effects)` resets and rebuilds module state each frame.
- The hero's lantern is always index 0.
- Entities emit when `getattr(e, "is_light_source", False)` is true and they are not destroyed.
- The light position is the entity's ground point plus an optional per-entity `light_offset_y`, which is 0 for now.
- Exposes `count`, `positions_shapes` (N×4 float32) and `colors_intensities` (N×4 float32). Colour is white (1, 1, 1) until Phase 2.
- `MAX_LIGHTS = 100` must match the shader array size.
- Projectiles and effects are accepted but contribute nothing until Phase 2.

#### 2. Item light table

**File**: `entities/items/item.py`

**Intent**: Replace the unconditional flag with a module-level `ITEM_LIGHT_DICT` (name → shape, intensity), next to `ITEM_DISPLAY_CORRECTION` and `item_anim_len`. `is_light_source` is true only for listed names.

**Contract**:
- Initial entries: WALL_TORCH and FLAME_PEDESTAL1 at full strength.
- Smaller, weaker entries for NECROLIGHT, NECRO_SMALL_AMMO, NECRO_LARGE_AMMO, LICH_EYE, RUBY_PEDESTAL_FULL and QUARTZ_FLASK.
- Destroyed items (`is_destroyed`) are skipped by the collector.

#### 3. Renderer wiring

**Files**: `utilities/instance_renderer.py`, `utilities/entity_manager.py`, `main.py`

**Intent**:
- Remove the light appends from `generate_character_instance_buffer` and `generate_item_instance_buffer`, and delete `reset_lights()`.
- `set_lights()` uploads from `lighting`, with the count already capped.
- Call `lighting.collect(...)` in `update_all_objects_in_far_proximity` after all `update()` calls and before the `generate_*` calls.

**Contract**:
- `main.draw_sprites` no longer calls `reset_lights()`.
- The light uniforms stay in their current layout this phase; packing happens in Phase 2.

#### 4. Shader: light loop after discard

**File**: `utilities/shader.py`

**Intent**: In `fragment_src1`, compute `diffuse` only on the lit path (`switcher == 0`), after the alpha-map discard and the transparency discard. Add a `lightingEnabled` int uniform: when 0, `diffuse = 1.0`. Guard `calcPointLight` against a zero-length direction (NaN).

**Contract**:
- The visual result is identical to today for the lights that remain. The unlit switcher paths 1–4 never run the loop.
- GLSL uniforms default to 0, so `lightingEnabled` must be set to 1 in `prepare_GL_env` while `entity_shader` is in use. Otherwise the game silently renders fullbright and the smoke run still passes. The L key flips it.

#### 5. Debug keys

**File**: `main.py`

**Intent**: Add dev keys alongside TAB and P:
- `L` toggles lighting (sets `lightingEnabled`);
- `I` prints the current light count and, from Phase 3, the shadow instance counts.

**Contract**: The keys are handled in `check_keyboard_events` under the same guard as the existing debug keys. H is reserved for Phase 3.

#### 6. Test map showcase

**File**: `entities/level/level.py`

**Intent**: Extend `test_map_items` so one walk through the test map covers every case:
- a torch-lined corridor, plus 4 torches around one spot for the handoff test;
- a flame pedestal;
- every newly glowing item;
- non-glowing decor (corpses, banner, stalagmites);
- vases to destroy.

**Contract**: Keep the existing monsters (Iron Lich, Dark Bishop). Item tile indices must be on floor tiles; wall torches go on the wall-adjacent tiles the way they do in `level_0X_items`.

#### 7. Autostart smoke run

**File**: `main.py`

**Intent**: When the environment variable `PITS_SMOKE=<n>` is set, `main()` skips the menu, starts a new game, runs `n` frames of the real loop, prints `SMOKE OK frames=<n> avg_frame_ms=<x> lights=<count>`, and exits with code 0. Any exception exits non-zero, which is the normal Python behaviour.

**Contract**:
- Measure the average over update + draw per frame, excluding the `clock.tick` sleep.
- From Phase 3 on, also print `shadow_ms`: the averaged time of `lighting.collect` plus shadow selection plus shadow buffer build. Phase 4 gates on it.
- Without the variable, behaviour is unchanged.

### Success Criteria:

#### Automated Verification:

- Smoke run passes and renders frames: `PITS_SMOKE=300 timeout 90 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Normal launch still reaches the menu without errors: `timeout 15 ./venv/Scripts/python.exe main.py` exits 124 with no traceback
- `utilities/lighting.py` has no OpenGL import: `grep -c "OpenGL" utilities/lighting.py` prints 0
- No light collection remains in buffer generators: `grep -n "lights_pos" utilities/instance_renderer.py` returns nothing

#### Manual Verification:

- On the test map, only torches, flame pedestals and the chosen glowing items light the floor; corpses, banner, stalagmites, coins and vases do not
- A destroyed vase's rubble and its dropped coins do not glow
- L toggles lighting on and off; I prints a light count that matches the visible lights
- The baseline `avg_frame_ms` from the smoke run is recorded in the phase commit message for the Phase 4 comparison

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Light look: colour, soft ceiling, flame placement, projectile and effect lights

### Overview

Give lights colour, cap their combined brightness with a soft curve, place torch lights on the flame with brightness flicker, and let magic projectiles and portal/summon effects emit moving light.

### Changes Required:

#### 1. Packed light uniforms with colour

**Files**: `utilities/shader.py`, `utilities/instance_renderer.py`, `utilities/lighting.py`

**Intent**: Replace `lightPos`, `lightShape`, `lightIntensity` and the dead `lightColor` with `vec4 lightPosShape[100]` and `vec4 lightColorIntensity[100]`. Accumulate coloured light (`vec3`) instead of a scalar.

**Contract**:
- Uniform locations are fetched in `prepare_GL_env`.
- `set_lights()` uploads both arrays with `glUniform4fv`.
- Every light carries a colour in `lighting` (from the entity's `light_color`, default white).

#### 2. Soft brightness ceiling

**File**: `utilities/shader.py`

**Intent**: Final light per channel = `ambient + (1 − ambient)·(1 − exp(−k·sum))`, with `k` a uniform tuned by eye (default about 1.5). Overlaps brighten without washing out.

**Contract**: `ambientLight` stays 0.3. `k` is a new uniform `lightSoftness` set once in `prepare_GL_env`.

#### 3. Item light colour, flame offset and flicker

**File**: `entities/items/item.py`

**Intent**: *(Adapted: entries are (radius, intensity, colour, height) under the 3D light model in Critical Implementation Details; light pools sit on the floor under the source instead of being raised.)* Extend `ITEM_LIGHT_DICT` entries to (shape, intensity, colour, y-offset):
- warm torches and pedestals;
- green necro items;
- red Lich Eye and ruby pedestal;
- pale-blue flask.

The y-offset moves the light from the ground point up onto the flame for WALL_TORCH and FLAME_PEDESTAL1. During the existing flicker branch, scale `light_intensity` by a small random factor around 1.

**Contract**: The colours are starting values, tuned by eye. The flicker must not drift: compute it from the base intensity each time.

#### 4. Projectile and effect lights

**Files**: `entities/projectiles/projectile.py`, `entities/effect.py`, `utilities/lighting.py`

**Intent**: Add a per-name light table to projectiles (NECRO_BALL red, MAGIC_MISSILE green, RED_ORB red, matching the old `PROJECTILE_GLOW_DICT` colours; others none) and to effects (PORTAL_EFF, SUMMON_EFF). Have `lighting.collect` include them.

**Contract**:
- A projectile light sits at its sprite (ground point minus IDC, i.e. raised), not the floor.
- An effect light uses `map_position`, not `model[0:2]`; effects carry a real matrix.
- Destroyed projectiles are already excluded from the render list.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=300 timeout 90 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Old light uniforms are gone: `grep -nE "lightShape|lightIntensity\b|uniform vec4 lightColor;" utilities/shader.py` returns nothing

#### Manual Verification:

- Torches look warm, necro items green, Lich Eye and ruby pedestal red, flasks pale blue; the lantern is neutral
- Standing where several torches overlap the lantern shows brighter but not white-washed light
- Torch light sits on the flame, not at the torch base, and flickers subtly with the flame
- Firing the Necrolight and facing Dark Bishop or the Iron Lich spells shows moving coloured light along the projectile path; the portal and summon effects glow
- With many projectiles in a boss fight, the I key never reports more than 100 lights

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Oval shadow pass

### Overview

Add the shadow pass, drawn after all entities with depth writes off and each shadow at its caster's depth. Fill it with procedural ovals: contact ovals for characters, ovals for items, tinted glow ovals for projectiles.

### Changes Required:

#### 1. Shadow buffer, VAO and pass

**Files**: `utilities/instance_renderer.py`, `utilities/constants.py`, `main.py`

**Intent**: Add a sixth VAO and instance VBO for shadows, using the same 31-float layout and `bind_atrib_pointers()`, and a new `TYPE_SHADOW = 5`. Add `generate_shadow_instance_buffer(...)`, called from `update_all_objects_in_far_proximity` after `lighting.collect`, and `render_shadows()`, called in `main.draw_sprites` after `render_projectiles()`.

**Contract**:
- `render_shadows()` sets `glDepthMask(GL_FALSE)`, draws, then restores `GL_TRUE`.
- It is skipped when shadows are toggled off with the H key.
- VAO setup (`instance_renderer.py:13-30, 82-97`):
  - use `glGenVertexArrays(6)` and `glGenBuffers(7)`; the loop indexes `VBO[i+1]`, so 6 buffers raise an IndexError;
  - add the shadow VAO to `VAOlist`;
  - append `None` to `textures` for the shadow type instead of calling `get_array_texture(5)`, which would return an empty texture.
- Uploads follow the existing pattern: `glBindVertexArray`, `glBufferData`, `bind_atrib_pointers()`, with no extra `glBindBuffer`. All VAOs effectively share the last-bound buffer, which is re-specified before every draw.

#### 2. Oval shader path

**File**: `utilities/shader.py`

**Intent**:
- **Vertex shader:** add type 5 to *both* type branches: the packed-TRS branch (`shader.py:59`, like types 1, 2 and 4) and the texture-index / effect-params branch (`shader.py:77`), so its `effect_params` are not zeroed by the `else` at `:81-85`.
- **Fragment shader:** for `effect_params.w == 3` (oval), output `vec4(tint, opacity·(1 − smoothstep(0.7, 1.0, length((uv − 0.5)·2))))`, with no texture sample, no lighting and no alpha-map. Discard where alpha is below 0.01.

**Contract**:
- The tint is in `a_color.rgb`: black for normal shadows, the glow colour for projectiles.
- Opacity is `effect_params.x`.

#### 3. Shadow sources and sizes

**Files**: `entities/characters/player.py`, `entities/characters/monster.py`, `entities/items/item.py`, `entities/projectiles/projectile.py`, `utilities/instance_renderer.py`

**Intent**: Fill the `### Shadows ###` placeholders with each entity's oval size, then emit one oval per entity at its ground point and caster depth − 0.5:
- player: SIZE_SMALL;
- monsters: `MONSTER_SHADOW_SIZE`;
- items: `get_shadow_size()`;
- projectiles: `PROJECTILE_SHADOW_SIZE_DICT` plus the old glow tint.

**Contract**:
- Pixel sizes: tiny 27×14, small 40×22, medium 60×33, large 80×44.
- No oval for WALL_TORCH or destroyed items.
- Characters' contact oval opacity is about 0.35. It is hidden while `alpha_thresh > 0` (boss dissolve) and kept for dying and dead characters.
- Projectile ovals sit on the floor under the raised sprite.

#### 4. Consistent primary-wall depth

**File**: `utilities/instance_renderer.py`

**Intent**: In `update_tile_temp_instance_buffer`, the ADD branch for `PRIM_TILES` packs depth `10000 − tile.map_position[1]` (`:170`), while the generate path uses `tile.z_offset` (`:142`). Use `tile.z_offset` in both, so walls scrolled into view receive and occlude shadows exactly like walls present at level start. *(Added by plan review F5.)*

**Contract**: One-line change. Portal effects (`z_offset −100`, `effect.py:74`) are left as they are.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=300 timeout 90 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Depth writes are restored after the pass: `grep -n "glDepthMask" utilities/instance_renderer.py` shows both `GL_FALSE` and `GL_TRUE`

#### Manual Verification:

- Every character, item (except wall torches and rubble) and projectile has an oval under its feet or ground point; H toggles them
- Projectile ovals are tinted (green bolt, red necro ball) and stay on the floor while the sprite flies above
- A character standing behind another character or a tall item is darkened by that caster's oval where they overlap; the caster itself is never darkened; walls in front hide shadows
- Overlapping ovals darken more, with no notches or cut-outs
- Corpses keep their oval; the Iron Lich's oval does not appear before it materialises in the entry cutscene
- I prints the shadow instance count
- A back wall scrolled into view after walking away from spawn receives shadows and hides characters behind it exactly like walls visible at spawn

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Per-light character silhouette shadows

### Overview

Add up to 3 silhouette shadows per living or dying character. Each is the current animation frame projected onto the floor and leaning away from one of the character's strongest lights. Opacity and length follow light strength and distance, and handoff between lights is smooth.

### Changes Required:

#### 1. Per-caster light selection (numpy)

**File**: `utilities/lighting.py`

**Intent**: Add a vectorised function. For C casters × N lights it computes strength with the same maths as the shader's `calcPointLight`, i.e. the 3D light model, evaluated at the caster's ground point at a mid-body height, and returns, per caster, up to K = 3 (light index, opacity, ground vector `g`) results, using the smooth-handoff formula from Critical Implementation Details.

**Contract**:
- `shadow_casts(caster_ground_xy (C×2), exclude_index_per_caster (C,)) → list per caster of (opacity, gx, gy, wx, wy, view_angle)`. `g` and `w` follow the rotation projection and sign convention in Critical Implementation Details; `view_angle` is the light's view direction, used for the sprite-row choice.
- The hero passes 0 to exclude its own lantern; monsters pass −1.
- Tunables live as module constants: `K = 3`, `SHADOW_MAX`, `HANDOFF_WIDTH`, `MIN_STRENGTH`, `NEAR_FADE`, `LEN_MIN`, `LEN_MAX`.
- Apply the near-light fade from Critical Implementation Details; output must never contain NaN.
- No Python loops over lights.

#### 2. Silhouette instances

**File**: `utilities/instance_renderer.py`

**Files**: `utilities/instance_renderer.py`, `entities/characters/player.py`, `entities/characters/monster.py`

**Intent**: Build a character-silhouette instance list each frame. Each instance copies the caster's translation, scale, alpha-map layer (`texture_no[1]`) and `alpha_thresh`, with:
- frame layer = the light's-view row via `texture_layer(rotated_row, anim, frame)`. Death and overkill reuse `texture_no[0]`.
- depth = caster depth − 0.5;
- `effect_params = (opacity, f = IDC/256, 0, 2)`;
- `model[3] = (g.x, g.y, w.x, w.y)`.

Factor `update_texture_no` in `player.py` and `monster.py` into a pure `texture_layer(row, anim, frame)` that the sprite also uses, so its visible behaviour is unchanged.

Draw the list in `render_shadows()` through `charVAO` with the character texture array, using its own instance upload. Dead characters (`is_dead`; the player never sets `is_corpse`) emit no silhouette; dying ones do.

**Contract**: Silhouettes and ovals share the pass and its depth-mask state. The character instance buffer itself is unchanged.

#### 3. Silhouette shader path

**File**: `utilities/shader.py`

**Intent**:
- **Vertex shader:** for type 1 with `effect_params.w == 2`, replace the local `xy` with `(0, f) + p.x·w + d·g` (`d = p.y − f`, `g` = `model[3].xy`, `w` = `model[3].zw`) before the model transform, and pass `d` to the fragment shader.
- **Fragment shader:** discard `d < 0`; apply the alpha-map threshold test (so the boss dissolve carries over); then output `vec4(0, 0, 0, texel.a · opacity)` with no lighting.

**Contract**: The `dirBlur` path (`effect_params.w == 1`) and the normal character path are unchanged.

#### 4. Performance check

**Files**: none (measurement only)

**Intent**: Check the smoke run's `shadow_ms` against the 1.0 ms budget, and note `avg_frame_ms` against the Phase 1 baseline for information. If `shadow_ms` exceeds the budget, profile with `utilities/profile.py` and, only if needed, convert the item buffer from per-item `np.hstack` to list concatenation.

**Contract**: The result is recorded in the phase commit message.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=600 timeout 120 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Frame-time budget holds: the smoke run's `shadow_ms` (averaged time of `lighting.collect` + `shadow_casts` + shadow buffer build) is ≤ 1.0 ms. `avg_frame_ms` against the Phase 1 baseline is informational only, because it is too noisy to gate on. *(Note from plan review F4: this replaces the original "baseline + 1.5 ms" gate; the Progress title is kept.)*
- Light selection is vectorised: code review confirms `shadow_casts` contains no Python loop over lights; loops over K ≤ 3 are fine. *(Note from plan review F4: this replaces a grep that couldn't limit itself to one function.)*

#### Manual Verification:

- Near a torch, a character's silhouette leans away from it and animates with walking and attacking; walking around the torch rotates the shadow
- At the 4-torch spot, moving around shows up to 3 shadows that fade in and out smoothly, with no popping or flicker
- The player's lantern casts monsters' shadows away from the player; the player never gets a shadow from its own lantern
- In darkness away from lights, characters show only the faint contact oval
- The Iron Lich's long shadow darkens the player when the player stands behind it, and climbs the back wall; front walls hide shadows
- A dying monster's silhouette follows its death animation; its corpse keeps only the oval
- In the boss entry cutscene, the Lich's silhouette dissolves in with the sprite
- The game holds 60 fps on the test map and in the level 3 torch hall
- A necro ball or red orb passing through a monster, and a monster standing on a glowing pickup, cause no shadow flash or spin
- Lit from the left or right, a character's shadow lies flat sideways with visible width (never a thin line), and shows its side profile; the Ettin's side shadow is narrow, not front-width
- The east side of a character always casts onto the east side (the player's sword hand lands on the correct side) for lights from all 8 directions; the shadow is never mirrored

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

- None (decided: no pytest in this change). `lighting.py` stays GL-free so tests can be added later.

### Integration Tests:

- The `PITS_SMOKE` autostart run is the integration check. It runs the real update and draw loop on the test map for N frames; any shader compile, GL error (PyOpenGL raises by default) or Python exception fails it. It also reports frame time for the performance budget.

### Manual Testing Steps:

1. Start a new game on the test map; walk the torch corridor with L and H toggled on and off to compare.
2. Destroy a vase: rubble and coins must not glow, and rubble has no oval.
3. Stand at the 4-torch spot and circle slowly: up to 3 smoothly fading silhouettes, no popping.
4. Fire the Necrolight and lure Dark Bishop spells: coloured moving lights and tinted floor ovals.
5. Stand behind the Iron Lich: its shadow darkens the player; walk in front of it: the player is unshadowed.
6. Kill a monster: the silhouette follows the death animation, and the corpse keeps only the oval.
7. Press I in a dense area: lights ≤ 100, and the shadow counts look plausible.
8. Play level 3 (the torch hall) and level 4 (the boss cutscene) for regressions.

## Performance Considerations

- Measured in this session: numpy light selection costs 0.10 ms and 160 shadow instances 0.19 ms per frame (40 characters × 60 lights × 3 shadows, pessimistic). Pure Python would cost 1.83 ms, so `lighting.py` must stay vectorised.
- GPU: at most about 160 extra quads. Shadow fragments skip the light loop entirely, and moving the loop after discard (Phase 1) cuts the cost of every existing sprite too.
- Light count is capped at 100 and silhouettes at 3 per character, so cost is bounded in boss fights.

## Migration Notes

None: no saves or persistent data. The uncommitted working-tree edits in `main.py`, `sounds/sound_player.py` and `utilities/entity_manager.py` should be committed or stashed before Phase 1.

## References

- Related research: `context/changes/light-shadows-fix/research.md`
- Old shadow implementation: `87b058e:entities/shadow.py`, `87b058e:main.py:202-203`, `87b058e:entities/projectiles/projectile.py:23` (glow colours)
- Light pipeline: `utilities/shader.py:104-180`, `utilities/instance_renderer.py:101-117, 225-354`
- Per-name dict convention: `entities/items/item.py:16-27`

## Implementation Addenda

The approved deviations from the text above, collected after the implementation review (2026-12-03). Where they conflict, these entries take precedence over the phase text.

- **3D light model** (d16a5c1): see Critical Implementation Details. The uniforms are `lightPosRadiusHeight` (x, y, radius, height) and `lightColorIntensity`, not `lightPosShape`. A projectile light uses `light_height` instead of being raised by IDC.
- **Ambient and softness** (d16a5c1, 5f5cfb9): `AMBIENT_LIGHT` is 0.23, not 0.3. `LIGHT_SOFTNESS` is 2.0.
- **Extra emitters** (d16a5c1, 5f5cfb9), approved by the user and superseding the "NOT doing" items *Monster self-glow* and *Lava or tile-based lights*:
  - crossbow bolts and pickups (green);
  - the Iron Lich's eye light while it attacks;
  - Lich and Bishop death lights;
  - projectile impact flashes;
  - the Lich portal light;
  - lava glow lights (glow only, no silhouettes), with an animated lava surface and underglow shader.
- **Ovals** (1a84559):
  - projectiles cast **no** ovals; this replaces the tinted glow ovals;
  - light-emitting items cast none, except pedestals holding a light;
  - rubble casts an oval;
  - oval core opacity is 0.42, solid out to 40% of the radius, scale 1.15.
- **Silhouette opacity** (5f5cfb9): `SHADOW_MAX · (1 − exp(−k·s))` instead of `min(s, 1)`, matching the shader's soft ceiling. The silhouette tip fades via `effect_params.z`. When the Dark Bishop is vaporised (overkill), its shadow fades out.
- **Perf gate** (5f5cfb9): the budget is `shadow_ms` ≤ 1.0. 0.92–0.99 at 5f5cfb9 (test map, about 140 characters per the commit message); re-measured at 0.42 after the review (test map, 600 frames).
- **Start level** (impl review F3): normal play starts on `levels[0]`. `PITS_SMOKE` loads `test_map`.
- **Monster fill** (impl review F2): `fill_map_with_monsters(20)` stays commented out on purpose. It fills about 20% of floor tiles, which is far too many.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Lighting core and debug tooling

#### Automated

- [x] 1.1 Smoke run passes and renders frames — 11739ec
- [x] 1.2 Normal launch still reaches the menu without errors — 11739ec
- [x] 1.3 lighting.py has no OpenGL import — 11739ec
- [x] 1.4 No light collection remains in buffer generators — 11739ec

#### Manual

- [x] 1.5 Only real light sources light the floor on the test map — 11739ec
- [x] 1.6 Destroyed vase rubble and dropped coins do not glow — 11739ec
- [x] 1.7 L toggles lighting and I prints a matching light count — 11739ec
- [x] 1.8 Baseline avg_frame_ms recorded in the phase commit — 11739ec

### Phase 2: Light look: colour, soft ceiling, flame placement, projectile and effect lights

#### Automated

- [x] 2.1 Smoke run passes — d16a5c1
- [x] 2.2 Old light uniforms are gone — d16a5c1

#### Manual

- [x] 2.3 Light colours match their sources — d16a5c1
- [x] 2.4 Overlapping lights brighten without washing out — d16a5c1
- [x] 2.5 Torch light sits on the flame and flickers — d16a5c1
- [x] 2.6 Magic projectiles and portal/summon effects emit moving coloured light — d16a5c1
- [x] 2.7 Light count never exceeds 100 in a boss fight — d16a5c1

### Phase 3: Oval shadow pass

#### Automated

- [x] 3.1 Smoke run passes — 1a84559
- [x] 3.2 Depth writes are restored after the shadow pass — 1a84559

#### Manual

- [x] 3.3 Ovals under all characters, items and projectiles; H toggles them — 1a84559 (verified against the addenda: no projectile ovals)
- [x] 3.4 Projectile ovals are tinted and stay on the floor — 1a84559 (superseded: projectiles cast no ovals, see addenda)
- [x] 3.5 Shadows fall on things behind the caster, never the caster or things in front — 1a84559
- [x] 3.6 Overlapping ovals darken without notches — 1a84559
- [x] 3.7 Corpses keep ovals; the boss oval waits for the cutscene materialisation — 1a84559
- [x] 3.8 I prints the shadow instance count — 1a84559
- [x] 3.9 Scrolled-in back walls receive shadows and owcclude like spawn-time walls — 1a84559

### Phase 4: Per-light character silhouette shadows

#### Automated

- [x] 4.1 Smoke run passes — 5f5cfb9
- [x] 4.2 Frame-time budget holds against the Phase 1 baseline — 5f5cfb9
- [x] 4.3 Light selection is vectorised — 5f5cfb9

#### Manual

- [x] 4.4 Silhouettes lean away from torches and animate — 5f5cfb9
- [x] 4.5 Smooth handoff at the 4-torch spot with no popping — 5f5cfb9
- [x] 4.6 Lantern casts monsters' shadows but not the player's — 5f5cfb9
- [x] 4.7 Only the contact oval in darkness — 5f5cfb9
- [x] 4.8 Lich shadow darkens the player behind it and climbs back walls — 5f5cfb9
- [x] 4.9 Dying silhouettes follow death animation; corpses keep only the oval — 5f5cfb9
- [x] 4.10 Lich silhouette dissolves in with the cutscene — 5f5cfb9
- [x] 4.11 Game holds 60 fps on the test map and in the level 3 torch hall — 5f5cfb9
- [x] 4.12 No shadow flash or spin when a light passes through or sits under a caster — 5f5cfb9
- [x] 4.13 Side-lit shadows lie flat with visible width and show the side profile — 5f5cfb9
- [x] 4.14 Shadows are never mirrored (east side casts east) from all 8 light directions — 5f5cfb9
