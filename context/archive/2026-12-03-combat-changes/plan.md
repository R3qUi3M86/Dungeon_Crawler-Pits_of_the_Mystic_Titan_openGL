# Combat Changes — Weapon Alt Attacks (RMB) Implementation Plan

## Overview

Right mouse becomes a per-weapon **alternative attack**:
- **Sword:** the dash. It moves off SHIFT, and the dash-attack lunge is kept.
- **Emerald crossbow:** a charged piercing shot. The crossbow's base fire rate also goes up about 4x.
- **Necrolight:** a short-range energy ball that turns into a **black hole**. For about 4 s it pulls monsters from most of the screen into its core, then it collapses in a heavy burst.

The weapon-independent Pull (the old RMB) and the SHIFT binding are removed. The goal is three distinct weapon identities whose alts combo with each other: the black hole clumps monsters, then a pierce shot hits the line or a sword dash-attack hits the clump.

## Current State Analysis

### Input
- RMB → `pull()` (`main.py:192`, `main.py:226`) → `Hero.pull` (`player.py:525`). It is a cone yank with a 3 s cooldown (`PULL_*` constants at `player.py:47-51`). The cooldown is ticked in `update_dash` (`player.py:501`) and reset in `reset_dash` (`player.py:668`).
- SHIFT → `dash()` (`main.py:196`, `main.py:242`). The dash works with any weapon. `can_dash` blocks it only while a ranged attack is in progress (`player.py:468`).

### Dash-attack
`can_dash_attack` (`player.py:597`) already requires a melee weapon. LMB during a dash, or within 0.15 s after one, lunges. Since the dash becomes sword-only, this combo stays intact.

### Ranged fire
- `character_ranged_attack_animation` (`player.py:438`) fires when the attack index reaches 1. It then runs the index 1→2 at `0.02 * attack_speed` per frame. After that the weapon goes on cooldown and 1 ammo is spent.
- **Crossbow:** `attack_speed` 3 (≈0.28 s) plus a `WEAPON_ATTACK_COOLDOWN_DICT` of 1.2 s, so about 1.5 s per shot. Damage is 2 + modifier 1 (`item.py:17-22`).
- **Ammo pickups:** weapon 3, small 5, large 10 (`item.py:268`). Per the user's decision these stay unchanged: the crossbow is a burst weapon.

### Projectiles (`entities/projectiles/projectile.py`)
- Every projectile stops on its first character or item hit. `collision_manager.projectile_vs_entity_collision` (`collision_manager.py:134`) sets `has_impacted`, applies damage and knockback, and the projectile then disintegrates.
- There is no travel-distance tracking.
- Textures are looked up by `projectile_tex_seq.index(self.NAME)` (`get_projectile_tex_index_start`), so a new projectile name needs a texture alias.
- Projectiles despawn once they leave the tile window around the hero (`leaving_far_proximity_matrix_margin`).

### Monster motion
- Knockback has its own vector and timer, applied through `update_position_and_detect_collisions`, so walls and slams work (`monster.py:852-880`). It is dispatched from `Monster.update` (`monster.py:244-260`): sinking → knockback → normal AI.
- Resistance comes from `KNOCKBACK_RESISTANCE_DICT` (Lich 0.15). `is_summoned` and `is_sinking` monsters are skipped.

### Shader
`effect_params[3]` is the effect id in `fragment_src1`. Ids 1–6 are taken (1 blur, 2 silhouette, 3 oval, 4 eye light, 5 lava sink, 6 dash trail), so the black hole uses **7**.

### HUD
The HUD has no cooldown or alt display. Per the user's decision none is added.

## Desired End State

- **Sword:**
  - RMB dashes (WSAD direction, or towards the mouse when standing still), with i-frames and the trail as today.
  - LMB during or just after the dash still lunges.
  - SHIFT does nothing.
- **Crossbow:**
  - Holding LMB fires about every 0.35 s.
  - Holding RMB with ≥3 bolts charges: the hero glows green with a growing light. After about 0.6 s the charge is full.
  - Releasing a full charge fires a large heavy bolt for 3 bolts. It passes through every monster in its line, damaging and heavily knocking back each (so slams and stuns work), and is stopped by walls.
  - Releasing early cancels the charge at no cost.
