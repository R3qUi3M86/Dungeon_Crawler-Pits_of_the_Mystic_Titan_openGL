# Combat Feel Implementation Plan

## Overview

Turn combat from strategic kiting into reflex play, in four playable steps:
1. A dash with invulnerability frames, and hit feedback: hit-stop, screen shake, hit flash.
2. Knockback physics: wall and monster slams, stun, lava kills, a pull.
3. Enemies you must read and punish: per-monster wind-up tells and recovery windows.
4. Combos: a 3-hit sword chain, a dash-attack, and weapon-swap follow-ups.

No new sprite art and no new sounds.

## Current State Analysis

Full detail is in `context/changes/combat-feel/research.md`.

- **Player:**
  - No dash, no i-frames, no knockback.
  - LMB is polled as held, so swings auto-repeat (`main.py:119`).
  - The sword swing deals damage once, when its index crosses 1 (`player.py:344-363`). It has only 2 attack frames per direction (`player.py:263-273`).
- **Damage entry points:** every damage source ends in `Monster.take_damage` (`monster.py:637`) or `Hero.take_damage` (`player.py:395`).
- **Monsters:**
  - The wind-up is 0.23–0.42 s of standing still, with no animation (`monster_ai.py:259-265`).
  - There is no recovery: the Ettin mace has cooldown 0 (`item.py:22`).
  - Pain doesn't stop movement (`monster.py:603`).
  - The AI and the collision response overwrite `speed_vector` and `facing_direction` every frame (`monster.py:580-619`, `collision_manager.py:412-417`).
- **Collision:**
  - Movement is sub-stepped, at most 6 px on x and 3–4 px on y, with a check per sub-step, so fast motion can't tunnel through walls.
  - Monster-vs-monster contact only steers (`collision_manager.py:82-91`).
  - Lava is impassable; a walking monster stops at its edge like at a wall (`constants.py:215-216`).
  - Nothing damages anything on lava. Only `level_04_map` has lava.
- **Time and rendering:**
  - `t_ctrl.dt` (a frame multiplier, about 1 at 60 fps) drives almost everything.
  - The camera is set once per frame (`main.py:259` → `shader.update_camera`). Aiming is screen-space.
  - The lit sprite path ignores `v_color.rgb` (`shader.py:285`). Tiles carry colour `[1,1,1,1]` (`tile.py:34`) through that same path, and the fragment shader can't tell object types apart.
  - Face culling is off, so a negative x scale mirrors a sprite.
- **Known crash risks:**
  - `path[0]` on an empty path (`monster.py:594`);
  - `random.choice([])` in `pathfinder.py:43` and the summon ability;
  - lists mutated while being iterated: effects remove themselves from `effect_list` during `update()` (`effect.py:125,131,151`), and summons and removals change the character list mid-loop (`entity_manager.py:345-367`).

## Desired End State

**Feel**
- SHIFT dashes in the WSAD direction (towards the mouse when standing still).
- During the dash the hero:
  - is invulnerable;
  - passes through monsters and projectiles;
  - is stopped by walls;
  - shows a blur trail.
- Every landed hit gives a short hit-stop, a small screen shake and a white flash on the target. Kills and heavy hits give stronger versions.
- The hero flashes when hit.

**Physics**
- Every hit pushes the monster a little. Heavy hits launch it:
  - into a wall: bonus damage and a stun;
  - into another monster: both take damage and are stunned;
  - into lava (non-flying monsters): it sinks below the surface, with a glowing rim, and dies.
- The right mouse button yanks monsters in a short cone in front of the hero towards it, stopping at melee range, on a cooldown.
- Per-monster resistance: the Iron Lich barely staggers, is never stunned and floats over lava.

**Enemies**
- Each monster telegraphs, then strikes fast, then stays open for a recovery window:
  - Ettin: holds its raised-club pose;
  - Dark Bishop: a green glow builds in its hands;
  - Iron Lich: the existing eye light.
- Pain staggers monsters briefly.

**Combos**
- LMB presses (not holds) chain 3 sword hits inside a short window: hit 2 plays mirrored, hit 3 is a heavy finisher with a blur and a bigger shake.
- Attacking during or right after a dash performs a heavy lunge.
- Switching weapon during the combo window fires the new weapon immediately, with bonus damage against stunned monsters.

**Test map:** a monster gauntlet near walls and a lava pool cover every case.

### Key Discoveries:

- `utilities/t_ctrl.py:6-13`: the single dt source; hit-stop goes here, timed in real ms.
- `main.py:259`: the camera call; the screen-shake offset goes here. The HUD uses its own shader and does not shake.
- `utilities/shader.py:285-307`: on the lit path only `v_color.a` is used. Characters' `color[0]` can drive a white flash, but only through a characters-only varying, because tiles have `color = [1,1,1,1]`.
- `entities/characters/player.py:156-212` and `monster.py:292-340`: sub-stepped movement. Knockback and dash must go through these loops, which keeps the far-proximity margin check (`monster.py:337,750-756`) and `update_tile_index` bookkeeping intact.
- `utilities/collision_manager.py:47-58`: the wall and lava hook; the colliding tile's `TYPE` is known here.
- `utilities/collision_manager.py:82-91`: the monster-vs-monster hook; both monsters are known here.
- `utilities/cutscene_manager.py:100-117`: the Lich's portal-exit reveal uses alpha-map layer 243. That mask is a one-off for that sprite, so it is **not** reusable for the lava sink, which gets its own procedural shader effect (Phase 2 §7).
- `entities/characters/ability.py:69-88`: the `TELEPORT_BLUR` dash, which shows how a timed speed override plus the blur shader effect (`effect_params.w == 1`) works.
- `utilities/monster_ai.py:259-265`: the wind-up timer; this is where wind-up length is controlled.

