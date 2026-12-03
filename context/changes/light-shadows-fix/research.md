---
date: 2026-12-02T23:56:03+01:00
researcher: Claude Code (for Michal Rolski)
git_commit: c2ebb021df0485f159958375e6355ac5e864e724
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Fix item light sources (is_light_source) and decide/implement shadow rendering"
tags: [research, codebase, lighting, shadows, shader, instance-renderer, items, opengl]
status: complete
last_updated: 2026-12-02
last_updated_by: Claude Code
---

# Research: fixing item light sources and deciding how to render shadows

**Date**: 2026-12-02T23:56:03+01:00
**Researcher**: Claude Code (for Michal Rolski)
**Git Commit**: c2ebb021df0485f159958375e6355ac5e864e724 (`preliminary implementation of light sources`)
**Branch**: main (in sync with origin/main). The working tree has small uncommitted edits in `main.py`, `sounds/sound_player.py` and `utilities/entity_manager.py`. Line numbers below are from the working tree; the only lines that differ from the commit are `main.py` after line 272, which are shifted by 3.
**Repository**: [R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL)

Permalink base: `https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/`

## Research Question

> I would like the is_light_source problem resolved and shadows fully resolved. Think about a possible shader that could use the current animation sprite and cast shadow somehow or if its too difficult then maybe just oval shadow - to be decided what is possible and most feasible regarding shadows rendering.

## Summary

**Lights.**
- `Item.__init__` sets `is_light_source = True` for every item ([item.py:113-115](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L113-L115)). As a result coins, corpses, vases, banners, stalagmites and even destroyed vase rubble glow.
- Only `WALL_TORCH` and `FLAME_PEDESTAL1` are fire in code: they are the only items with the 8-frame flicker animation.
- The fix is a data-driven `ITEM_LIGHT_DICT` (name → shape and intensity), in the same style as the existing per-name dicts.
- Smaller, related defects:
  - Python never caps the light count, but the shader's uniform arrays hold 100.
  - The summed light has no upper clamp, so overlapping lights blow out to white.
  - Lights sit at the item's ground point, not at the flame.
  - `lightColor` is a dead uniform.
  - Projectiles and effects can't emit light (no attributes, no collection code).

**Shadows.**
- Shadows existed in the pygame version as 16 pre-made ellipse PNGs (`images/misc/shadows/character_shadow_{tiny,small,medium,large}[_red|_green|_blue].png`). They were blitted under every entity's feet in one flat pass between the walls and the y-sorted entities.
- The GL port dropped them in commits ff736e7, 8b94328 and 82e1527. The size tables survive unused (`MONSTER_SHADOW_SIZE`, `PROJECTILE_SHADOW_SIZE_DICT`, `Item.get_shadow_size`), and so do the PNGs on disk.
- Both candidate techniques fit the current instanced pipeline:
  - **Oval (blob) shadows** are cheap and robust. They can be computed in the fragment shader with no texture, sized from the existing SIZE tables, and drawn in a dedicated pass at a constant depth between the floor and the walls.
  - **Sprite-silhouette shadows** are feasible for characters. Re-draw the current animation frame black and semi-transparent, squashed and sheared around the feet pivot, using the free per-instance slots. The costs:
    - feet-pivot maths per sprite type;
    - noisy shapes during attack and death frames;
    - shadows clipped by walls;
    - the player is itself a light at its own feet, so its shadow direction from lights is undefined.

**Recommendation.** Do it in stages:
1. Fix the lights.
2. Add procedural blob shadows for every entity type. This restores the old look and is a solid baseline.
3. Optionally upgrade characters to silhouette shadows, with a fixed light direction and blobs as the fallback.
   Projectiles stay as (glow-tinted) blobs; their sprite is centred and 36 px above the ground, so silhouettes make little sense for them.

## Detailed Findings

### 1. Light sources today

**Where lights are defined.**
- Player: `is_light_source = True`, `light_shape = [1500, 820.5]`, `light_intensity = 1` (`player.py:51-53`).
- Monsters: `is_light_source = False`, with no shape or intensity attributes (`monster.py:83`).
- Items: always `True`, `[50, 27.35]`, intensity 1 (`item.py:113-115`). **This is the bug.**
- Projectiles and effects: no light attributes at all.

