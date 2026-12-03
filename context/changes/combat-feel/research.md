---
date: 2026-12-03T16:11:16+01:00
researcher: Claude (Opus 5.5)
git_commit: 4c69b7ed64b216b6a6105b9ea66b71dc08423cb2
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Combat feel: dash and i-frames, hit feedback, enemy telegraphs and recovery, knockback physics (wall, monster, lava, pull), combos"
tags: [research, codebase, combat, player, monster-ai, collision, lava, shader, game-feel]
status: complete
last_updated: 2026-12-03
last_updated_by: Claude (Opus 5.5)
---

# Research: Combat feel

**Date**: 2026-12-03T16:11:16+01:00
**Researcher**: Claude (Opus 5.5)
**Git Commit**: 4c69b7ed64b216b6a6105b9ea66b71dc08423cb2
**Branch**: main
**Repository**: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL

## Research Question

How do the player, monsters, collision, lava, time and rendering work today, and where would we hook in:
1. a dash with invulnerability frames and hit feedback (hit-stop, screen shake, hit flash);
2. telegraphed enemy attacks with recovery windows, and attacks that cover space;
3. knockback physics: wall slams, monster-into-monster damage, lava kills, pull;
4. combo chains (sword 3-hit with finisher, dash-attack, weapon-swap follow-ups)?

Power-ups (item 5 in `change.md`) are out of scope.

## Summary

**Why combat feels easy (confirmed in code):**
- The player has no dash, no invulnerability frames, no knockback and no stun.
- Monster wind-ups are 0.23–0.42 s of standing still, with no animation (`monster_ai.py:259-265`).
- There is no recovery window. The Ettin's mace has a cooldown of 0, so it attacks again right away (`item.py:22`).
- Pain does not stop monster movement (`monster.py:603`).
- Ettin melee only connects if the hero is still in the sector the Ettin locked onto at wind-up start (`combat_manager.py:50-57`), so a sidestep always dodges.
- Ranged monsters fire whenever they have line of sight. The AI has no logic for range or for keeping distance (`monster_ai.py:237-246`).

**The architecture supports the planned features well:**
- **One time source.** `t_ctrl.dt` (a frame multiplier, about 1.0 at 60 fps) drives almost everything, so hit-stop is a time scale applied in one place.
- **Camera.** It is set once per frame from `hero.map_position` (`main.py:259` → `shader.update_camera`). Aiming uses screen-space mouse positions, not the camera, so screen shake won't affect aiming. The HUD uses a separate shader and won't shake.
- **Hit flash.** The lit sprite path ignores `v_color.rgb` (only `.a` is used, `shader.py:285`), and characters default to colour `[0,0,0,1]`. Mixing toward white by `v_color.r` gives a hit flash without a new effect parameter.
- **Movement.** It is velocity times dt, in sub-steps of at most 6 px (x) and 3–4 px (y), with a collision check per sub-step (`player.py:156-212`, `monster.py:292-340`). A fast dash or knockback cannot tunnel through walls.
- **Single damage entry points.** `Monster.take_damage` (`monster.py:637`) and `Hero.take_damage` (`player.py:395`) are the only ways damage is applied, which makes them natural places for i-frames, hit feedback and environmental damage.

**What needs new structure:**
- **Knockback needs its own state.** The AI and the collision response overwrite `speed_vector` and `facing_direction` every frame (`monster.py:580-619`, `collision_manager.py:412-417`). Knockback needs its own `knockback_vector` and timer, with AI decisions suppressed while it is active.
- **Lava is impassable.** Walking monsters stop at its edge exactly as at walls, so "knocked into lava" has to be special-cased at the level-collision hook (`collision_manager.py:47-51`). Lava exists only in `level_04_map` (258 cells); the test map has none. Nothing currently damages anything on lava.
- **Monster-vs-monster contact only steers** (calls `avoid_obstacle`) and never pushes (`collision_manager.py:82-91`).
- **No stun state.** It fits next to pain, as a new branch in `update_decisions`.
- **The sword has only 2 attack frames per direction** (layer = `row*7 + frame + 5`, `player.py:263-273`). Combo stages must reuse those frames or add sheet columns, which means art.
- **LMB is polled as "held".** Holding it auto-repeats swings (`main.py:119`). A combo needs press-edge detection.
- **No hit-effect sprites.** The effect system only has `PORTAL_EFF`, `SUMMON_EFF` and `BLUR_EFF`, with no blood, spark or explosion. Effects are placed by tile index, not by free position (`effect.py:31,136`).