## What We're NOT Doing

- **Power-ups** and the roguelite pick-1-of-3 (a future change).
- **New sprite art or sounds.** Visual tells use poses, lights and tint only; combo variety uses mirroring and blur.
- **New hit-effect sprites** (sparks, blood). Feedback is flash, shake, hit-stop and the existing impact lights.
- **Space-covering monster attacks** (sweeps, charges, spreads, ground zones). They come later, on top of the Phase 3 telegraph and recovery framework.
- **Ranged-attack AI** (keeping distance, range checks).
- **HUD elements** for dash or pull cooldowns.
- **Pull as a projectile or Necrolight alternate fire.** The pull is a weapon-independent hero ability.
- **Rebalancing levels 1–4 spawn lists**, and turning `fill_map_with_monsters` back on.

## Implementation Approach

Every new behaviour is a flag and timer on the sprite, checked in the existing `if/elif` state chains. Timers use the `0.01667*dt` = seconds convention. Tunables live in per-name dicts or module constants.

Motion that isn't AI-driven (dash, knockback, pull, sink) gets its own vector. It is applied inside the existing sub-stepped movement loop and suppresses AI decisions while active. That keeps collision, tile bookkeeping and far-proximity lists consistent.

Hit feedback is triggered from the two `take_damage` entry points, so every damage source gets it for free. Callers can pass a "heavy" flag and a source position.

Each phase ends playable on the test map and is verified with the existing `PITS_SMOKE` run plus manual play.

## Critical Implementation Details

**Hit-stop timing.**
- Hit-stop scales `t_ctrl.dt` down to a near-freeze for 50–120 ms. Its own timer must count real milliseconds (`pygame.time.get_ticks()`), never scaled dt, or it never ends.
- **dt must never reach 0.** `bump_entity_back` divides by it (`collision_manager.py:464`), so a full freeze while the hero touches a monster raises ZeroDivisionError. Floor the hit-stop time scale at `HITSTOP_TIME_SCALE = 0.05`.
- Several systems ignore dt and keep running during hit-stop: the lava time uniform, the chainfire counters and `projectile.damage_ticks`. That's acceptable for ≤ 120 ms.
- Hit-stop must not trigger during the boss cutscene kill (`cutscene_manager.overkill_kill_all_monsters`). Feedback calls take an opt-out.

**Knockback vs AI and collision ordering.**
- While `knockback_timer > 0`, `update_decisions` and `set_speed_vector` must not run.
- The collision response at `collision_manager.py:412-417` must not rewrite `facing_direction` or `speed_vector`.
- The level-collision branch must skip the pathfinding and `avoid_obstacle` calls (`:53-58`). Otherwise a knocked-back monster gets its velocity and AI state overwritten on its first wall touch, and the slam never registers.
- Slam direction comes from the knockback vector. The collider quadrant names are in image space (N/S flipped).

**Lava entry.**
- Lava is in `IMPASSABLE_TILES`, and its edge tiles have partial colliders. A heavy-knocked, non-flying monster touching a `LAVA` tile must:
  1. switch to a "sinking" state instead of being pushed out;
  2. stop colliding with the level;
  3. move a few px further in;
  4. sink through the procedural sink effect (`effect_params.w == 5`, see Phase 2 §7);
  5. die as overkill and be removed with no corpse.
- The sink effect and the silhouette path both use the feet pivot `f = IDC/256` in quad-local y. Use the same value, so the cut line starts exactly at the feet.

**Mirrored combo hit and shadows.**
- Hit 2 mirrors the sprite through a negative x scale in its packed model. The silhouette shadow copies the caster's scale, so the shadow mirrors with it.
- The mirrored hit swaps the sword hand for its ~0.3 s. This is the user's accepted trade-off against the "east side casts east" shadow invariant.
- The oval shadow pass is unaffected, because it builds its own scale.

**Iteration safety.**
- From Phase 2, knockback kills, lava removals and summons change entity lists mid-update.
- Iterate the character, item, effect and projectile update loops in `update_all_objects_in_far_proximity` over snapshot copies (`list(...)`). Skip entries that were removed from the live list during the frame.

---

## Phase 1: Feel — dash, i-frames, hit feedback, test map

### Overview

A SHIFT dash with invulnerability, and hit-stop, screen shake and hit flash on every landed hit. Also the test content every later phase uses.

### Changes Required:

#### 1. Dash input and hero dash state

**Files**: `main.py`, `entities/characters/player.py`

**Intent**: SHIFT starts a dash when it's off cooldown and the hero is living, not travelling and not in a cutscene.
- **Direction:** the current WSAD direction, or towards the mouse when no movement key is held.
- **Speed:** a fixed vector, about 3× run speed with the 0.55 ground squash on y, for about 0.18 s. It bypasses the `speed_scalar` acceleration and clamping in `get_player_wsad_input`.
- **Exit:** the dash ends early on a wall hit. Afterwards the speed scalar resumes from zero.