- **Necrolight:**
  - RMB with ≥3 ammo and no black hole active fires a ball for 3 ammo.
  - The ball opens into a black hole on hitting a monster, wall or item, or after about 300 ground px of travel.
  - For 4 s every living monster within about 550 ground px is pulled towards the core. Walls stop them, and normal monsters can't attack while held.
  - The Lich only drifts (pull × 0.15) and keeps fighting. The hero is unaffected.
  - The hole then collapses: a heavy AoE hit (necro damage) flings everything in the core outwards, into walls or lava.
  - The visual is a dark swirling disc (shader effect 7) with a pulsing purple light.
- When an alt can't be used, RMB silently does nothing.

### Key Discoveries:
- `can_dash_attack` already checks `MELEE_WEAPONS` (`player.py:598`). The dash being sword-only adds no new combo edge cases.
- `projectile_vs_entity_collision` is called from the projectile's own sub-step loop and from hero and monster movement (comment at `collision_manager.py:136`). Pierce must therefore be idempotent per monster: a hit-set, not a flag.
- `apply_knockback` cancels the AI path and interrupts heavy attacks (`monster.py:869-875`). The black-hole hold needs its own state so the hold is continuous rather than re-applying knockback every frame.
- `Projectile.update` despawns once outside the tile window. A black hole whose ball flies far from a fleeing hero could be removed early, but with a ≈300 px cap it stays in range.

## What We're NOT Doing

- **No new sprites or sounds.** The black hole reuses the necro ball texture with a shader swirl. The piercing bolt reuses the bolt texture, scaled. Sounds reuse existing ranged and impact sounds.
- **No HUD indicator** for alt readiness, charge or cooldown.
- **No ammo rebalance:** bolt and necro pickup amounts stay as they are, per the user's decision.
- **No dodge for ranged weapons**, and SHIFT is left unbound.
- **No Pull:** it is removed entirely, with no replacement binding.
- The black hole does **not** affect the hero, projectiles or items.
- Monsters hidden behind walls get no line-of-sight check. They are simply pinned against the wall by collision.
- No change to the boss fight beyond the Lich's resistance scaling.

## Implementation Approach

1. A single RMB dispatcher in `main.py` routes to the alt of the hero's `selected_weapon`:
   - a fresh press → sword dash, or Necrolight black-hole shot;
   - a hold or release → crossbow charge.
2. Alt state (charge timer, active black hole) lives on `Hero`, next to the dash and combo state.
3. The new projectiles are new names in the existing per-name dicts (`PROJECTILE_*_DICT`), with behaviour flags rather than subclasses, matching the codebase style.
4. The black-hole pull is a monster state that mirrors knockback (vector applied through the collision sub-step), dispatched in `Monster.update` between the sinking and knockback branches.

## Critical Implementation Details

- **Ordering:** an RMB press must be handled in the same frame as the weapon check. Switching weapon while charging cancels the charge (in `switch_weapon` and `follow_up_with`). Death cancels it too (`reset_dash` path).
- **Ammo bookkeeping:** alts must not go through `character_ranged_attack_animation`'s per-shot ammo decrement. Spend the 3 ammo directly when the alt fires. Do not touch `is_ready_to_use`, so LMB fire isn't blocked by an alt.
- **Infinite-ammo trap (review F1):** an LMB shot launches at attack index 1 but takes its ammo only at index 2. `-1` means infinite ammo. An alt that spends ammo mid-animation could therefore make the end-of-animation decrement land on `-1`. Two guards prevent this:
  - both alts refuse while `is_attacking and selected_weapon in RANGED_WEAPONS`;
  - the ranged decrement is clamped to `max(ammo - 1, 0)` (Phase 1).
- **Texture alias:** new projectile names (`PIERCING_BOLT`, `BLACK_HOLE_BALL`) must resolve to the texture start of `CROSSBOW_BOLT` and `NECRO_BALL` in `get_projectile_tex_index_start`, or `projectile_tex_seq.index` raises.
- **One hole at a time:** "active" means the hero's stored reference is not `is_destroyed` and is still in the entity manager's projectile list. A level transition or a despawn then frees the slot without explicit reset code.