## Detailed Findings

### Time (`utilities/t_ctrl.py`)

- `adjust_delta_time()` (`t_ctrl.py:6-13`) sets `dt = (ms_since_last/1000)*60`. It is called after `clock.tick(60)` at the end of the frame (`main.py:363-364`). `last_time` resets on level start (`main.py:307, 320`).
- `t_ctrl.dt` drives:
  - input and movement (`main.py:52-85,125,245`);
  - the player, monsters, abilities and `monster_ai`;
  - projectiles, items and effects (`effect.py:109,128,148`);
  - `collision_manager`, `cutscene_manager`, `fade_overlay` and `gui_dmg_overlay`.
- **Hit-stop:** scale `dt` at the end of `adjust_delta_time` and count the hit-stop timer in real milliseconds (if it counted in scaled `dt` it would never run out). These do not follow `dt`:
  - the lava `time` uniform (`pygame.time.get_ticks()`, `instance_renderer.py:116`);
  - the frame-counted `chainfire` counters (`monster.py:553`, `player.py:373`);
  - `projectile.damage_ticks` (`projectile.py:121`);
  - sounds.
- **Timer conventions to copy:**
  - seconds: `+= 0.01667*dt`, as in item cooldowns (`item.py:423-432`, ticked from `Hero.increment_all_items_cooldown`, `player.py:419-428`);
  - animation indices: `0.02*attack_speed*dt`;
  - pain: `0.05*dt`, about 0.33 s.

### Player input and movement (`main.py`, `entities/characters/player.py`)

- **Loop order** (`main_game_loop`, `main.py:324`):
  1. WSAD input (`:328`)
  2. mouse input (`:329`)
  3. positions (`entity_manager.update_all_objects_position_in_far_proximity`, `:333`)
  4. updates and animations (`:334`)
  5. GUI (`:335`)
  6. key events (`:338`)
  7. draw
  8. `clock.tick` and `adjust_delta_time` (`:363-364`)
- **WSAD** (`main.py:47-110`):
  - `speed_scalar` is ±30 per axis: a held key adds `1*dt`, release or `is_attacking` takes away `3*dt`, and diagonals are capped (`:87-94`).
  - `speed_vector = (sx/30*3.5, sy/30*3.5*0.55)` (`:105-106`); 0.55 is the ground squash.
  - Input only runs while the hero is living, not travelling and not in a cutscene (`:50`).
- **Mouse** (`main.py:112-128`):
  - Facing is recomputed from the mouse every frame (`:117`).
  - LMB is polled as held (`:119-122`) and sets `is_attacking`, cancelling pain.
  - `mouse_input_pause` blocks LMB after ESC (`:124-128,151`).
- **Key events** (`main.py:165-197`): TAB, 1/2/3 (`switch_weapon`, refused while attacking, `:138-145`), F, SPACE, P, L, H, I, ESC.
- **Free inputs:** SHIFT, the right mouse button (never read), Q, E, R and CTRL.
- `pygame.event.set_allowed([pygame.QUIT])` (`main.py:44`) does not block KEYDOWN. All event types are allowed by default, and `set_allowed` only re-enables types.
- **`Hero.update_position`** (`player.py:156-212`):
  - Travel is `speed_vector*dt`, split into sub-steps of at most 6 px (x) and 4 px (y).
  - Each sub-step updates the tile index and proximity lists (`:192-199`), then checks the level (`:202`), monster movement (`:203`), items (`:204`) and monster projectiles (`:205-207`). It breaks on `has_collided` (`:209`).
  - Player-vs-monster pushback is `bump_entity_back` (`collision_manager.py:422-473`); `adjust_player_speed_scalar` (`:171`) clamps `speed_scalar`. A dash must bypass both, or let i-frames pass through monsters.