**Contract**:
- `Hero` gets `is_dashing`, `dash_timer`, `dash_cooldown_timer` and `dash_vector`.
- Module constants: `DASH_SPEED`, `DASH_DURATION`, `DASH_COOLDOWN` (about 0.6 s) and `IFRAME_EXTRA` (about 0.05 s past the dash end).
- Timers tick in `Hero.update` in seconds (`0.01667*dt`).
- An attack or weapon switch cannot start mid-dash until Phase 4 adds the dash-attack.

#### 2. Invulnerability and pass-through

**Files**: `entities/characters/player.py`, `utilities/collision_manager.py`

**Intent**: While invulnerable, `Hero.take_damage` returns early. That covers monster melee, projectiles and area damage.
- Projectiles skip the hero entirely: no impact, they keep flying. The guard goes **inside the per-character loop** of `projectile_vs_entity_collision` (`collision_manager.py:99-104`): skip any character for which `getattr(character, 'is_invulnerable', None)` reports true, before `has_impacted` is set. That function is shared by three call sites (`monster.py:335`, `player.py:207`, `projectile.py:187`), so guarding only the hero's call would miss the projectile's own check.
- The dashing hero passes through monsters: skip `player_vs_monster_movement_collision` and `bump_entity_back`.
- Walls still stop the dash.

**Contract**: `Hero.is_invulnerable()` is true while dashing, and for `IFRAME_EXTRA` after the dash ends.

#### 3. Dash trail

**File**: `entities/characters/player.py`

**Intent**: While dashing, set the hero's `shader_effect` to the directional blur (`effect_params.w == 1`), oriented along the dash, the same way the Bishop's `TELEPORT_BLUR` ability uses it. Clear it when the dash ends.

**Contract**: The blur params are `(samples, max_samples, angle, 1)`, following `ability.py`. Only the hero's own instance gets the effect; the silhouette and oval shadows don't.

#### 4. Feedback module

**File**: `utilities/feedback.py` (new, GL-free)

**Intent**: One place that owns hit-stop, screen shake and hit-flash timing.
- `hit_stop(ms)` keeps the longest active request.
- `shake(strength)` adds trauma that decays with real time.
- `flash(sprite)` sets the sprite's flash to 1, decaying to 0 over about 0.12 s.
- `update()` runs once per frame.

**Contract**:
- `feedback.time_scale()` → `HITSTOP_TIME_SCALE` (0.05) to 1.0, never 0.
- `feedback.camera_offset()` → `(dx, dy)` px.
- `feedback.flash(sprite)`, `feedback.update_flashes(sprites)`.
- Flash values live in characters' `sprite.color[0]`. The vertex shader forwards it as `v_flash` only for object type 1 (characters), and 0 for every other type, so tiles (`color = [1,1,1,1]`) never flash.
- Tunables are module constants: `HITSTOP_HIT_MS` ≈ 50, `HITSTOP_HEAVY_MS` ≈ 90, `HITSTOP_KILL_MS` ≈ 110, plus shake strengths and decay.

#### 5. Wiring hit-stop, shake and flash

**Files**: `utilities/t_ctrl.py`, `main.py`, `utilities/shader.py`, `entities/characters/monster.py`, `entities/characters/player.py`

**Intent**:
- `adjust_delta_time` multiplies `dt` by `feedback.time_scale()`.
- `draw_sprites` passes `hero.map_position + feedback.camera_offset()` to `update_camera`.
- The vertex shader gets a new `v_flash` output: `a_color.r` when `a_object_type == 1`, else 0. The lit fragment path mixes the output toward white by `v_flash`, after the existing `texel * diffuse`. It must not read `v_color.r` directly, or every tile turns white.
- `Monster.take_damage` triggers flash, hit-stop and shake. Kill and overkill get stronger values.
- `Hero.take_damage` triggers flash and a small shake, but no hit-stop.

**Contract**:
- `Monster.take_damage(damage, feedback=True)`. The cutscene kill passes `feedback=False`.
- Melee triggers at most one hit-stop and shake per swing, even when several monsters are hit; the feedback module keeps the maximum.
- Characters' default colour stays `[0,0,0,1]`, so nothing changes visually until a flash is set.
- Silhouette and oval paths return before the flash mix.

#### 6. Test map content

**File**: `entities/level/level.py`

**Intent**: Extend `test_map` and `test_map_monsters` so that one walk covers:
- a gauntlet of 3–4 Ettins and 2 Bishops placed near walls and near each other, for slams and monster collisions;
- a lava pool (at least 3×3 `v` cells) with walkable floor around it and a couple of Ettins beside it.

The Iron Lich and its Bishop stay.

**Contract**:
- The lava cells must be fully enclosed by floor so the tile picker chooses the lava edge sprites, as in `level_04_map`.
- Monster tile indices must be floor tiles.
- The lava pool must not block the hero's path to the existing light showcase.

#### 7. Autoplay smoke mode

**File**: `main.py` (plus a small `utilities/autoplay.py` if it grows past about 40 lines)

**Intent**: With `PITS_SMOKE_AUTOPLAY=1` (only together with `PITS_SMOKE`), a seeded script drives the hero headless, so the smoke run exercises the new input paths. Each frame it:
- aims at the nearest living monster;
- walks towards it;
- presses attack;
- dashes every N frames;
- switches weapons on a fixed schedule.