**Item names** (`utilities/constants.py`):
- GOLD_COINS (:91)
- Weapons SWORD, EMERALD_CROSSBOW, NECROLIGHT (:99-101)
- Ammo EMERALD_CROSSBOW_BOLTS, EMERALD_CROSSBOW_QUIVER, NECRO_SMALL_AMMO, NECRO_LARGE_AMMO (:117-120)
- QUARTZ_FLASK (:127)
- LICH_EYE (:132)
- Decorations (:141-153): WALL_TORCH, VASE, SCULPTURE1, FLAME_PEDESTAL1, STALAG_S, STALAG_L, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, CORPSE1, CORPSE2, BANNER

**Fire in code:**
- Only WALL_TORCH and FLAME_PEDESTAL1. Their random-frame flicker is at `item.py:376-379`, and both have 8 frames in `item_anim_len` (`item.py:27`).
- WALL_TORCH is also shifted half a tile up onto the wall (`item.py:200-201`).

**Plausible extra glowers** (a judgement call from names and sprites, not from code): NECROLIGHT, NECRO_*_AMMO, LICH_EYE, RUBY_PEDESTAL_FULL, and perhaps a faint QUARTZ_FLASK.

**How lights reach the GPU.**
- `generate_character_instance_buffer` and `generate_item_instance_buffer` append position, shape and intensity to module lists (`instance_renderer.py:238-242`, `:273-277`). Both are called every frame from `entity_manager.update_all_objects_in_far_proximity` (`entity_manager.py:369-372`).
- `main.draw_sprites` runs `set_lights()` (uploads the uniforms), then the render calls, then `reset_lights()` (`main.py:213-228`, `instance_renderer.py:101-117`).
- The ordering is correct, because update and draw each run once per loop.
- Minor robustness issue: a menu or new-game event between update and draw can render one frame with stale lights. Resetting at the start of the update would remove that.

**Projectiles and effects.**
- `generate_projectile_instance_buffer` and `generate_effect_instance_buffer` collect no lights (`instance_renderer.py:307-316`, `:344-354`).
- Good projectile candidates: NECRO_BALL, MAGIC_MISSILE, RED_ORB, maybe WHIRLWIND. Good effect candidates: PORTAL_EFF and SUMMON_EFF.
- Caution for effects: their `model` is a real flattened 4x4 matrix (`effect.py:58-59`), so `model[0]/[1]` is not the position. Use `map_position` instead.
- Projectile `model[0]/[1]` is the translation, so the existing formula works.

**Removal behaviour.**
- Picked items leave `far_proximity_item_list` through `remove_item_from_the_map` (`entity_manager.py:1012-1017`), so their light disappears the same frame.
- Destroyed vases are **not** removed. `increment_destruction_animation_timer` only sets `is_destroyed` (`item.py:395-403`), and the rubble keeps glowing today. A data-driven dict removes this symptom; a `not is_destroyed` guard in the collector is cheap insurance.
- Side issue: the item list can be mutated while `update_all_objects_in_far_proximity` iterates it (`entity_manager.py:351-352`), so one item skips an update for one frame. Not in scope.

### 2. The lighting maths (`utilities/shader.py`)

**The formula.** `calcPointLight` (`shader.py:114-125`):
- `light_shape = (a, b)` are the ellipse's horizontal and vertical semi-axes in world pixels.
- `fi = atan(|dy|/|dx|)` is the angle to the fragment.
- `r = ab / sqrt((b·cos fi)² + (a·sin fi)²)` is the ellipse radius in that direction.
- The contribution is `(intensity · max(r − dist, 0) / r)²`. That is a quadratic falloff from 1 at the centre to 0 at the edge; note that intensity is squared too.
- The 0.547 vertical ratio (820.5/1500 and 27.35/50) is an eyeballed squash for the 2.5D view. It matches the old shadow PNGs' roughly 1.8:1 ellipses.