### Player attacks and combos (`player.py`, `utilities/combat_manager.py`, `entities/items/item.py`)

- **Weapons are `Item` instances** (`item.py:17-23,96-110`):
  - Sword: damage 2, attack_speed 3, cooldown 0.
  - Crossbow: 2, 3, cooldown 1.2.
  - Necrolight: 15, 8, cooldown 0.22.
- **Hero melee stats:** `melee_damage_modifier=2` (`player.py:122`), `melee_range=(58,32)` (`:126`).
- **`update_animation`** (`player.py:218-255`) chooses walk, melee or ranged. Melee runs only while `is_attacking`, the weapon is ready and there is ammo.
- **Melee swing** (`player.py:344-363`):
  - The index advances by `0.02*3*dt`, about 33 frames per swing.
  - Damage lands once, when the index crosses 1 (`:348-350`).
  - The swing ends at index 2 (`:352-359`).
- **Ranged** (`player.py:365-384`) uses chainfire and `chainfire_cooldown`.
- **Melee hit test** (`combat_manager.py:9-41`):
  - The hero→enemy angle must be within ±30° of the hero→mouse angle (`:7,13-28`), and `elipses_intersect` must pass (`:30`).
  - Each monster hit gets `take_damage(weapon.damage + modifier)` (`:37`).
  - It plays the hit or miss sound and wakes sleeping monsters.
  - The hero position is available here, which gives the knockback direction.
- **Texture layers:** `texture_index = [_, row, anim, frame]`; rows 0–7 are directions (`SECTOR_E=0…`), 8 is death and 9 is overkill (`player.py:386-392`, `constants.py:43-51`). The attack has only frames 0 and 1.
- **Combo hooks:**
  - **Chain:** open a combo window at swing end (`player.py:352`) instead of a plain reset, and advance a step on an LMB press edge.
  - **Per-step effects:** damage or knockback per step via `attack_monster_with_melee_attack` parameters.
  - **Reset:** in `switch_weapon`, `take_damage`, death and `resurrect_player`.
  - **Weapon-swap follow-up:** allow `switch_weapon` during the window and pre-arm the next weapon (`player.py:228,365`).
- **Consumables:** SPACE → `entity_manager.use_consumable_item` (`entity_manager.py:1061-1071`) → `apply_consumable_effect` (`:1092`). The flask heals `maxhealth//4` and has a 5 s cooldown.

### Player taking damage

- **Sources:**
  - monster melee: `combat_manager.py:50-57`, called from `monster.py:549`;
  - ranged: `:59-65`;
  - projectile hit: `collision_manager.py:99-104`;
  - AoE: `projectile.py:298-300`, which does `damage//2`.
- All of them end in **`Hero.take_damage`** (`player.py:395-417`). It sets `has_taken_damage` for the GUI overlay (`gui/gui_dmg_overlay.py:26-47`); pain at health > 0, dying at ≤ 0, overkill at ≤ −12.
- **There are no i-frames.** An early return at the top of `take_damage` covers every source. A projectile is marked `has_impacted` before the call (`collision_manager.py:103`), so whether projectiles pass through a dashing player is a separate decision.
- Player pain (`player.py:306-314`) is cosmetic: moving or attacking cancels it.

### Monster behaviour (`entities/characters/monster.py`, `utilities/monster_ai.py`, `entities/characters/ability.py`)

- **Stats** (`monster.py:47-58`):
  - HP: Ettin 10, Bishop 10, Lich 1666.
  - Base damage: Ettin 2.
  - Speed: 1.7 / 1.5 / 1.8.
  - Reflex: 2 / 2.2 / 3.6.
  - Interrupt chance: 50 / 70 / 10.
- **`update()`** (`monster.py:203-230`):
  1. weapon cooldowns
  2. abilities
  3. move and collide (`:212`)
  4. `update_decisions` (`:213`)
  5. animation, skipped while an ability is in use
  6. eye and death lights (`:227`)