Later phases extend it:
- Phase 2: pull on cooldown, and launch one monster into the lava pool;
- Phase 4: timed presses inside the combo window, and a dash-attack.

**Contract**:
- Autoplay writes the same hero state the real input functions write: `speed_vector`, `facing_direction`, `is_attacking`, plus the new dash, pull and combo triggers. It doesn't fake pygame events.
- The script is deterministic: `random.seed` comes from `PITS_SMOKE_SEED`, default 1.
- The `SMOKE OK` line gains counters for what was exercised. Phase 1: `dashes=`, `hits=`. Later phases add `slams=`, `lava_sinks=`, `pulls=`, `stuns=`, `recoveries=`, `finishers=`, `dash_attacks=`.
- With autoplay on, a hero death respawns the hero (as P does), so the run lasts all its frames.
- Without the variable, behaviour is unchanged.

### Success Criteria:

#### Automated Verification:

- Smoke run passes on the updated test map: `PITS_SMOKE=600 timeout 120 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Normal launch reaches the menu with no traceback: `timeout 15 ./venv/Scripts/python.exe main.py` exits 124
- The feedback module is GL-free: `grep -c "OpenGL" utilities/feedback.py` prints 0
- Autoplay smoke exercises dash and hits: `PITS_SMOKE=900 PITS_SMOKE_AUTOPLAY=1 timeout 150 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK` with `dashes` > 0 and `hits` > 0

#### Manual Verification:

- SHIFT dashes in the movement direction (or towards the mouse when standing still) with a blur trail; walls stop it; the cooldown prevents spamming
- Dashing through a Bishop missile volley or Lich spike shards takes no damage, and the projectiles fly on; dashing through an Ettin passes through it
- Every sword, crossbow and Necrolight hit shows a flash, a brief hit-stop and a small shake; kills feel stronger; the HUD doesn't shake and aiming isn't thrown off
- Getting hit flashes the hero
- The test map has the gauntlet and a correctly drawn, glowing lava pool, and the light showcase is still reachable
- The boss entry cutscene still plays without hit-stop or shake glitches

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Physics — knockback, slams, stun, lava, pull, robustness

### Overview

Every hit pushes monsters, and heavy hits launch them into walls, each other or lava. Add a stun state, the right-mouse pull and per-monster resistance. Fix the crash paths that knockback makes likely.

### Changes Required:

#### 1. Iteration safety

**File**: `utilities/entity_manager.py`

**Intent**: Iterate the per-frame update loops in `update_all_objects_in_far_proximity` over snapshot copies of the character, item, effect and projectile lists. Skip anything removed from the live list during the frame, so removals and summons never skip or repeat entries.

**Contract**: No behaviour change. A summoned monster starts updating on the next frame.

#### 2. Pathfinding crash guards

**Files**: `entities/characters/monster.py`, `utilities/pathfinder.py`, `entities/characters/ability.py`

**Intent**: Guard the crash paths that a knocked-back monster in an odd tile can trigger:
- An empty A* path ends pathfinding and falls back to `avoid_obstacle`, instead of reading `path[0]`.
- `random.choice` on an empty neighbour or summon-tile list is skipped: no target, no summon this time.

**Contract**: No change when paths exist.

#### 3. Knockback state on monsters

**Files**: `entities/characters/monster.py`, `utilities/collision_manager.py`

**Intent**: Monsters get a knockback vector and timer. While the timer runs:
- the movement loop uses the vector (decaying over the duration) instead of `speed_vector`;
- `update_decisions` and the abilities are skipped;
- an attack in progress is interrupted.

The collision responses must not overwrite facing or speed, or start pathfinding or obstacle avoidance, while knocked back (see Critical Implementation Details).

**Contract**:
- `Monster.apply_knockback(direction_xy, strength, heavy)`.
- `KNOCKBACK_RESISTANCE_DICT = {ETTIN: 1.0, DARK_BISHOP: 1.2, IRON_LICH: 0.15}`, a multiplier on received distance.
- `STUNNABLE_DICT`, where the Lich is False.
- Light pushes are about 15–25 px; heavy launches are about 90–140 px over about 0.25 s.
- Knockback distance is screen-space, with y scaled by the 0.55 ground squash.

#### 4. Who knocks back

**Files**: `utilities/combat_manager.py`, `utilities/collision_manager.py`, `entities/projectiles/projectile.py`

**Intent**: Every damaging hit from the hero applies knockback, directed away from the source:
- melee: hero → monster;
- projectiles: along the projectile's angle;
- area damage: centre → monster.

Light knockback is the default. In this phase only the Necrolight ball is heavy; Phase 4 makes the sword finisher and dash-attack heavy. Monster-on-monster damage does not chain new knockback.

**Contract**:
- `attack_monster_with_melee_attack(weapon, damage_modifier, heavy=False)`.
- Projectiles carry `is_heavy`, from a per-name `PROJECTILE_HEAVY_DICT`.

#### 5. Stun state

**Files**: `entities/characters/monster.py`, `utilities/monster_ai.py`

**Intent**: A stunned monster stands still, can't attack or use abilities, shows its pain frame and ends pathfinding. It recovers after `STUN_DURATION` (about 1.0 s). A new stun while stunned refreshes the timer, but slams need a heavy launch, so walls can't chain-lock a monster with normal hits.

**Contract**:
- `Monster.stun(seconds)`.
- `is_stunned` is checked at the top of `update_decisions`, mirroring the not-living branch (`monster.py:383-388`).
- It has no effect on monsters whose `STUNNABLE_DICT` entry is False.

#### 6. Slams: wall and monster

**File**: `utilities/collision_manager.py`

**Intent**: Slams only apply when the moving monster is in a heavy knockback.
- **Wall slam:** in `character_vs_level_collision`, a wall-like tile deals `SLAM_DAMAGE`, stuns, ends the knockback, and triggers shake and hit-stop.
- **Monster slam:** in `monster_vs_monster_collision`, both monsters take `SLAM_DAMAGE` and are stunned, and the struck monster receives a light knockback along the same direction. Only one slam per knockback.

**Contract**: The slam damage goes through `take_damage`, so flash and death or overkill behave as usual.

#### 7. Lava sink

**Files**: `utilities/collision_manager.py`, `entities/characters/monster.py`

**Intent**: In a heavy knockback, a non-flying monster that touches a `LAVA` tile enters a sinking state instead of being pushed out:
- no more level collisions or AI;
- it drifts a few px further in;
- it sinks through a new procedural shader effect on the character path, `effect_params = (sink, f, 0, 5)`:
  - `sink` ramps from 0 to 1 over about 0.6 s and raises a horizontal cut line from the feet pivot `f` to the top of the quad;
  - the fragment shader discards texels below the cut line;
  - a thin band just above the line glows hot orange (emissive, ignores lighting);
  - the sprite also drifts a few px down and towards the lava;
  - this works for any sprite, with no art and no alpha map;
- a strong impact light flashes;
- it dies as overkill and is removed with no corpse;
- it drops its loot only if the drop would land on floor.

**Contract**:
- `Monster.start_lava_sink()`.
- A sinking monster casts no silhouette and no contact oval.
- Flying monsters (`FLYING` ability) never sink.

#### 8. Pull

**Files**: `main.py`, `entities/characters/player.py`, `utilities/combat_manager.py`

**Intent**: The right mouse button (press, off cooldown) pulls every living monster inside a cone towards the hero:
- the cone is ±35° of the aim, within about 220 px;
- it applies a light-category knockback towards the hero, sized to stop at about melee range;
- there is no damage, and resistance applies.

Pulled monsters can still collide with walls or monsters, but don't slam (light).

**Contract**:
- `Hero.pull()` and `PULL_RANGE`, `PULL_ANGLE`, `PULL_COOLDOWN` (about 3 s).
- The pull uses the same knockback state as item 3, with the direction monster → hero.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=600 timeout 120 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Update loops iterate over snapshots: code review of `update_all_objects_in_far_proximity` shows `list(...)` copies for characters, items, effects and projectiles
- Empty-path guard exists: code review shows no unguarded `path[0]` in `monster.py` and no unguarded `random.choice` in `pathfinder.py` or the summon ability
- Autoplay smoke exercises physics: `PITS_SMOKE=1200 PITS_SMOKE_AUTOPLAY=1 timeout 180 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK` with `pulls`, `slams`, `stuns` and `lava_sinks` all > 0

#### Manual Verification:

- Sword and crossbow hits nudge monsters back; Necrolight balls launch them
- A launched Ettin hitting a wall takes extra damage and is stunned (stands still, pain frame, can't attack) for about 1 s, then resumes normally
- Launching a monster into another damages and stuns both
- A launched Ettin entering the lava pool sinks below a glowing cut line and dies, leaving no corpse
- Normal hits against an Ettin pinned to a wall never stun-lock it
- Right mouse pulls monsters in a cone towards the hero, stopping near melee range; the cooldown works; the Lich barely moves
- The Iron Lich staggers only slightly, is never stunned, and isn't affected by lava
- Knocked-back monsters resume chasing afterwards with no freezes or crashes, including near corners and other monsters
- Killing many monsters quickly and summoning (Lich) cause no skipped updates or errors

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Enemies — telegraphs, recovery, pain stagger

### Overview

Make monster attacks readable and punishable: a longer, visible wind-up per monster, a faster strike, a recovery window, and a short stagger on pain.

### Changes Required:

#### 1. Wind-up tells

**Files**: `entities/characters/monster.py`, `utilities/monster_ai.py`

**Intent**: During `is_preparing_attack`, each monster shows its tell, and the wind-up length comes from a per-name `WINDUP_DICT`:
- **Ettin:** the attack animation's first frame (raised club) instead of the walk pose.
- **Dark Bishop:** a growing green hand light (an `extra_lights` entry at hand height that ramps up), following the existing Lich eye-light pattern.
- **Iron Lich:** unchanged; its eye light already ramps.

**Contract**:
- Starting values for `WINDUP_DICT` (seconds): Ettin 0.6, Bishop 0.55, Lich 0.45.
- The wind-up locks facing and aim at its start. The Bishop re-aims at each missile today (`combat_manager.py:60`); it keeps its current per-shot aim for volleys, and the first missile goes where the tell pointed.
- Knockback or stun during the wind-up cancels it.

#### 2. Faster strike and recovery

**Files**: `entities/characters/monster.py`, `entities/items/item.py`

**Intent**: After the release:
- the attack animation finishes faster: raise the monster weapon attack speeds, starting with the Ettin mace;
- the monster enters `is_recovering` for a per-name `RECOVERY_DICT` duration, starting at about 0.6 s.

During recovery the monster:
- can't move, attack or use abilities;
- holds its last attack frame;
- always gets interrupted by pain (no random roll);
- takes `RECOVERY_DAMAGE_MULT` (about 1.5×) damage.

**Contract**:
- Recovery starts where `interrupt_attack` is called at the end of the animation (`monster.py:543-544`). It doesn't start on cancels.
- The Ettin mace gets a small non-zero cooldown, so an Ettin can't swing again straight after recovery.

#### 3. Pain stagger

**File**: `entities/characters/monster.py`

**Intent**: Pain stops movement for its short duration (about 0.33 s): `set_speed_vector` yields zero while `is_in_pain`. Stun and knockback take precedence.

**Contract**: No change to interrupt chances outside recovery.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=600 timeout 120 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Autoplay smoke exercises wind-ups and recovery: `PITS_SMOKE=1200 PITS_SMOKE_AUTOPLAY=1 timeout 180 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK` with `recoveries` > 0

#### Manual Verification:

- An Ettin visibly raises its club and holds it before swinging; the swing comes fast; dashing or sidestepping during the hold avoids it
- A Bishop's hands glow green before its missile volley, and you can see it coming in the dark
- After each attack, monsters stand open for a moment; hits during that window interrupt them and deal visibly more damage
- Monsters briefly stop when hurt
- The Lich fight is still winnable and feels fair; the boss cutscene still works
- Overall, the test-map gauntlet feels like dodge-then-punish rather than kiting

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Combos — sword chain, dash-attack, swap follow-ups

### Overview

LMB presses chain a 3-hit sword combo with a heavy finisher. Attacking out of a dash lunges. Switching weapons mid-combo fires immediately, with a bonus against stunned monsters.

### Changes Required:

#### 1. LMB press detection

**File**: `main.py`

**Intent**: Track LMB press edges as well as the held state. Holding LMB keeps today's auto-repeat of the first hit. Only fresh presses inside a combo window advance the chain.

**Contract**: `Hero.attack_pressed` is set for one frame on a press edge. `is_attacking` handling stays as it is for holding.

#### 2. Combo chain

**Files**: `entities/characters/player.py`, `utilities/combat_manager.py`

**Intent**:
- When a sword swing ends, open a `COMBO_WINDOW` (about 0.35 s). A press inside it starts the next step. Otherwise the chain resets to step 1.
- Per-step tuning lives in `COMBO_STEPS`:
  - **Step 1:** today's swing.
  - **Step 2:** slightly faster, mirrored sprite (negative x scale).
  - **Step 3, the finisher:** slower wind-up, more damage, wider hit arc, heavy knockback, directional blur on the hero, bigger shake and hit-stop.
- The combo resets on weapon switch, on taking damage, on death and on resurrect.

**Contract**:
- `COMBO_STEPS` entries: speed multiplier, damage bonus, arc margin, heavy flag, mirror flag.
- `attack_monster_with_melee_attack` takes `arc_margin` and `heavy` parameters; the default arc stays ±30°.
- Mirroring only flips the hero's own packed scale; the silhouette copies it.

#### 3. Dash-attack

**File**: `entities/characters/player.py`

**Intent**: Pressing attack with the sword during a dash, or within about 0.15 s after it, performs a lunge:
- the dash ends into a short forward slide;
- one heavy hit with a wider reach is applied at the hit point;
- it counts as combo step 1, so the chain can continue into step 2.

**Contract**: The dash-attack reuses the step-3 feedback but has its own damage bonus. Invulnerability ends when the lunge begins.

#### 4. Weapon-swap follow-ups

**Files**: `main.py`, `entities/characters/player.py`, `utilities/combat_manager.py`, `entities/projectiles/projectile.py`

**Intent**:
- Switching to the crossbow or Necrolight (keys 2/3) during the combo window, or while a monster in the hero's aim cone is stunned, is allowed. Today a switch is refused while attacking.
- The first shot fires immediately, ignoring the weapon's ready cooldown once per switch.
- Projectiles that hit a stunned monster deal `STUN_BONUS_MULT` (about 1.5×) damage.

**Contract**:
- `switch_weapon` accepts mid-window swaps; normal swaps are unchanged.
- The bonus is applied in the projectile-vs-monster path via `monster.is_stunned`.

### Success Criteria:

#### Automated Verification:

- Smoke run passes: `PITS_SMOKE=600 timeout 120 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK`
- Autoplay smoke exercises combos: `PITS_SMOKE=1200 PITS_SMOKE_AUTOPLAY=1 timeout 180 ./venv/Scripts/python.exe main.py` exits 0 and prints `SMOKE OK` with `finishers` and `dash_attacks` > 0

#### Manual Verification:

- Holding LMB still auto-swings step 1; three timed presses perform hit 1, a mirrored hit 2, and a heavy finisher with blur, a bigger shake and a launch
- The finisher launches Ettins into walls, other monsters or lava, triggering Phase 2 slams and sinks
- Attacking out of a dash performs a lunge that launches the target and can chain into hit 2
- After a finisher stuns a monster, pressing 2 fires the crossbow immediately, and the bolt deals bonus damage to the stunned target
- Taking damage or switching weapons resets the chain; no stuck attack states after death and resurrect (P)
- The mirrored hit's shadow mirrors with the sprite; no visual glitches in the oval pass

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

- None. The project has no test suite, and this change doesn't add one.
- `utilities/feedback.py` stays GL-free, so its timing maths could be tested later.

### Integration Tests:

- The `PITS_SMOKE` autostart run on `test_map` (600 frames) catches shader compile errors, GL errors and Python exceptions in the update loop.
- `PITS_SMOKE_AUTOPLAY=1` adds a seeded scripted player (dash, attack, pull, combos, a lava launch) and prints counters of the exercised paths. It catches exceptions in every new code path, but it doesn't judge feel. Feel is verified manually.

### Manual Testing Steps:

1. Walk the test-map gauntlet: dash through attacks and projectiles, and check hit feedback on every weapon.
2. Launch Ettins with the Necrolight (Phase 2) or the finisher (Phase 4) into walls, into each other and into the lava pool.
3. Pull a group with right mouse and follow up with a combo.
4. Fight the Iron Lich: little knockback, no stun, readable eye tell, recovery windows.
5. Stand next to a wall-pinned Ettin and swing normally: no stun-lock.
6. Play level 1 for a few minutes and level 4 through the boss cutscene to catch regressions.

## Performance Considerations

- Knockback, stun and the tells are per-monster scalar work inside existing loops, which is negligible.
- Pull checks monsters in far proximity only.
- Hit-stop pauses simulation, not rendering.
- Snapshot copies of the entity lists add one allocation per list per frame, which is acceptable at current counts. The `shadow_ms` budget from the light-shadows change is unaffected.

## Migration Notes

None. There are no saves or persistent data.

## References

- Related research: `context/changes/combat-feel/research.md`
- Dash and blur precedent: `entities/characters/ability.py:69-88`
- Feet-pivot precedent for the sink effect: the silhouette path in `utilities/shader.py` (`effect_params.w == 2`, `f = IDC/256`)
- Telegraph-light precedent: `entities/characters/monster.py:237-266` (Lich eye lights)
- Prior change conventions (smoke run, test-map showcase, GL-free modules): `context/changes/light-shadows-fix/plan.md`

## Implementation Addenda

Decisions made during implementation that take precedence over the phase text above.

- **Dash trail (Phase 1, e756aad):** a new shader effect 6 (`dashTrail`) replaces the Bishop's teleport blur (effect 1), which smeared the whole body. The trail is a sharp sprite over a fading 12-copy streak of about 36 px at opacity 0.4. It is depth-ordered: under the body when the streak lies north of the hero, over it when it lies south. The dash is 10.5 px/frame for 0.18 s.
- **All testing is manual (user decision, during Phase 2):** the user runs every check, including the `PITS_SMOKE` runs; Claude does not run the game. The `PITS_SMOKE_AUTOPLAY` scripted player was removed (`utilities/autoplay.py`, its hook in `main.py`, the aim override in `util.py`, and the dash, hit, pull, slam, stun and lava counters). The autoplay rows in Progress (1.4, 2.4, 3.2, 4.2) are marked dropped.
- **Light knockback doesn't interrupt attacks (Phase 2):** only heavy launches cancel an attack in progress. Light pushes only suspend AI decisions for their 0.12 s, so the existing pain-interrupt balance is unchanged.
- **Knockback constants** (`LIGHT_KNOCKBACK_PX`, `HEAVY_KNOCKBACK_PX`, `SLAM_DAMAGE`) live in `utilities/constants.py`, because both `monster.py` and `collision_manager.py` use them. The per-monster dicts stay in `monster.py`.
- **Bodies fly (Phase 2):** a hit that kills or overkills still knocks the monster back. The body slides during its death animation and can slam into walls and monsters or fall into lava. A Necrolight ball (16 damage) overkills an Ettin outright, so this is what makes Necrolight launches visible. Corpses that have finished dying don't move.
- **Lava sink, as tuned in play (Phase 2), replacing the cut line rising from the feet in §7:**
  1. On touching a lava tile's collider, the body slides onto the nearest interior lava tile ahead of it (all 8 neighbours lava, within 3 tiles). The slide takes at least 0.25 s plus distance ÷ 500 px/s.
  2. During that slide it falls 40 px into the lava with gravity-like acceleration, landing as the slide ends.
  3. Then it burns and melts over 1.2 s, going under a fixed lava surface at its feet line: a rippling surface line, a hot rim, a glow climbing the body, and a splash light that flares after the landing.
  
  It uses shader effect 5 with `effect_params = (depth below the surface, feet pivot, melt 0..1, 5)`.
- **Combo without mirroring (Phase 4):** hit 2 is a normal swing at 1.25× speed. The mirrored sprite didn't work in play and was removed, so the sprite and shadow always use the normal pose (Progress 4.8 dropped). The finisher and the dash-attack use the dash-trail streak (effect 6), not the directional blur.
- **Balance found in play (Phase 4):**
  - Ettin HP 10 → 24, so a full combo plus a slam leaves it standing.
  - A projectile's splash skips the monster it hit directly, so a Necrolight ball does 16, not 16 + 8.
  - Hero and Ettin melee range +30% (hero 75×42, Ettin 65×35), so hit 2 and the finisher still reach an Ettin that hit 1 pushed back.
- **Dash vs monsters (Phase 4, reverses Phase 1):** a dash stops when it hits a monster, which gives a clear moment to press attack for the lunge. Projectiles still pass through while you're invulnerable.
- **Dash momentum (Phase 4):** a dash that runs its full length with movement keys held flows into full walking speed (`dash_ended_freely`). A dash stopped by a wall or monster, or followed by a dash-attack, ends in a stop.
- **Weapon-swap follow-up (Phase 4):** the new `Item.make_ready()` skips the cooldown and refills the shot count. Setting "ready" alone would never fire a weapon that was still on cooldown.
- **Small extras (Phases 2–3):** a heavy launch into an impassable item (e.g. a pedestal) slams like a wall. The Bishop's missile attack speed went from 3 to 4, alongside the Ettin mace's 6 → 9.
- **Testing Strategy superseded:** the `PITS_SMOKE_AUTOPLAY` integration test it describes was removed (see "All testing is manual" above). The plain `PITS_SMOKE` run and manual play are the verification.
- **Implementation review fixes (reviews/impl-review.md):**
  - Monsters sinking in lava can't be hit and don't collide.
  - Swap follow-ups are refused during a ranged attack and limited to one per combo window or per new stun.
  - Pain stops a monster immediately, even mid-path.
  - Plain weapon switches are blocked mid-dash.
  - A resurrect clears a cut-short swing; dash and lunge movement only apply while the hero can move.
  - The squash and seconds-per-frame constants have one source each.
  - The lava landing only uses lava connected to the touched tile.
- **Test map (Phase 2):** four more lava pits (rows 17–19/cols 54–58, 26–28/50–53, 28–30/36–39, 33–35/8–11), each with three Ettins on its banks.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Feel — dash, i-frames, hit feedback, test map

#### Automated

- [x] 1.1 Smoke run passes on the updated test map — e756aad
- [x] 1.2 Normal launch reaches the menu with no traceback — e756aad
- [x] 1.3 Feedback module is GL-free — e756aad
- [x] 1.4 Autoplay smoke exercises dash and hits — e756aad (autoplay later dropped, see addenda)

#### Manual

- [x] 1.5 SHIFT dash with blur trail, wall stop and cooldown — e756aad
- [x] 1.6 Dash passes through projectiles and monsters without damage — e756aad
- [x] 1.7 Every hit flashes, hit-stops and shakes; HUD and aim unaffected — e756aad
- [x] 1.8 Hero flashes when hit — e756aad
- [x] 1.9 Test map has the gauntlet and a correct lava pool — e756aad
- [x] 1.10 Boss entry cutscene unaffected — e756aad

### Phase 2: Physics — knockback, slams, stun, lava, pull, robustness

#### Automated

- [x] 2.1 Smoke run passes — afa9b95
- [x] 2.2 Update loops iterate over snapshots — afa9b95
- [x] 2.3 Empty-path and empty-choice guards exist — afa9b95
- [x] 2.4 Autoplay smoke exercises physics — dropped (manual testing only, see addenda)

#### Manual

- [x] 2.5 Light hits nudge, Necrolight launches — afa9b95
- [x] 2.6 Wall slam damages and stuns for about 1 s — afa9b95
- [x] 2.7 Monster-into-monster slam damages and stuns both — afa9b95
- [x] 2.8 Lava sink kills with a glowing cut line and no corpse — afa9b95
- [x] 2.9 No stun-lock from normal hits against a wall — afa9b95
- [x] 2.10 Right-mouse pull works with cooldown — afa9b95
- [x] 2.11 Lich resists knockback, stun and lava — afa9b95
- [x] 2.12 Knocked-back monsters resume AI without freezes or crashes — afa9b95
- [x] 2.13 Mass kills and summons cause no skipped updates or errors — afa9b95

### Phase 3: Enemies — telegraphs, recovery, pain stagger

#### Automated

- [x] 3.1 Smoke run passes — 2a05056
- [x] 3.2 Autoplay smoke exercises wind-ups and recovery — dropped (manual testing only, see addenda)

#### Manual

- [x] 3.3 Ettin raised-club hold, then a fast, dodgeable swing — 2a05056
- [x] 3.4 Bishop green hand glow before volleys — 2a05056
- [x] 3.5 Recovery window: open, interruptible, bonus damage — 2a05056
- [x] 3.6 Monsters briefly stop when hurt — 2a05056
- [x] 3.7 Lich fight fair and cutscene intact — 2a05056
- [x] 3.8 Gauntlet plays as dodge-then-punish — 2a05056

### Phase 4: Combos — sword chain, dash-attack, swap follow-ups

#### Automated

- [x] 4.1 Smoke run passes — c9ed12c
- [x] 4.2 Autoplay smoke exercises combos — dropped (manual testing only, see addenda)

#### Manual

- [x] 4.3 Hold auto-swings; timed presses give hit 1, mirrored hit 2, heavy finisher (hit 2 not mirrored, see addenda) — c9ed12c
- [x] 4.4 Finisher triggers slams and lava sinks — c9ed12c
- [x] 4.5 Dash-attack lunge launches and chains — c9ed12c
- [x] 4.6 Swap follow-up fires immediately with stun bonus — c9ed12c
- [x] 4.7 Chain resets on damage and switch; no stuck states after resurrect — c9ed12c
- [x] 4.8 Mirrored hit shadow mirrors with the sprite; ovals unaffected — dropped (mirroring removed, see addenda)