**Combining lights.** The shader sums all contributions, then takes `max(sum, ambientLight=0.3)` (`shader.py:154-158`). Ambient light is a floor, not added on top. There is **no upper clamp**, so `texel × diffuse > 1` saturates; the clamp or tone-map belongs at `shader.py:158`.

**Edge case.** A fragment exactly at the light gives `normalize(vec2(0))`, which is NaN. Harmless in practice, but worth a guard.

**Light count.**
- The uniform arrays are sized 100 (`shader.py:107-112`), but `lights_count` is never capped (`instance_renderer.py:239, 274`). Above 100, the shader loop reads out of bounds.
- Typical counts today, with every item glowing, are about 10-40. Hot spots: level 2's vase cluster, and level 3's 16 torches plus 8 pedestals.
- With a torch and pedestal dict, about 5-30.
- Recommendation: cap at 100, nearest to the hero first.
- Lights come only from the far-proximity window (23×35 tiles, a bit larger than the screen), which bounds the count naturally.

**Position.** The light is placed at `model[1] + IMAGE_DISPLAY_CORRECTION`, which equals the entity's ground point (`map_position`). For a torch that is 15 px above the sprite bottom, not at the flame. A per-name light y-offset would place it on the flame.

**Dead uniform.** `lightColor` is declared (`shader.py:106`) and its location fetched (`:402`), but it is never set or read. Either drop it or turn it into per-light colour (a `vec3 lightColor[100]`) if warm torch light versus green necro light is wanted later. That is out of scope unless requested.

**Player light reach.** The player's 1500 px light gives about 0.33 at the screen edge, barely above the 0.3 ambient. That is fine as a "lantern", but worth retuning once item lights are real.

### 3. Shadows in the pygame version (history)

**Assets.**
- 16 RGBA PNGs in `images/misc/shadows/`. Plain sizes: tiny 27×14, small 40×22, medium 60×33, large 80×44.
- The `_red/_green/_blue` variants were coloured "glow" shadows for projectiles.
- All 16 are **still on disk**, but nothing loads them.

**Class.** `entities/shadow.py` (at 87b058e) defines `Shadow(pygame.sprite.Sprite)` with `TYPE = SHADOW`. It picks its image by size and glow, and is centred on the entity's ground point (`map_position`).

**Owners and sizes:**
- Player: SIZE_SMALL.
- Monsters: `MONSTER_SHADOW_SIZE` (Ettin medium, Dark Bishop small, Iron Lich large).
- Items: `get_shadow_size()` (pedestals, sculpture, large stalagmite, corpses and banner are small; everything else tiny).
- Projectiles: `PROJECTILE_SHADOW_SIZE_DICT` plus a glow colour dict. For example, the bolt had a green small shadow and NECRO_BALL a red medium one.

**Draw order** (`87b058e:main.py:202-203`): floor → liquids → primary walls → **all shadows** (`BLEND_ALPHA_SDL2`, not y-sorted) → y-sorted entities → secondary walls.

**Projectile height.** Projectiles flew at a fixed height: the sprite was offset, while the shadow stayed at ground `map_position`. There was never an arc or variable z, and items had no height either.

**Removal during the port:**
- ff736e7 (2022-01-26): shadow blit commented out.
- 8b94328: deleted.
- 82e1527 (2023-01-14): `entities/shadow.py`, `images/misc/shadow_images.py` and every `Shadow(...)` construction removed.
- 2c8d122 and 8c4c72f: leftover names cleaned up.

**Leftovers today:**
- `MONSTER_SHADOW_SIZE` (`monster.py:27`), `PROJECTILE_SHADOW_SIZE_DICT` (`projectile.py:22`).
- `Item.shadow_size` and `get_shadow_size` (`item.py:60-61, 214-219`).
- `SHADOW` and `SIZE_*` (`constants.py:16, 24-27`). `SIZE_*` is still used by colliders.
- Empty `### Shadows ###` placeholders (`player.py:55`, `monster.py:85`, `item.py:117`).
- `*_and_shadows_*` naming leftovers in `entity_manager.py:414-427, 487-850`.