- **`update_decisions`** (`monster.py:356-391`), in order:
  - the Lich swaps weapons when one is on cooldown;
  - idle: line-of-sight check and wake-up;
  - hero dead: stop;
  - weapon ready and (in melee range or has line of sight): `initialize_attack_sequence`;
  - otherwise: ability, walk, noise;
  - not living: stop and interrupt.
- **Attack sequence:**
  1. **Wind-up:** `initialize_attack_sequence` (`:622`) zeroes speed and locks facing. `is_preparing_attack` fills `monster_ai.increment_attack_decision_timer` (`monster_ai.py:259-265`): Ettin about 0.42 s, Bishop 0.38 s, Lich 0.23 s.
  2. **Animation:** `character_attack_animation` (`monster.py:531-561`) plays the prep sound at index 0; the Bishop is the only monster with one (`sound_player.py:137,250`).
  3. **Release:** damage or the projectile at index ≥ 2 (`:546-553`), held at 2 while chainfire shots remain. Release comes about 0.28 s (Ettin), 0.56 s (Bishop) or 0.48 s (Lich) after the wind-up.
  4. **End:** at index ≥ 3, `interrupt_attack` (`:543-544,666-671`), which only starts the weapon cooldown.
- **Interruption** (`monster.py:634,673-678`): checked only while attacking and in pain; one roll per attack.
- **Pain** changes only the animation (`:406-409,505-509`) and never stops walking.
- **Death:** overkill at `health <= -maxhealth//2` (`:644-664`).
- **Attacks:**
  - **Ettin mace:** 3 damage, cooldown 0.
  - **Bishop magic missiles:** 5 missiles 0.13 s apart, 1 damage each, cooldown 3.5 s, re-aimed at each release (`combat_manager.py:60`).
  - **Bishop `TELEPORT_BLUR`** (`ability.py:69-88`): a 0.42 s dash at speed 7 with the blur shader, cooldown about 3.3–4.2 s.
  - **Lich:**
    - `SPIKE_BALL_SPELL`: 5 damage, then 18 shards at 20° steps (`projectile.py:294-296`);
    - `WHIRLWIND_SPELL`: wanders, ticks damage and pulls the hero (`projectile.py:310-318`);
    - `RED_ORB_SPELL`: 8 damage plus AoE (`:298-308`);
    - `FLYING` (passive; crosses liquids, `collision_manager.py:43`);
    - `SUMMON_MONSTER` (`ability.py:90-120`; `random.choice` crashes on an empty tile list).
- **AI** (`monster_ai.py`):
  - Wake-up: a line-of-sight check every about 0.83 s in a ±45° cone, then 0.42 s to wake (`:267-273`; line of sight is `util.py:156-183`, 10 px march, stops at walls).
  - Roaming turns toward the hero 6/8 of the time (`:75-106`).
  - A* starts on a wall hit when ready, with a cooldown of about 3.3 s; otherwise `avoid_obstacle` (`collision_manager.py:53-58,152-169`).
  - Movement is 8-directional only (`monster.py:602-619`).
- **Existing telegraphs:**
  - the Lich eye-light ramp and fade (`monster.py:237-266`, constants `:36-42`);
  - the Bishop prep sound;
  - the summon fade-in (`:563-569`).
- **Projectiles:**
  - Speeds (`projectile.py:17`): bolt 13, necro ball 8, missile 6, spike ball 8, shard 13, whirlwind 4, red orb 5.
  - `combat_manager.launch_projectile(tile_index, map_pos, angle, weapon, launcher_type, dmg_mod)` (`:67-71`) takes any angle, so a spread is a loop. The spike-shard burst is the precedent. Monster aim angles use swapped x/y (`:61-62`).
  - The whirlwind's tick system (`projectile.py:252-262`) is a template for ground zones.
- **Stun fit:** add an `elif self.is_living and self.is_stunned:` branch at the top of `update_decisions` (before `:359`). It should mirror `:383-388`: zero the speed, interrupt the attack, `end_pathfinding()`, tick the timer and skip abilities. Reuse the pain sheet for the visuals.