## Phase 1: RMB Remap, Remove SHIFT/Pull, Crossbow Fire Rate

### Overview
Move the dash under RMB for the sword, delete Pull and the SHIFT binding, and speed up the crossbow. The ranged alts are no-ops until Phases 2–3.

### Changes Required:

#### 1. Input
**File**: `main.py`
**Intent**:
- Replace `pull()` and the SHIFT branch with an `alt_attack()` dispatcher on the RMB `MOUSEBUTTONDOWN` event (same guards as today: `mouse_input_pause`, `game_won`, level transition, cutscene).
- Sword → `dash()`. Crossbow and Necrolight → hooks filled in later phases.
- `get_dash_direction` stays as it is.
**Contract**:
- `alt_attack()` is the single entry point for RMB presses, branching on `entity_manager.hero.selected_weapon`.
- `get_aim_ground_direction` stays: the black hole aims with it.
- The `K_LSHIFT`/`K_RSHIFT` branch is removed.

#### 2. Hero
**File**: `entities/characters/player.py`
**Intent**:
- Delete `pull()`, the `PULL_*` constants and `pull_cooldown_timer` (init, tick, reset).
- Make `can_dash` require the sword selected.
- Update the dash header comment (SHIFT → RMB with the sword).
- In `character_ranged_attack_animation`, clamp the end-of-animation ammo decrement so it can never reach `-1`, the infinite-ammo marker (review F1).
**Contract**:
- `can_dash()` additionally requires `self.selected_weapon in MELEE_WEAPONS`.
- Ranged decrement: `self.ammo[weapon.NAME] = max(self.ammo[weapon.NAME] - 1, 0)`, inside the existing `!= -1` guard.
- No other API changes.

#### 3. Crossbow speed
**File**: `entities/items/item.py`
**Intent**: Bring a crossbow shot to about 0.35 s in total.
**Contract**:
- `WEAPON_ATTACK_SPEED_DICT[EMERALD_CROSSBOW]` 3 → 6 (≈0.14 s animation).
- `WEAPON_ATTACK_COOLDOWN_DICT[EMERALD_CROSSBOW]` 1.2 → 0.2.
- Damage and ammo unchanged.

#### 4. Docs
**File**: `AGENTS.md`
**Intent**: The gameplay controls line mentions RMB = weapon alt attack (sword dash, crossbow charged pierce, necrolight black hole).
**Contract**: Gameplay paragraph only.

### Success Criteria:

#### Automated Verification:
- Changed files compile: `./venv/Scripts/python.exe -m py_compile main.py entities/characters/player.py entities/items/item.py`
- No remaining references to Pull: `grep -rn "PULL_\|pull_cooldown\|def pull(\|hero.pull(" --include=*.py .` (outside venv) returns nothing.

#### Manual Verification:
- With the sword, RMB dashes (WSAD direction, mouse direction when idle), with i-frames and the trail. LMB during or just after the dash lunges.
- SHIFT does nothing with any weapon. RMB with the crossbow or Necrolight does nothing yet.
- Holding LMB with the crossbow fires about 3 bolts per second, and an Ettin drops noticeably faster than before.
- Swap follow-ups and the sword combo still work. Resurrecting (P) leaves no stuck dash state.

**Implementation Note**: After this phase, pause for the user's manual play test before Phase 2.

---

## Phase 2: Crossbow Charged Piercing Shot

### Overview
Hold RMB to charge, release to fire a heavy bolt that passes through monsters.

### Changes Required:

#### 1. Charge input
**File**: `main.py`
**Intent**:
- RMB press with the crossbow → `hero.start_charge()`.
- The release is detected only by polling `pygame.mouse.get_pressed()[2]` in `get_player_mouse_input`, with an `rmb_was_down` edge mirroring `lmb_was_down` (review F6): held→released calls `hero.release_charge()`. No `MOUSEBUTTONUP` handler; polling also covers a release during the menu.
**Contract**:
- `start_charge()` fails silently when: fewer than 3 bolts, not living, already attacking with the crossbow, or during a cutscene or level transition.
- `release_charge()` fires only when `charge_timer >= CHARGE_TIME` and no ranged attack is in progress (review F1); otherwise it cancels at no cost.