### 4. The GL pipeline constraints that shape the shadow design

**Instance layout.** Stride 124 bytes, divisor 1 (`instance_renderer.py:371-400`, consumed by `vertex_src1` in `shader.py`):

| Location | Field | Notes |
|---|---|---|
| 2 | `a_color` vec4 | only `.a` is used |
| 3 | `a_offset` vec3 | z = depth |
| 4-7 | `model` mat4 | see below |
| 8 | `a_tex_index` vec2 | [texture layer, alpha-map layer] |
| 9 | `a_object_type` | |
| 10 | `a_alpha_threshold` | |
| 11 | `a_effect_params` vec4 | `.w` = effect number |

- For object types 1, 2 and 4, `model` is three packed vectors: translation `model[0]`, rotation degrees `model[1].z`, scale `model[2]`. The shader builds T·R·S (`shader.py:59-63`). `model[3]` and the `.w` components are unused and always 0.
- Tiles and effects pass real matrices.
- Projectiles are emitted with `TYPE_CHARACTER` (`instance_renderer.py:352`).
- Attribute locations 12-15 are free.

**Quad and pivot.**
- The quad is centred, −0.5..0.5 (`primitives/quad.py:4-7`). Characters and items add offset y = 0.5, so the quad spans 0..scale above the translation.
- Translation = `map_y − IMAGE_DISPLAY_CORRECTION`, so the feet sit IDC px above the quad bottom:
  - player 72 (`player.py:18`);
  - monsters Ettin 85, Bishop 88, Lich 88 (`monster.py:26`);
  - items per-name (`item.py:16`).
- Projectiles use offset y = 0 (centred), with IDC = −36 (`projectile.py:28`), so they are drawn 36 px above their ground point.

**Depth.**
- Orthographic camera at z = 10000 looking down. A larger `a_offset.z` is closer.
- Floor tiles are at z = 10 (`tile.py:36`). Back walls are at z = 15 (`tile.py:271`). Front walls are at `10000 − y + 48` or 9950 (`tile.py:348, 363`). Entities are at `10000 − map_y` (+ `z_offset`).
- `GL_DEPTH_TEST` and `SRC_ALPHA` blending are on (`shader.py:392-394`). `glDepthFunc` and `glDepthMask` are never called, so it is `GL_LESS` with depth writes always on. Every fragment that isn't discarded (alpha ≥ 0.05) writes depth, including semi-transparent edges.
- Draw order: tiles → characters → items → effects → projectiles (`main.py:223-227`).

**Textures.**
- One `GL_TEXTURE_2D_ARRAY` per object type (`texture_array_loader.py:64-91`): characters 256² (244 layers), items 128² (53), projectiles 128² (50), effects 256², tiles 16².
- Frames are blitted centred into each layer.
- Characters have 8 direction rows of distinct frames (no mirroring).
- The alpha-map layer and threshold are effectively used only for the boss dissolve (layer 243, threshold 0.58→0, `cutscene_manager.py:103-117`).

**Shader paths.** `switcher == 0` is the lit world path. `effect_params.w == 1` is `dirBlur` (`shader.py:160-178`), used by `Ability`. Lighting multiplies only RGB, so a black shadow stays black under any light. The vertex shader zeroes `effect_params` for object types above 4 (`shader.py:81-85`), so a new object type needs its own branch.

**CPU cost.**
- All entity buffers are rebuilt in Python every frame.
- Characters and projectiles use flat list concatenation, which is cheap.
- Items do one `np.hstack` per item per frame (`instance_renderer.py:270`), which is the slowest path. Doubling item instances doubles it.
- Entities in the window number in the tens to low hundreds, so doubling instances is fine for the GPU.

### 5. Shadow technique options