### Collision and knockback (`utilities/collision_manager.py`, `entities/colliders/collider.py`)

- **Monster movement:** `Monster.update_position_and_detect_collisions` (`monster.py:292-340`) runs sub-steps (6 px x, 3 px y). Each sub-step updates the colliders and `tile_index`, then checks monster-vs-monster, level, items and player projectiles (`:325-335`), and stops on `has_collided` (`:337`).
- **Level** (`collision_manager.py:39-58`):
  - It checks the 4 quadrant mask colliders (`get_collision_matrix`, `:546-551`).
  - It pushes out 1 px at a time (`correct_character_position_by_vector`, `:186-420`).
  - For monsters it then **overwrites `facing_direction` and calls `set_speed_vector()`** (`:412-417`), and starts pathfinding or `avoid_obstacle`.
  - The colliding tile sprite (`TYPE`, `tile_index`, `map_position`) is known at that point.
  - Quadrant names are in image space (y down, N/S flipped against map y), so take the slam direction from the knockback velocity.
  - If all four quadrants collide, the correction is (0,0) and the monster stays embedded (`:400`).
- **Monster vs monster** (`:82-91`): sets `has_collided` and calls `avoid_obstacle`. It never pushes, so monsters can overlap. Both monsters are available there, which is the hook for damaging both.
- **Player vs monster:** `bump_entity_back` (`:422-473`) already shoves the monster for one frame (`monster.speed_vector = bounce/dt`, `:464`), but the AI overwrites it the next frame.
- **Projectile vs entity** (`:99-111`): calls `take_damage(damage)` only. The projectile's `angle` and `speed` (`projectile.py:95-100`) can give a knockback direction.
- **Displacement bookkeeping:** `update_tile_index` (`monster.py:342-354`) updates the direct-proximity lists and calls `entity_manager.move_entity_in_all_matrices` (`entity_manager.py:914-916`).
  - Far-proximity cells share list objects with `all_entity_matrix` (`entity_manager.py:214`), and `far_proximity_character_list` is rebuilt only when the hero changes tile (`player.py:198`).
  - The existing margin check (`monster.py:337,750-756`) stops monsters leaving the window. Knockback must reuse the same sub-step loop and break, or the far-proximity lists can be corrupted (double removal or double listing).
- **Pathfinding:**
  - The walker matrix blocks all `IMPASSABLE_TILES` (lava included); the flying matrix blocks only `WALL_LIKE` (`level_painter.py:174-194`).
  - The start node is `prevous_tile_index` (`monster.py:592`).
  - **Existing crash paths a knockback makes more likely:** `path[0]` is read without a check (`monster.py:594`), and `random.choice` runs on an empty list (`pathfinder.py:43`).

### Lava

- `LAVA = "v"` (`constants.py:202`), in `LIQUIDS` and `IMPASSABLE_TILES` (`:215-216`).
- For walking monsters, lava edge tiles have partial colliders (`tile.py:477-491`), so a monster stops at the edge and never enters lava. `FLYING` monsters cross it.
- The lava code in `level_painter.py:91-172` (surface, underglow, lights) is visual only. **Nothing damages entities on lava.**
- **Lava test:** `r,c = util.get_tile_index(pos)`, then `level_painter.level_layout[r][c] == LAVA` or `entity_manager.level_matrix[r][c].TYPE == LAVA`. `level_painter.get_tile_sprite_by_index` (`:197-198`) is broken: it refers to a missing `entity_manager.level_sprites_matrix`.
- **Hook:** `collision_manager.py:47-51`, where the colliding tile's `TYPE == LAVA` is known. For a knocked-back, non-flying monster, kill it or start a burn instead of the push-out.
- **Only `level_04_map` has lava** (258 cells); test_map and levels 1–3 have none. Testing lava kills needs lava added to the test map.

### Rendering hooks for hit feedback (`utilities/shader.py`, `utilities/instance_renderer.py`, `entities/effect.py`)