#### 2. Hero charge state
**File**: `entities/characters/player.py`
**Intent**:
- `is_charging` and `charge_timer` are ticked in `update`. While charging:
  - LMB fire is blocked;
  - walking is allowed;
  - the green charge glow grows on the hero sprite only: `hero.color[1]` = charge fraction (0..1), read by the shader (see §5). The lantern light is **not** touched: it lights the whole scene and casts the shadows (review F2).
- On a full release: spend 3 bolts and launch a `PIERCING_BOLT` through `combat_manager`.
- Cancel on weapon switch, follow-up swap or resurrect. The charge tick also cancels when `not self.is_living`, because `take_damage` never calls `reset_dash` (review F7).
**Contract**:
- New constants: `CHARGE_TIME = 0.6`, `PIERCE_SHOT_COST = 3`.
- New methods: `start_charge()`, `release_charge()`, `cancel_charge()`.
- `hero.color[1]` is reset to 0 on cancel or fire.

#### 3. Launch helper
**File**: `utilities/combat_manager.py`
**Intent**: Launch a named projectile aimed at the cursor, without the weapon→projectile mapping.
**Contract**: `launch_alt_projectile(projectile_name, weapon, damage_mult)` returns the projectile. It wakes sleeping monsters and plays the weapon's ranged sound. The black hole reuses it.

#### 4. Piercing projectile
**Files**: `utilities/constants.py`, `entities/projectiles/projectile.py`, `utilities/collision_manager.py`
**Intent**:
- `PIERCING_BOLT` is a new projectile name:
  - bolt texture via the alias, `scale_vector` about 1.6× the bolt;
  - speed 16, heavy, larger size, a brighter green light.
- `projectile_vs_entity_collision`: when the projectile pierces, each living monster is hit once:
  - damage plus heavy knockback along the flight direction;
  - the stun bonus still applies;
  - the monster is added to `projectile.pierced`;
  - `has_impacted` is not set.
- Items and walls still stop the bolt.
**Contract**:
- New dict `PROJECTILE_PIERCE_DICT = {PIERCING_BOLT: True}` and a `self.pierced` set on `Projectile`.
- Damage = `(weapon.damage + ranged_damage_modifier) * 3` (= 9).
- Entries are added to every per-name dict that `Projectile.__init__`, `set_image` and the light code index.

#### 5. Charge glow in the shader
**File**: `utilities/shader.py`
**Intent**: Characters get a green tint channel next to the white hit flash (review F2).
**Contract**:
- `vertex_src1` passes `v_charge = (a_object_type == 1) ? a_color.g : 0.0` (same pattern as `v_flash`, `shader.py:91`).
- `fragment_src1`, after the flash mix (`shader.py:365`), does `out_color.rgb = mix(out_color.rgb, BOLT_GREEN, v_charge * ~0.6)`. It is unaffected by darkness, like the flash.
- Note for `hit-flash-variants`: `a_color.g` is now taken by the charge glow.

### Success Criteria:

#### Automated Verification:
- Changed files compile: `./venv/Scripts/python.exe -m py_compile main.py entities/characters/player.py entities/projectiles/projectile.py utilities/collision_manager.py utilities/combat_manager.py utilities/constants.py utilities/shader.py`

#### Manual Verification:
- Holding RMB with ≥3 bolts makes the hero glow green, more and more. Releasing after about 0.6 s fires a big bolt and spends exactly 3 bolts.
- Releasing early, or with fewer than 3 bolts, fires nothing and spends nothing.
- The bolt passes through a line of 2–3 Ettins, hurting and launching each (slams and stuns when one is knocked into a wall). It stops at a wall or vase.
- Switching weapon (1/3) mid-charge cancels it, and the glow disappears.
- LMB rapid fire still works after a charged shot.

**Implementation Note**: Pause for the user's play test before Phase 3.

---

## Phase 3: Necrolight Black Hole

### Overview
RMB fires a short-range ball that becomes a 4 s pulling black hole, then collapses in a burst.

### Changes Required:

#### 1. Fire
**Files**: `main.py`, `entities/characters/player.py`
**Intent**: RMB with the Necrolight → `hero.fire_black_hole()`.
**Contract**:
- It fails silently if ammo < 3, a ranged attack is in progress (`is_attacking`, review F1), or a hole is active (the stored `self.black_hole` reference is alive: not destroyed and still in `entity_manager`'s projectile list).
- On success it spends 3 ammo, launches `BLACK_HOLE_BALL` via `launch_alt_projectile`, and stores the reference.
- The normal Necrolight cooldown and LMB fire are unaffected.

#### 2. Black hole projectile
**Files**: `utilities/constants.py`, `entities/projectiles/projectile.py`
**Intent**:
- `BLACK_HOLE_BALL` flies like a necro ball (necro texture alias, speed 8) and tracks the distance it has travelled.
- It opens on a monster, wall or item impact, or at `BLACK_HOLE_MAX_TRAVEL ≈ 300` ground px. When it opens:
  - it stops;
  - it enters an `is_black_hole` state for `BLACK_HOLE_DURATION = 4` s (does not disintegrate);
  - it grows its scale to about 2.5×;
  - it switches its shader effect to 7, with the phase and strength in `effect_params`;
  - its light changes to a pulsing purple at 300 px.
- The impact itself deals the normal necro hit damage to a monster it hits directly, with no knockback.
- Hook points (review F3), driven by a new per-name flag `PROJECTILE_BLACK_HOLE_DICT = {BLACK_HOLE_BALL: True}`:
  - In `collision_manager.projectile_vs_entity_collision`, skip the `apply_knockback` call when the flag is set. Damage and `direct_hit_target` stay.
  - In `Projectile.update`, check `has_impacted and` the flag **before** the existing `has_impacted` branch (damage ticks → disintegration) and enter the hole state there. While in the hole state, `update` runs only the hole logic: no travel loop, no tick countdown.
  - Reaching `BLACK_HOLE_MAX_TRAVEL` sets `has_impacted = True`, so wall, monster, item and travel-cap all take the same path.
- Each frame in the hole state it calls `apply_black_hole_pull(self)` on every living, non-summoned, non-sinking monster in `entity_manager.far_proximity_character_list` within `BLACK_HOLE_RADIUS ≈ 550` ground px (ground ellipse, y / `GROUND_SQUASH`).
- At the end it collapses, then plays the usual disintegration (with the impact flash scaled up via `PROJECTILE_IMPACT_LIGHT_DICT`). The collapse:
  - deals `damage` to every monster within `BLACK_HOLE_CORE ≈ 110` ground px;
  - applies heavy knockback outwards, so slams, stuns and lava sinks happen. A monster less than about 1 px from the core gets a random unit direction instead, because `apply_knockback` ignores zero-length directions (`monster.py:862`, review F5);
  - destroys destructible items in the core;
  - releases every held monster;
  - plays the necro impact sound.
- The hero is never affected.
**Contract**:
- New per-name entries are added to every `PROJECTILE_*_DICT` it indexes.
- New constants: `BLACK_HOLE_MAX_TRAVEL`, `BLACK_HOLE_DURATION`, `BLACK_HOLE_RADIUS`, `BLACK_HOLE_CORE`, `BLACK_HOLE_PULL_SPEED` (≈5 px/frame at the edge, easing down near the core so monsters settle rather than jitter).
- The despawn check `leaving_far_proximity_matrix_margin` stays. A hole that leaves the window simply vanishes (with its ≈300 px cap this happens only if the hero runs far away).

#### 3. Monster held state
**File**: `entities/characters/monster.py`
**Intent**:
- Add `bh_pull_vector` and `bh_held_timer`.
- `apply_black_hole_pull(hole)` does the following:
  - sets a vector towards the hole, scaled by `KNOCKBACK_RESISTANCE_DICT`;
  - refreshes a short hold timer of about 0.1 s, so the hold ends on its own when the hole is gone;
  - for stunnable monsters, cancels a running attack or wind-up and resets the AI path, like a heavy knockback.
- In `Monster.update`, a new branch after sinking and knockback (knockback wins, so the collapse burst launches them) runs:
  - for normal monsters: move by `bh_pull_vector` through `update_position_and_detect_collisions` and skip `update_decisions`;
  - for the Lich (not stunnable): apply the scaled drift as its **own movement step**, then fall through to the normal AI branch (`update_position_and_detect_collisions` + `update_decisions`), so it keeps fighting. The step mirrors `update_knockback`: set `speed_vector` to the drift, move with collisions, reset `speed_vector`. Folding the drift into the AI's `speed_vector` would be overwritten or would double its speed (review F4).
- Walls stop pulled monsters through the normal collision.
- Lava: pulled walkers do **not** sink (pull is not heavy). Only the collapse's heavy knockback can sink them.
**Contract**: `apply_black_hole_pull(hole)` and `is_held_by_black_hole()`. `end_knockback` and `reset` paths clear the hold state.

#### 4. Shader effect 7
**File**: `utilities/shader.py`
**Intent**:
- In `fragment_src1`, effect 7 draws a procedural disc in quad uv:
  - a black core;
  - a rotating spiral of the necro texture's red/purple tint around it (`time` uniform drives the rotation);
  - soft edge alpha;
  - `effect_params.x` = strength (grow-in and collapse), `.y` = phase.
- The disc is unlit, like the shadow ovals, so the core stays black inside its own light.
**Contract**: Effect id 7 is documented in a comment next to the dash trail. Attribute layout unchanged.

### Success Criteria:

#### Automated Verification:
- Changed files compile: `./venv/Scripts/python.exe -m py_compile main.py entities/characters/player.py entities/characters/monster.py entities/projectiles/projectile.py utilities/collision_manager.py utilities/combat_manager.py utilities/constants.py utilities/shader.py`

#### Manual Verification:
- With ≥3 necro ammo, RMB fires a ball that opens at about 300 px, or earlier on a monster or wall, and spends exactly 3 ammo. A second RMB while the hole is active does nothing. With fewer than 3 ammo, RMB does nothing.
- Monsters across most of the screen slide into the core over 4 s. They don't attack while held, stop at walls rather than passing through, and don't jitter at the centre.
- The collapse damages and flings the clump: wall slams stun, and a walker launched into lava (test map pool) sinks.
- The Lich (level 4) only drifts slightly and keeps casting. Summoned adds still get pulled once summoned (not while still `is_summoned`).
- The hero walks through the hole freely. Combo: hole → crossbow pierce through the clump, or → sword dash-attack into the clump.
- The swirl reads as a dark vortex and the light pulses. There are no shader compile errors.
- Changing level or dying with a hole active leaves no stuck state, and the next hole can be fired.

**Implementation Note**: Final play test by the user. Then `/10x-impl-review`.

---

## Testing Strategy

There is no test suite. Per project memory, the user does all play testing; the agent only runs `py_compile` and never launches the game or smoke runs.

### Manual Testing Steps:
1. On `test_map` (gauntlet and lava pool), cycle the weapons with 1/2/3 and press RMB with each, with and without enough ammo.
2. Crossbow: hold LMB for rapid fire, then charge and fire through an Ettin line next to a wall.
3. Necrolight: open a hole in the middle of the gauntlet, watch the pull and the collapse into the lava pool, then follow up with a crossbow pierce and a sword dash-attack.
4. Edge cases: switch weapon mid-charge, die mid-charge or with a hole active, resurrect (P), move to the next level with a hole active.

## Performance Considerations

The black hole loops over `far_proximity_character_list` (tens of monsters) once per frame for 4 s. That is negligible next to the existing per-frame monster updates. Pierce adds a set lookup per collision check.

## References

- Prior change (dash, knockback, combo, pull): `context/archive/2026-12-03-combat-feel/plan.md`
- Knockback pattern: `entities/characters/monster.py:852`
- Projectile collision: `utilities/collision_manager.py:134`
- Ranged fire and ammo: `entities/characters/player.py:438`
- Shader effect dispatch: `utilities/shader.py:282`

## Implementation Addendum (play-test changes)

These changes came out of the user's play tests and supersede the phase text above where they differ. The commits are the record; the Progress titles stay as written.

- **Piercing bolt (Phase 2):**
  - speed 26 (twice a normal bolt) instead of 16;
  - each monster it passes through gets the bolt's own impact (disintegration animation, flash and impact sound, via `Projectile.spawn_pierce_impact`);
  - breakable items (vases) shatter, with an impact, and the bolt flies on. Solid decor and walls still stop it.
- **Black hole (Phase 3):**
  - **Costs** 3 necro ammo (it was briefly 6 during tuning).
  - **Pulled monsters keep their full AI:** they walk, wind up, attack and cast. The pull is an extra movement step before their own (the monster's `speed_vector` is kept), resistance-scaled, and the same for the Lich. There is no held pain pose.
  - **The hole deals no damage of its own.** A direct hit only opens it, with no damage or push.
  - **Feeding:** normal necrolight shots that fly within `max(core × factor, 90 px)` are absorbed (`absorb_necro_shots`), up to 6.
  - **Each absorbed shot raises the size factor** from 0.25 (unfed) by 0.25, so 3 shots = 1.0, the original numbers, and the cap is 1.75. The factor scales the visual size, the pull radius and speed, the collapse core and the light. Growth eases in at 3 factor/s.
  - **Collapse:** deals the summed damage of the absorbed shots, with a heavy launch of `HEAVY_KNOCKBACK_PX × 1.5 × feeds / 3`. Unfed, it only lets go: no damage, no launch, no item breaks.
- **Shader effect 7:**
  - a procedural accretion disc (`blackHole()` in `fragment_src1`): event horizon, turbulent gas with differential rotation, a flickering photon ring, infalling sparks and a halo;
  - params: `.x` strength, `.y` the hole's age in s, `.z` energy (size factor × (1 + absorb flare)). The age, not the global `time`, drives the twist, so the gas doesn't wind into stripes over a long session.
- **Sounds (supersedes "No new sounds"):** all from the repo's unused `sounds/heretic/` pack, with no new files:
  - open `TELEPT` (boosted ×3);
  - hum `WIND`, played twice and faded on collapse or despawn (boosted ×6);
  - swallow `LOBPOW` (×3);
  - collapse `SORDEXP`, or the normal necro hit when unfed.

  `sound_player.load_boosted_sound` amplifies quiet recordings in memory with soft limiting, because `Sound.set_volume` tops out at 1.0.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: RMB Remap, Remove SHIFT/Pull, Crossbow Fire Rate

#### Automated

- [x] 1.1 Changed files compile — 40fee5e
- [x] 1.2 No remaining references to Pull — 40fee5e

#### Manual

- [x] 1.3 Sword RMB dashes with i-frames/trail; LMB after dash lunges — 40fee5e
- [x] 1.4 SHIFT does nothing; RMB with crossbow/necrolight does nothing yet — 40fee5e
- [x] 1.5 Crossbow fires ~3 bolts/s while holding LMB — 40fee5e
- [x] 1.6 Swap follow-ups, combo and resurrect still work — 40fee5e

### Phase 2: Crossbow Charged Piercing Shot

#### Automated

- [x] 2.1 Changed files compile — 1c18c4f

#### Manual

- [x] 2.2 Charge glow; full release fires big bolt and spends 3 bolts — 1c18c4f
- [x] 2.3 Early release / <3 bolts fires nothing, spends nothing — 1c18c4f
- [x] 2.4 Bolt pierces an Ettin line with heavy knockback; walls/vases stop it — 1c18c4f
- [x] 2.5 Weapon switch mid-charge cancels it — 1c18c4f
- [x] 2.6 LMB rapid fire works after a charged shot — 1c18c4f

### Phase 3: Necrolight Black Hole

#### Automated

- [x] 3.1 Changed files compile — bdb598b

#### Manual

- [x] 3.2 Ball opens at cap or on impact; costs 3; one hole at a time; <3 ammo does nothing — bdb598b
- [x] 3.3 Monsters pulled over 4 s, can't attack, stop at walls, no jitter — bdb598b
- [x] 3.4 Collapse damages and flings; slams stun; lava sinks — bdb598b
- [x] 3.5 Lich only drifts and keeps fighting; summoned adds handled — bdb598b
- [x] 3.6 Hero unaffected; hole → pierce / dash-attack combos work — bdb598b
- [x] 3.7 Swirl visual and pulsing light read well; no shader errors — bdb598b
- [x] 3.8 Level change / death with an active hole leaves no stuck state — bdb598b