**(B) Oval / blob shadows**
- One quad per entity, ellipse in the fragment shader: `a = k·(1 − smoothstep(0.75, 1.0, length((uv − 0.5)·2)))`.
- No texture needed. Alternatively, load the existing PNGs into a small texture array, which would also give the coloured glow variants for free. Procedural is simpler, and tinting is just a colour attribute.
- Sizes come from `MONSTER_SHADOW_SIZE`, `PROJECTILE_SHADOW_SIZE_DICT`, `Item.get_shadow_size()` and SMALL for the player. The pixel sizes are the old PNG dimensions (27×14, 40×22, 60×33, 80×44).
- Position: the entity's ground point. For projectiles that is `translation_y + IDC`; the shadow stays on the floor while the sprite floats.
- Best fit: its own buffer and VAO (no texture) and a `render_shadows()` call between `render_level_tiles` and `render_characters` (`main.py:223-224`). That is one extra draw call, and it mirrors the old pygame draw order exactly.

**(A) Sprite-silhouette shadows (characters)**
- Emit a second instance per character in the same texture array: same `texture_no` layer and the same `alpha_thresh` and alpha-map, so the boss dissolve applies to its shadow too.
- Mark it with a new effect number (e.g. `effect_params.w == 2`). The fragment shader samples the texel, discards below alpha 0.05, and outputs `vec4(0, 0, 0, texel.a · k)`.
- Vertex shader: squash and shear the local position around the feet pivot `f = IDC / scale_y` before scaling:
  `p.y = f + (p.y − f)·squash; p.x += (p.y − f)·shear`.
  Pass squash and shear in a free slot, e.g. `model[3].xy`.
- Must be drawn with the characters' texture array. Either use a separate shadow buffer drawn through `charVAO` before the character buffer (`glBufferData` twice per frame, which is fine), or put the shadow instances first in the character buffer.
- **Light direction.** The player is a light centred on itself, so "away from the nearest light" is undefined for the player and noisy for monsters near torches. Item lights are also collected after the character buffer is built, so the direction would have to come from the previous frame or from a separate pass.
  - Simplest good-looking option: one fixed global light direction (e.g. a slight lean down-right, squash about 0.35, shear about 0.3).
  - Optional later: lean away from the nearest torch.
- **Visual risks:**
  - Attack-swing and death frames produce odd shapes.
  - Sprite pixels below the feet pivot flip to the other side; there are small amounts of these.
  - A long projection runs into wall tiles at z ≥ 15 and is clipped. Keep it short.

**Depth handling for shadows (both techniques).**
- Draw shadows at a constant z between the floor (10) and the back walls (15), e.g. z = 12. Back and front walls then occlude them, and every entity (z ≫ 15) draws over them regardless of order.
- **Disable depth writes** (`glDepthMask(GL_FALSE)`) during the shadow pass. With depth writes on and `GL_LESS`, a blob's faint edge (alpha ≥ 0.05) writes z = 12, and a neighbouring shadow's dark core at the same z is then rejected. That cuts a visible notch where shadows overlap.
- With writes off, overlapping shadows darken twice. The pygame version did exactly that, and it reads naturally.
- If uniform darkness is wanted instead, use a stencil buffer (none is requested now, `settings.py:16`) or a max blend into an offscreen target. That is overkill here.
- Silhouette instances placed in the same draw call as the characters must come *before* the character instances in the buffer. Otherwise a character's semi-transparent edge pixels, already blended and depth-written, hide the shadow beneath them and leave a faint halo.

## Code References