- **Camera:** `update_camera(x, y)` (`shader.py:578-582`) is a pyrr look-at, called from `main.py:259` with `hero.map_position`. Add the shake offset there. Aiming (`combat_manager.py:13-19,44-45`, `main.py:116-117`) and the cursor (`entities/cursor.py:27`) don't depend on the view matrix.
- **Sprite colour:** character and projectile instances pack `sprite.color` RGBA and `shader_effect[0..3]` (`instance_renderer.py:238-246,338-346`). On the lit path only `v_color.a` is read (`shader.py:285`); the output is `texel * diffuse` (`:307`). A flash would be `out_color.rgb = mix(out_color.rgb, vec3(1.0), v_color.r)` after `:307`, with `sprite.color[0]` decaying from 1 to 0. Shadow ovals return earlier and keep using `v_color.rgb` as their tint.
- **`effect_params.w` values in use:**
  - 1 = dirBlur (`shader.py:276`; params at `:194-198`; `ability.py:12`), reusable as a dash trail on the hero;
  - 2 = silhouette;
  - 3 = oval;
  - 4 = lava.
- **Effects:** there is no hit-spark or dust art. Effects are `Effect(tile_index, name)` placed per tile (`effect.py:31,136`), appended to `entity_manager.effect_list` directly (`entity_manager.py:962`). Free-position effects need a new constructor and new sprites.
- **Sound:** `play_melee_attack_sound(name, hit)` (`sound_player.py:255`; hit `ETHIT1`, miss `PUNCHMIS`), projectile impact (`:275`), monster pain, death and overkill (`:229-243`). Spare hit sounds are listed at `:55-65`.
- **Best trigger points for hit feedback:**
  - `Monster.take_damage` (`monster.py:637`), which every source reaches: melee `combat_manager.py:37`, projectiles `collision_manager.py:104`, AoE `projectile.py:304`, and the cutscene kill `cutscene_manager.py:126`, which should be excluded. Its death and overkill branches (`:649-664`) suit bigger shakes.
  - Once per swing at `combat_manager.py:33-37`.

## Code References

Permalinks at commit `4c69b7e`. Base URL: `https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/`

- [`utilities/t_ctrl.py:6-13`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/t_ctrl.py#L6-L13): global dt (the hit-stop hook)
- [`main.py:47-128`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/main.py#L47-L128): WSAD and mouse input (dash input, LMB press edge)
- [`main.py:259`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/main.py#L259): camera update call (screen shake)
- [`entities/characters/player.py:156-212`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/player.py#L156-L212): sub-stepped hero movement and collisions
- [`entities/characters/player.py:344-363`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/player.py#L344-L363): melee swing (combo chain)
- [`entities/characters/player.py:395-417`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/player.py#L395-L417): `Hero.take_damage` (i-frames)
- [`utilities/combat_manager.py:9-71`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/combat_manager.py#L9-L71): melee/ranged hit resolution, monster attacks, `launch_projectile`
- [`entities/characters/monster.py:292-391`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/monster.py#L292-L391): monster movement and `update_decisions` (knockback, stun)
- [`entities/characters/monster.py:531-678`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/monster.py#L531-L678): attack animation, speed vector, attack sequence, `take_damage`, interrupt
- [`utilities/monster_ai.py:237-273`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/monster_ai.py#L237-L273): attack decision and wind-up timer (telegraph length)
- [`utilities/collision_manager.py:39-111`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/collision_manager.py#L39-L111): level, monster-vs-monster and projectile collisions (wall slam, lava, collision damage)
- [`utilities/collision_manager.py:412-473`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/collision_manager.py#L412-L473): monster speed and facing overwrite after push-out; `bump_entity_back`
- [`utilities/shader.py:285-307`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/shader.py#L285-L307): lit path, where only `v_color.a` is used (hit flash)
- [`utilities/shader.py:578-582`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/shader.py#L578-L582): `update_camera`
- [`entities/projectiles/projectile.py:252-318`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/projectiles/projectile.py#L252-L318): tick damage, shard burst, AoE, whirlwind pull (templates for zones, spreads, pull)
- [`entities/characters/ability.py:69-120`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/characters/ability.py#L69-L120): teleport-blur dash (template for charges), summon
- [`entities/items/item.py:17-23`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/entities/items/item.py#L17-L23): weapon stat dicts (damage, attack speed, cooldowns)
- [`utilities/constants.py:202-216`](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/4c69b7ed64b216b6a6105b9ea66b71dc08423cb2/utilities/constants.py#L202-L216): `LAVA`, `LIQUIDS`, `IMPASSABLE_TILES`

## Architecture Insights

- **Game state is module globals plus flags on sprites.** States are booleans checked in long `if/elif` chains (`update_decisions`, `update_animation`), and new states (dashing, stunned, knocked back, combo window) fit that pattern. The risk is ordering: every new flag must be checked in the right branch, and reset in `resurrect_player`, `interrupt_attack` and on level change.
- **Timers are float counters incremented by `k*dt`**, with per-feature constants and no shared timer helper. New timers should follow the `0.01667*dt` = seconds convention.
- **Per-name dicts** (`MAX_HEALTH_DICT`, `SPEED_DICT`, `WEAPON_*_DICT`) are the tuning convention, and new per-monster or per-weapon tunables (knockback resistance, telegraph length, recovery) should follow it.
- **Movement and collision are coupled by design.** Collisions both resolve position and change AI state (pathfinding, avoidance, speed and facing overwrite). Any externally applied motion has to bypass the AI side effects explicitly.
- **The light-shadows change showed that GL-free maths modules work well** (`utilities/lighting.py`). Knockback and collision maths could live in a small GL-free module the same way, but the existing collision code is pygame-mask based, so most changes will be in place.

## Historical Context (from prior changes)

- `context/changes/light-shadows-fix/plan.md`:
  - It established the `PITS_SMOKE` autostart smoke run (now on `test_map`) and the debug keys (L, H, I).
  - It established the test-map showcase pattern (`entities/level/level.py` `test_map_items`).
  - It flagged the "list mutated while iterated in `update_all_objects_in_far_proximity`" bug, which is still unfixed and relevant once knockback kills monsters mid-frame.
- `context/changes/light-shadows-fix/reviews/impl-review.md` F2: `fill_map_with_monsters(20)` stays off on purpose (it fills about 20% of floor tiles). Combat tests rely on hand-placed spawn lists.
- `context/changes/light-shadows-fix/research.md` §4: the rendering pipeline constraints (instance layout, `effect_params` usage) that the hit flash and dash trail must respect.

## Related Research

- `context/changes/light-shadows-fix/research.md`: lighting and shadow pipeline, instance layout, shader paths.

## Open Questions

1. **Dash input:** SHIFT, right mouse or SPACE (SPACE is currently the consumable)? Should the dash direction come from WSAD, or the mouse when no key is held?
2. **Projectiles vs dashing player:** pass through (Enter the Gungeon style) or still impact while i-frames block the damage?
3. **Knockback while attacking:** should a knocked-back monster's attack be cancelled always, or only on a heavy hit (finisher)? Do bosses resist knockback (per-monster resistance dict, Lich immune)?
4. **Lava kill semantics:** instant overkill, or a burn over time while the monster is pushed onto the lava tile? Lava is impassable, so the monster must be allowed to enter the lava cell when knocked back.
5. **Combo art:** reuse the 2 attack frames per combo step (play speed and knockback differ per step), or add sheet columns? Adding columns needs art for 8 directions.
6. **Hit-effect sprites:** there are no spark or blood sprites. Use a lights-only flash at first (we have impact lights), or add a small spark sheet?
7. **Monster-vs-monster:** should a knocked monster that hits another transfer part of its impulse (chain reactions) or only deal damage to both?
8. **Test content:** add a lava pool and a monster gauntlet to `test_map`, since only level 4 has lava.
9. **Pre-existing crash risks:** empty-path `path[0]` (`monster.py:594`) and `random.choice` on an empty list (`pathfinder.py:43`, `ability.py` summon). Should these be fixed in scope, since knockback makes them more likely?