- [`entities/items/item.py:113-115`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L113-L115): unconditional `is_light_source = True`, the bug.
- [`entities/items/item.py:16-27`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L16-L27): per-name dict style (`ITEM_DISPLAY_CORRECTION`, `item_anim_len`); the natural home for `ITEM_LIGHT_DICT`.
- [`entities/items/item.py:376-379`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L376-L379): torch and pedestal flicker; could also modulate `light_intensity`.
- [`entities/items/item.py:395-403`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L395-L403): destroyed vase stays in the lists.
- [`entities/items/item.py:214-219`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/items/item.py#L214-L219): `get_shadow_size()` (still used for `self.shadow_size`).
- [`entities/characters/player.py:51-55`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/characters/player.py#L51-L55): player light and shadow placeholder.
- [`entities/characters/monster.py:26-27`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/characters/monster.py#L26-L27), [`:83-85`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/characters/monster.py#L83-L85): display correction, shadow sizes, light flag and placeholder.
- [`entities/projectiles/projectile.py:22,28`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/projectiles/projectile.py#L22-L28): shadow sizes and IDC = −36 (flying height).
- [`utilities/instance_renderer.py:101-117`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/instance_renderer.py#L101-L117): `reset_lights` and `set_lights` (no cap).
- [`utilities/instance_renderer.py:225-280`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/instance_renderer.py#L225-L280): character and item buffers plus light collection.
- [`utilities/instance_renderer.py:344-354`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/instance_renderer.py#L344-L354): projectile buffer (TYPE_CHARACTER, no lights).
- [`utilities/instance_renderer.py:371-434`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/instance_renderer.py#L371-L434): attribute layout and `render_*` functions.
- [`utilities/shader.py:53-86`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/shader.py#L53-L86): vertex shader model build and object-type branches.
- [`utilities/shader.py:104-180`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/shader.py#L104-L180): light uniforms, `calcPointLight`, combine, switcher paths.
- [`utilities/shader.py:388-410`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/shader.py#L388-L410): GL state (depth and blend), uniform locations, ambient 0.3.
- [`utilities/entity_manager.py:341-372`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/utilities/entity_manager.py#L341-L372): per-frame update → instance buffer generation.
- [`main.py:213-228`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/main.py#L213-L228): `draw_sprites` order; the shadow pass goes after `render_level_tiles`.
- [`entities/level/tile.py:36,271,348,363`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c2ebb021df0485f159958375e6355ac5e864e724/entities/level/tile.py#L36): floor and wall depth values.
- `images/misc/shadows/*.png`: the 16 old shadow ellipses, still present but unused.
- `87b058e:entities/shadow.py`, `87b058e:main.py:202-203`: the old pygame shadow class and its draw pass.

## Architecture Insights

- Rendering is "one instanced draw call per object type, rebuilt every frame from Python lists". New visual features slot in as extra per-instance data, plus a shader branch selected by `a_object_type` or `effect_params.w`.
- `model` is overloaded: either packed T/R/S vectors or a real matrix, depending on object type. The free `model[3]` and `.w` slots and attribute locations 12-15 give room for shadow parameters without changing the stride.
- Depth is a hand-built painter's order in `a_offset.z` (10000 − y). Anything translucent that shares a depth band (shadows) needs explicit depth-write control.
- Per-entity configuration lives in module-level dicts keyed by name constants (`ITEM_DISPLAY_CORRECTION`, `MONSTER_SHADOW_SIZE`...). Light config should follow the same convention.
- Lights are gathered as a side effect of buffer generation. That couples them to draw order: item lights are not known while characters are being built.

## Historical Context (from prior changes)

- There are no earlier `context/changes/` or `context/archive/` entries; this is the first change in this repo.
- In git history, shadows were deliberately dropped during the GL port (ff736e7, 8b94328, 82e1527, 2023-01-14) with the intent to reimplement them. The `### Shadows ###` placeholders added in c2ebb02 next to the new light fields show they were the planned next step.

## Related Research

- None yet.

## Open Questions

1. **Which items glow?** Torch and flame pedestal for certain. Also NECROLIGHT, necro ammo, LICH_EYE, RUBY_PEDESTAL_FULL? With what radius and intensity, and should torch flicker modulate intensity?
2. **Projectile and effect lights**: in scope now (NECRO_BALL, MAGIC_MISSILE, RED_ORB, portal and summon), or a follow-up?
3. **Shadow technique**: blobs only, or blobs plus character silhouettes? If silhouettes: a fixed global direction (recommended) or one derived from the nearest light?
4. **Projectile glow shadows**: keep the old coloured glow shadows (red, green, blue tint) for projectiles?
5. **Light tone-mapping**: hard clamp at 1.0, or a soft curve (`1 − exp(−k·sum)`)? This changes the overall look and needs eyeballing in-game.
6. **Coloured light**: should `lightColor` become per-light colour (warm torches versus green necro), or be removed?
7. Should the shadow strength fade in darkness (multiply by local light), or stay constant?
