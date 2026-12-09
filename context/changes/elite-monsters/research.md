---
date: 2026-12-09T18:27:18+01:00
researcher: Claude (Opus 5.5)
git_commit: c055861402015f3bfade32b715b079fb6faa84dc
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Elite monsters: tiers T1-T9 and unique abilities (not just stat buffs), for Ettin, Dark Bishop and the Iron Lich"
tags: [research, codebase, monster, monster_ai, ability, combat_manager, collision_manager, projectile, shader, instance_renderer, spawn_planner, run_state, elite-monsters]
status: complete
last_updated: 2026-12-09
last_updated_by: Claude (Opus 5.5)
---

# Research: Elite monsters with tiers T1–T9 and unique abilities

**Date**: 2026-12-09T18:27:18+01:00
**Researcher**: Claude (Opus 5.5)
**Git Commit**: c055861402015f3bfade32b715b079fb6faa84dc
**Branch**: main
**Repository**: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL

## Research Question

Which interesting abilities could elite monsters have, so that they get harder tier by tier (elite tiers T1–T9)? The abilities should be unique, not only stat buffs.

Scope agreed with the user:
- Research both tier models: stacked affixes and a fixed ladder.
- Visuals are unrestricted: new art is allowed, though reusing what exists is cheaper.
- The Iron Lich boss is included as well as Ettin and Dark Bishop.

## Summary

1. **Monster abilities are easy to add.** Any monster can fire any projectile (spike balls, red orbs, magic missiles) with one constructor call. `summon_new_monster` and `drop_item` can be called from anywhere. The hero already has a reusable `apply_knockback`, and `count_kill()` is the single moment where a monster dies, whatever the cause. Most of the ability ideas below are 20–80 lines each, built on existing pieces.

2. **Per-instance variation is the hard part. A small foundation refactor has to come first.**
   - **There is no `Monster` subclass.** Everything is keyed by `self.NAME`, so an elite must keep its base NAME and carry an `elite` field.
   - **Several stats are looked up by name at the moment they are used**, so a per-instance override is silently ignored. These are:
     - `KNOCKBACK_RESISTANCE_DICT`
     - `STUNNABLE_DICT`
     - `RECOVERY_DICT`
     - `ABILITIES_DICT` in `get_monster_ai`
     - the weapon `chainfire` reset
   - **Scale is shared.** `scale_vector` is one module-level list used by every monster.
   - **No colour channel is free for a tint.** `color.r` holds the flash strength, `.b` the flash tint and `.a` the alpha. `.g` is the crossbow-charge glow, which only the hero uses.
   - **`take_damage` has no source or direction parameter.**
   - **Ability effects compete for the single `shader_effect` slot.** The Bishop's blur already shares that list with the monster by reference.

   The roadmap's assumption that tint and scale are "already passed per instance" (`roadmap.md` S-05) is only half true.

3. **Visuals have room.** Every character instance carries six floats that are always zero (model slots 10, 11, 12, 14, 18, 22), enough for a tint RGB, the tier and an aura strength. The shader paths can be reused:
   - **Shield bubble:** the ward bubble (effect 8). It already batches N instances; it needs a colour.
   - **Coloured ground glow:** the shadow oval (effect 3), which is already tintable.
   - **Ground telegraph circle:** the thunder-wave maths (effect 9).
   - **Blink:** the blur (effect 1).
   - **Charge:** the dash trail (effect 6).
   - **Coloured aura and tell lights:** the per-monster `extra_lights`.

   The Heretic, Hexen and attack sound banks hold more than 200 unused SFX that fit (roars, shields, teleports, explosions).

4. **Tier model: a point budget is recommended.** It combines both models the user asked about.
   - **T*n* gives *n* points**, spent on affixes. Each affix costs 1–4 points and has ranks.
   - **The number of affixes grows with tier:** T1–T3 have 1 affix, T4–T6 have 2, and T7–T9 have 3, with a signature affix possible only at T7 or above.
   - **The stat bump is small** (HP ×1.4–3.0). The danger at each tier comes from the abilities, not the numbers.
   - **The fixed ladder becomes curated presets** on top of the same system: the named elites per tier listed below.
   - **Tiers are rolled from depth.** Floors 1–4 today reach T1–T6, which leaves T7–T9 for the deeper floors that S-07 adds and for the boss.

5. **The ability catalogue** below has 28 affixes in six families: Mobility, Assault, Defense, Pack, Death and Signature. Each entry lists how to fight it, its tell, the code hooks and the cost. Almost every affix is designed to counter one of the player's tools: dash, thunder stone, black hole, ward, invisibility, piercing bolt or slam. Elites therefore stress-test the builds from S-03 and S-04, which is the purpose of the roguelite milestone.

## Detailed Findings

### 1. How monsters work today

- **One class.** `Monster(tile_index, name, facing_direction)` (`entities/characters/monster.py:100-101`) covers the Ettin, the Dark Bishop and the Iron Lich. Per-type numbers are module dicts (`monster.py:31-81`).

  | Stat | Ettin | Dark Bishop | Iron Lich | Copied to the instance? |
  |---|---|---|---|---|
  | HP | 24 | 10 | 1666 | yes (`:203`) |
  | base_damage | 2 | 0 | 0 | yes (`:208`) |
  | speed | 2.4 | 1.5 | 1.8 | yes (`:225`); the hero's is 3.5 |
  | wind-up (s) | 0.6 | 0.55 | 0.45 | yes (`:244`) |
  | knockback resistance | 1.0 | 1.2 | 0.15 | **no**: read by name at `:923` and `:960` |
  | stunnable | yes | yes | no | **no**: read by name at `:986` |
  | recovery (s) | 0.6 | 0.6 | 0.6 | **no**: read by name at `:676` |
  | interrupt chance | 50% | 70% | 10% | yes (`:215`) |

  - Weapons are per-instance `Item` copies (`entities/items/item.py:19-24`). A monster's damage is `weapon.damage + base_damage`, so an Ettin hits for 3.
  - **Pitfall:** `chainfire` is reset from `WEAPON_CHAINFIRE_DICT[NAME]` on every cooldown (`item.py:451, :459`).
- **State is a set of flags, not a state machine.** `update_decisions()` (`monster.py:450`) checks, in order: stunned, recovering, then (while living) switch weapons, idle and wake, hero hidden → `wander`, attack if ready and in range, otherwise `use_ability_if_able` and walk.
- **An attack** has a wind-up in real seconds (`monster_ai.py:275`) and then the strike animation. At the hit frame (index 2) the weapon fires `chainfire` times, then the monster recovers.
- **Mixed timer units.** AI and ability timers advance `0.02·dt` per frame (1.0 ≈ 0.83 s). Weapon, wind-up, stun and knockback timers advance in real seconds. This matters for any "cooldown × tier" scaling.
- **Abilities** (`entities/characters/ability.py`):
  - `TELEPORT_BLUR` (Bishop) is a 0.42 s blurred dash at speed 7, not a teleport (`:69`).
  - `SUMMON_MONSTER` (Lich) spawns a random Ettin or Bishop nearby every 9 units (`:90`).
  - `FLYING` is passive: the monster crosses liquids and cannot sink in lava.
- **The Iron Lich has no phases.** It has 1666 HP and rotates three weapons:
  - spike ball: 5 damage plus 18 shards of 1 damage each, cooldown 3 s
  - whirlwind: 5 ticks of 1 damage that pull the hero, cooldown 4 s
  - red orb: 8 damage plus a splash of 4, cooldown 6 s; the splash also hurts monsters

  It also has the summon ability. Boss state is a single global, `entity_manager.boss`, and only one boss bar is supported (`gui/gui_boss_health.py`).
- **Death.** `take_damage` (`monster.py:809`) → `count_kill()` (`:849`). This fires exactly once for every cause of death: damage, a lava sink, or the auto-kill when the player wins. The `is_dead and not is_corpse` block (`:274-281`) fires after the death animation, but not for lava sinks. Only the Lich drops anything (the Lich Eye); monsters drop no gold.
- **Corpses stay in the lists as `Monster` objects**, so the dead are still in the world. This makes a necromancer affix possible. Overkilled Bishops are vaporised. The agent saw a possible bug at `:652` vs `:276` (an overkilled Bishop may never be removed); it was not verified.

### 2. Combat: what abilities can use

- **Hero → monster damage.** Every path ends in `Monster.take_damage(damage, with_feedback, heavy, stagger)`. It is called from:
  - sword melee (`combat_manager.py:31-34`); the hit direction is computed right there
  - projectiles (`collision_manager.py:145-176`); `projectile.travel_speed` and `NAME` are in scope
  - slam and slam blast (`monster.py:1001-1036`)
  - the thunder stone (`entity_manager.py:1191`)
  - black-hole bites and collapse (`projectile.py:494, :530`)
  - the AoE splash (`projectile.py:623`)

  The direction and the source are known at every call site, but none of them passes it on.
- **Monster → hero damage.** Everything goes through `Hero.take_damage(damage, from_monster=True)` (`player.py:850`). The ward absorbs anything with `from_monster=True` and uses one charge per hit. Nothing knocks the hero back except the black-hole collapse, although `Hero.apply_knockback(direction, distance, heavy)` (`player.py:760`) is ready to use. I-frames exist (`is_invulnerable` `:822`), but nothing sets them.
- **Projectiles** are one `Projectile` class driven by dicts (`projectile.py:22-74`). Spawning one from any code:
  `entity_manager.put_projectile_in_matrices_and_lists(Projectile(tile, pos, dmg, angle_deg, NAME, MONSTER))`.
  - All projectile art is in one texture array, so **any monster can fire any projectile**.
  - Movement is straight lines only, except the whirlwind's wobble and pull (`:652, :656`). There is no homing and no lifetime timer.
  - `repel(direction)` (`:641`) re-aims a projectile in flight; the thunder stone uses it. That is a ready base for an elite that reflects shots.
- **Missing on the hero side**: slow, DoT, poison, burn, stun. A slow belongs in the walking-speed formula (`main.py:167`). A DoT belongs in `Hero.update()` (`player.py:298`) and needs a "no feedback, does not eat a ward charge" flag on `take_damage`.
- **Counters an elite can hook into:**

  | Player tool | Hook |
  |---|---|
  | Black-hole pull | `apply_black_hole_pull` (`monster.py:955`) |
  | Knockback, slam and lava sink | `apply_knockback` (`:911`) |
  | Stun | `stun` (`:988`) |
  | Piercing bolt | `collision_manager.py:157-165` |
  | Dash | it ends on monster contact (`collision_manager.py:25`) |
  | Invisibility | `hero_is_hidden()` (`monster_ai.py:75`) and `drop_aggro` (`monster.py:728`) |
  | Ward | `player.py:888` |

### 3. Rendering: what elite visuals can use

- **Character instance** (`instance_renderer.py:302-307`): 31 floats. Free, always-zero slots are model[10], [11], [12], [14], [18] and [22]. Use those for elite data. Don't use `effect_params.w`, which collides with blur 1 and lava-sink 5. Don't key on `a_object_type == 1` either, because projectiles also upload as `TYPE_CHARACTER` (`:437`).
- **Tint.** There is none today. A new mix just after lighting (`shader.py` ~523-528), with RGB read from the free slots, gives tint and pulse. An outer **outline or rim glow** needs the neighbour alpha sampled *before* the `texel.a < 0.05` discard. The cloak's edge detection (`shader.py:536-541`) only finds the inner rim. The 256×256 quads have padding for this.
- **Scale.** Make `scale_vector` per instance. Scale `IMAGE_DISPLAY_CORRECTION` with it so the feet don't drift, and fix the lava sink, which uses `scale_vector[1]` (`monster.py:1113`). The silhouette pivot already reads `model[9]`. Textures use `GL_NEAREST`, so pick scales such as 1.25 or 1.5 and accept slightly uneven pixels.
- **Reusable effects:**
  - **Ward bubble, effect 8** (`shader.py:438-454`): a procedural ellipse whose colour is fixed today. Feeding colour through `v_color.rgb` turns it into an elite shield. `render_ward` (`instance_renderer.py:672`) already draws N instances in one call.
  - **Shadow oval, effect 3** (`shader.py:399-407`): already tinted through `v_color.rgb`, so it gives a coloured ground glow under an elite for free. There are also unused coloured glow ovals from the pygame era (`images/misc/shadows/character_shadow_*_{red,green,blue}.png`).
  - **Thunder wave, effect 9** and `ThunderWave` (`effect.py:40`): it works at any position and radius, so it suits a death-explosion ring. A non-refracting copy at floor depth (`BLACK_HOLE_FLOOR_DEPTH = 12`) would make a **ground telegraph** for a mortar or nova.
  - **Effects:** `SLAM_EFF` is a ground shockwave ring that is already a floor effect. `SUMMON_EFF` is a puff for blink in and out. `PORTAL_EFF` suits an elite arrival.
  - **Dissolve** (`alpha_thresh` plus an alpha map): only the Lich has an alpha map (layer 243). Other monsters need procedural noise; `lavaNoise` already exists in the shader.
  - **Lights:** append rows to `extra_lights` inside `update_eye_lights` (`monster.py:296`), which overwrites the list every frame. This gives a coloured aura or tell light. Lights are capped at 100, and each light costs work per fragment, so keep it to one light per elite.
- **HUD.** There are no per-monster HP bars or nameplates. A tier badge (I–IX or pips) is simplest as a screen-space GUI element at `map_position - hero_pos - camera_offset`. It costs one draw call per badge; text textures can come from `fonts/fonts.py`.
- **AGENTS.md is out of date on lighting.**
  - Lights are now coloured (`lightPosRadiusHeight` / `lightColorIntensity`, `utilities/lighting.py`) and capped at 100.
  - Shadows are implemented (ovals plus silhouettes).
  - Only items in `ITEM_LIGHT_DICT` glow.

### 4. Spawning, depth and rewards

- **Where to roll the tier.** In `spawn_planner.plan_floor` (`utilities/spawn_planner.py:98`), at the type pick (`:144`). Make the result a 4-tuple `(tile, name, facing, elite)`. It stays seeded and can be checked headlessly with `tools/check_spawns.py`. Then pass it through `generate_random_spawns` → `generate_monster(..., elite=None)` (`entity_manager.py:950, :980`).
  - Depth is `run_state.floor_index + 1`. It is set before `initialize_game()` runs (`main.py:638-663`).
  - Floor 4 (the boss) and the test map are not randomized.
- **Spawn tables** (`entities/level/level.py:288-297`):

  | Floor | Monsters | Mix |
  |---|---|---|
  | L1 | 8–12 | Ettins only |
  | L2 | 22–28 | 28% Bishops |
  | L3 | 54–66 | 37% Bishops |

  Monsters have no stat scaling by depth.
- **Summons** go through `summon_new_monster` (`:992`). The Lich's summons are unlimited, so they can be farmed. Elite kill rewards must exclude summons.
- **Ghost monster:** `get_new_monster` (`:989`) builds a throwaway `Monster` just to check FLYING. Any elite side effects in `__init__` must be skipped for it.
- **Score:** `high_scores.KILL_WEIGHTS` is keyed by name (`high_scores.py:7`). Elite kills need their own key or bonus.
- **Loot:** gold-shop decided "no gold from monsters" (`gold-shop/plan.md:169`). Monster drops had been deferred "to S-04/S-05" (`randomized-spawns-loot/plan.md:44`), so elite drops are an open decision. `drop_item` (`entity_manager.py:1044`) already handles the Greed idol multiplier.
- **The player's power curve:** about +8–12% per floor for the active weapon. Four cards are uncapped linear stacks: Vitality, Keen edge, Heavy bolts and Grave power. There are at most 3 card picks per 4-floor run. Shop consumables are the flask, thunder stone, ward stone and invisibility elixir.
- **Debug key pattern:** like U and O (`main.py:443-448, :518-524`). Free letters include G, T, Y, B, N, M, V, C, X and Z. A "spawn elite T*n* next to the hero" key would call `summon_new_monster(type, tile, summon_mode=<not SUMMON_MONSTER>)`.

---

## Design: the elite ability catalogue

Design rules distilled from the findings and the roadmap's risk note ("modifiers that only add HP make fights longer, not more interesting"):

1. **Each affix changes what the player should do**, not only how long the fight lasts.
2. **Each affix has a tell:** a tint family, a light, a bubble, a ground ring or a sound. Danger that the player can't see is not fun.
3. **Each affix has a counter in the player's kit**, and ideally it shuts down one tool so builds get tested.
4. **Death is part of the fight:** an on-death affix lets the player turn the elite into a weapon (for example, friendly-fire explosions).

**Tint families** make the colour say what to expect:

| Colour | Family |
|---|---|
| Red / orange | Assault |
| Blue / cyan | Defense |
| Green | Pack and aura |
| Violet | Mobility |
| Sickly yellow | Death |
| Gold rim, glowing eyes | Signature (T7+) |

The primary affix decides the tint. The tier shows as size plus pips.

**Cost** = rough implementation effort once the foundation (section F below) exists. S ≈ under 40 lines with no new shader work. M ≈ a new hook or state. L ≈ a new system or shader effect.

### Mobility (violet)

| # | Affix | What it does | How to fight it | Tell | Hooks | Cost |
|---|---|---|---|---|---|---|
| M1 | **Swift** | +40% speed, −30% wind-up, does not stagger when hit | Spend it on wind-ups; it outruns kiting | Faint dash trail (effect 6, low strength) | `speed`, `windup`, the `stagger` path | S |
| M2 | **Charger** (Ettin) | Telegraphed 0.6 s crouch, then a straight charge at the hero's position. Hitting a wall slams *itself* (3 damage plus a 1 s stun) | Sidestep; bait it into walls for a free stun. **Its slam also triggers the player's Slam blast card** | Dash trail plus a ground line telegraph and a roar (Heretic `MINSIT`) | New ability using `can_collide_with_player=False`; reuse `slam()` | M |
| M3 | **Blinker** | A real teleport: when the hero aims at it or it is hit at range, it vanishes and reappears beside or behind the hero after 0.4 s | Turn and swing on arrival; sword players are fine, crossbow kiters are punished | `SUMMON_EFF` puff at both ends, sound `TPORT1` | Set `map_position`, then `update_tile_index`; trigger from a hit | M |
| M4 | **Phasing** | Every 4 s it becomes intangible for 1 s: projectiles pass through and melee misses | Time the hits; a charged bolt fired too early is wasted | Alpha 0.35 through `color[3]`, plus a shimmer | Check at `take_damage` and in projectile collision | S |
| M5 | **Anchored** | Immune to knockback, black-hole pull, stun and lava sink | Raw damage only. **Counters the thunder stone, black hole and slam builds** | Dark blue, heavier footstep sound, larger scale | Turn the name-keyed dicts into instance attributes (F1) | S |

### Assault (red)

| # | Affix | What it does | How to fight it | Tell | Hooks | Cost |
|---|---|---|---|---|---|---|
| A1 | **Berserker** | Below 50% HP it grows (×1.15), turns red, attacks 40% faster and can't be interrupted | Burst it from 50% to 0, or retreat while it rages | Scale pop, red pulse, roar (`KGTSIT`) | Check in `take_damage`; tint pulse | S |
| A2 | **Volley** | Bishop: missiles in a 3-way fan. Ettin: throws a spike ball at mid range | Strafe sideways and close the distance | Hand light before the cast (an `extra_lights` tell exists) | Fire projectiles directly from the elite hook, bypassing the chainfire reset | S |
| A3 | **Mortar** (Bishop) | Marks the hero's current spot with a ground ring; it erupts 1.0 s later (AoE 4 damage) | Keep moving; standing still to charge a piercing bolt is punished | A ground ring that fills over time (a new floor effect based on effect 9) | Timer object plus an ellipse test like `deal_aoe_damage` | M–L |
| A4 | **Gravity well** | A whirlwind-like pull toward itself in bursts every 5 s | Dash outward, don't fight the pull; counters ranged kiting | A swirling floor ring, `WIND` sound | Use `hero.apply_knockback` with a negative direction, or reuse the whirlwind pull | S–M |
| A5 | **Repulsor** | After it is hit 3 times in melee: a shockwave that knocks the hero back 150 px and cancels their combo | Melee in bursts of 2, then back off; or play ranged | `SLAM_EFF` ring under it, `GNTPOW` sound | `Hero.apply_knockback(heavy=True)` | S |
| A6 | **Hex of frost** (aura) | The hero is slowed 30% within 200 px | Fight it at range or kill it first; dash still works | Cyan ground glow from a shadow oval, plus `FROSTY1` | New hero slow factor (F5) | M |

### Defense (blue)

| # | Affix | What it does | How to fight it | Tell | Hooks | Cost |
|---|---|---|---|---|---|---|
| D1 | **Bulwark** | Immune to all damage from its front (facing sector ±1) | Flank it, dash past, use the black hole to spin it, or pierce it from behind. Sword players benefit most | A blue arc of the ward bubble in front, `CNTSHLD4` sound on a blocked hit | Direction argument on `take_damage` (F4); sector check: `abs(sector(m→h) - facing) % 8 ≤ 1` | M |
| D2 | **Warded** | Mirrors the hero's own ward: absorbs the first 3/4/5 hits; recharges after 4 s without being hit | Many small hits (Flurry, split bolts, black-hole bites) strip it. Big single hits such as the necro ball are wasted | Elite ward bubble (effect 8 with colour), one rim pip per charge | Charge counter in `take_damage` | M |
| D3 | **Mirror** | Every 5 s a 1.2 s "mirror stance" that **reflects hero projectiles** back at the hero | Switch to the sword, or hold fire during the stance | A silver flash and a bright tell light | `launched_by = MONSTER`, recompute proximity, clear `pierced`, then `repel()` at `collision_manager.py:157-176` | M |
| D4 | **Thorns** | Melee hits on it hurt the hero for 1 damage, which the ward absorbs | Play ranged, or carry wards | Spiky particle tint, `PHOHIT` sound | Direction and source in `take_damage`, then `hero.take_damage` | S |
| D5 | **Vampiric** | Its hits heal it for 3× the damage dealt; it regenerates out of combat | Don't trade hits; the ward denies its healing | Red-black tint, `VAMP5` sound | New `Monster.heal`, called where the hero takes the damage | S |

### Pack (green), the strongest test of a build

| # | Affix | What it does | How to fight it | Tell | Hooks | Cost |
|---|---|---|---|---|---|---|
| P1 | **Commander** | Monsters within 250 px get +25% speed and attack speed; when it dies they flee for 2 s | Kill priority; a piercing bolt down the line reaches it | Green ground glow, green light, war horn (`GONG`) | Proximity scan once a second; monster modifier fields | M |
| P2 | **Shieldbearer** (Bishop) | Gives a 1-charge ward to up to 3 pack mates every 6 s | Kill the Bishop first; the thunder stone strips charges | Short beam or flash toward each target, the D2 bubble on them | D2 plus a target scan | M |
| P3 | **Necromancer** (Bishop) | Raises the nearest *intact* corpse every 7 s (as a normal monster at 50% HP). **Overkilled corpses can't be raised** | Overkill with heavy hits, kill it first, or burn corpses | Green glow on the corpse, rising `SORRISE` sound | Corpses already persist as `Monster`. Reset the flags and HP; play the death animation backwards; summon-style fade | M–L |
| P4 | **Summoner** | Gets `SUMMON_MONSTER` (capped at 3 live summons) | Pressure it; summons give no reward | Portal or summon effect | Add the ability to the instance's ability dict; add a cap | S |
| P5 | **Watcher** | Sees through invisibility, and when it spots the hero it wakes all monsters within 400 px | Kill it first or avoid its sight cone | A big eye light and a scream (`SORSIT`) | Bypass `hero_is_hidden()`; wake pass | S |

### Death (yellow), turns the elite into a tool

| # | Affix | What it does | How to fight it | Tell | Hooks | Cost |
|---|---|---|---|---|---|---|
| X1 | **Volatile** | On death a 0.8 s fuse, then a blast: 6 damage to the hero **and to monsters** within 180 px | Kill it inside the pack and step back: a monster bomb | Flashing white pulse, ticking sound (`TICTOC`), then a `ThunderWave` plus `SLAM_EFF` | `count_kill()` → a timer entity; ellipse test like `deal_aoe_damage`. Skip it during the win auto-kill | S–M |
| X2 | **Splinter** | On death, a ring of 12 spike shards | Don't finish it point-blank, or let the ward absorb it | Shard-ring sound | `launch_spike_shards` already exists | S |
| X3 | **Splitter** | Splits into 2 smaller (×0.75) non-elite copies at 40% HP | AoE such as the black hole or slam blast | Pop and a `SUMMON_EFF` | `count_kill` → 2× `summon_new_monster`; needs per-instance scale (F2) | M |
| X4 | **Martyr** | On death, heals monsters within 250 px to full and makes them Swift for 5 s | Kill the pack first and leave the Martyr last | Gold-yellow ring when it dies | Proximity scan in `count_kill` | S |
| X5 | **Undying** | The first lethal hit doesn't kill: it falls, rises after 2 s at 50% HP. **Only an overkill keeps it down** | Big finishers (heavy hits, charged bolt, black-hole collapse) | Dissolve back in, `RESPAWN` sound | Branch in `take_damage` at `health <= 0` when not overkilled; reset flags | M |

### Signature (gold rim, T7+ only, at most one per elite)

| # | Affix | What it does | How to fight it | Cost |
|---|---|---|---|---|
| S1 | **Mirror images** | At 66% and 33% HP it splits into itself plus 2 illusions with 1 HP and no damage (no shadow on the illusions is the subtle tell) | Watch for shadows; AoE clears illusions | M |
| S2 | **Titan-touched** | Every 8 s a slam that leaves a ring of lava-looking floor (damage over time) for 4 s | Keep moving; dash out | L (ground hazard system, DoT) |
| S3 | **Soul-linked pair** | Spawns with a twin; damage is shared, and if one dies the other enrages | Fight them together with AoE | M |
| S4 | **Time-eater** | Every hit it lands adds +0.3 s to all the hero's cooldowns (dash, alt attacks) | Avoid hits; ward | S–M (hooks into `run_stats` cooldown values) |
| S5 | **Lich's apprentice** (Bishop) | Gets a red-orb or spike-ball weapon from the Lich's list | Respect the orb; strafe | S (add an `Item` to its weapons dict) |

**Pairs that don't work together** (the plan should list them):
- Phasing + Mirror (no window to hit it at all)
- Anchored + Charger (fine) vs Anchored + Gravity well (the hero cannot escape)
- Vampiric + Warded (too long a fight)
- Volatile + Splitter (two on-death effects)
- Any two Pack auras on the same elite

## Tier models

### Model A: stacked affixes (combinatorial)

| Tier | Affixes | Stat multiplier (HP / dmg) | Scale | Allowed pool |
|---|---|---|---|---|
| T1 | 1 | 1.4 / 1.0 | 1.15 | Mobility, Defense, Assault: simple ones (M1, M5, A1, A2, D4, X2) |
| T2 | 1 (rank 2) | 1.6 / 1.0 | 1.15 | + D2, A5, X1, X4 |
| T3 | 1 (rank 3) | 1.8 / 1.25 | 1.25 | + all non-signature |
| T4 | 2 | 1.9 / 1.25 | 1.25 | all non-signature |
| T5 | 2 | 2.1 / 1.25 | 1.25 | + one may be rank 2 |
| T6 | 2 (rank 2) | 2.3 / 1.5 | 1.25 | + Pack auras |
| T7 | 3, or 2 + signature | 2.5 / 1.5 | 1.5 | + Signature |
| T8 | 3 + signature | 2.7 / 1.5 | 1.5 | |
| T9 | 3 + signature, all rank 3 | 3.0 / 1.75 | 1.5 | "Champion": nameplate, guaranteed reward |

- Pros: maximum variety, and the scale reaches endless floors.
- Cons: random combinations can be unfair or unreadable, and tuning is harder.

### Model B: fixed ladder (hand-designed)

| Tier | Ettin | Dark Bishop |
|---|---|---|
| T1 | Brute (Swift) | Zealot (Volley fan) |
| T2 | Ironhide (Anchored) | Blinker |
| T3 | Charger | Warder (Warded) |
| T4 | Bulwark | Mirror |
| T5 | Volatile + Swift | Shieldbearer |
| T6 | Berserker + Thorns | Necromancer |
| T7 | Warlord (Commander + Charger) | Hexer (Frost aura + Mortar) |
| T8 | Juggernaut (Anchored + Bulwark + Undying) | Lich's apprentice + Summoner + Phasing |
| T9 | Titan-touched Champion | Archbishop (Mirror images + Necromancer + Warded) |

- Pros: every tier is play-tested and tuned, and each has a name and identity.
- Cons: 18 fixed encounters get memorised, which works against the roguelite goal.

### Recommended: a point budget (A's system, B's names as presets)

- Each affix has a **point cost**: Swift 1, Anchored 2, Bulwark 3, Necromancer 4, signature 4, and so on.
- **Tier T = T points**, spent by a seeded roll under these rules:
  - at most 3 affixes
  - at most 1 signature, only at T7 or above
  - an exclusion table of pairs that don't work together
  - leftover points raise affix ranks
- Model B's ladder becomes **curated presets**: named combinations that the roll picks some of the time, say 40%. A floor can then have both a memorable "Juggernaut" and a random "Swift Volatile Ettin".
- **Depth → tier roll**: `max_tier = min(9, 2·depth − 1 + bonus)` and `min_tier = max(1, depth − 2)`.

  | Floor | Tiers |
  |---|---|
  | 1 | T1 |
  | 2 | T1–T3 |
  | 3 | T1–T5 |
  | Boss floor | elite summons up to T3 |

  S-07's endless floors reach T9 around depth 5. "Bonus" leaves room for a curse or greed card later.
- **Elite chance**: about 1 elite per pack from floor 2. Start at about 15% per pack and +5% per floor, capped at 1 elite in every 2 packs. At most one T7+ per floor.

## The Iron Lich (boss tiers)

There is one Lich per 4-floor run today, so boss tiers only matter once S-07 adds endless floors or loops, or as a difficulty setting. Options, cheapest first:

1. **Elite summons:** its `SUMMON_MONSTER` rolls tier = boss tier − 2, capped at 3 live summons. Cost S (an argument to `summon_new_monster`).
2. **Phases at 66% and 33% HP**, which it lacks today and which the boss would most benefit from. Each phase adds one affix from the pool:
   - Phase 2 gets Warded: a bubble that recharges **while any summon lives**, so the summons become the puzzle.
   - Phase 3 gets Blinker between portal spots (`PORTAL_EFF`) plus Mortar rain.

   Mid-fight transitions can reuse the cutscene dissolve (layer 243 is the Lich's own alpha map). Cost M.
3. **Boss-only signatures:**
   - **Soul anchor:** spawns 3 Bishop "phylacteries"; the Lich is invulnerable until they die.
   - **Gravity well**: a whirlwind that persists as a pulling aura.
   - **Bone prison:** a ring of spike shards that closes inward.

   Cost M–L.
4. **Pitfalls:**
   - `entity_manager.boss` is a single global, and `GuiBossHealth` handles only one bar.
   - Lich summons are unlimited and farmable, so they must be capped before elite summons exist.
   - Friendly fire from red orbs can kill its own elite summons, which is fine and even fun.

## F. Foundation the plan needs first, in order

1. **F1 Per-instance stats.** Move the name-keyed lookups that happen at use time onto the instance in `Monster.__init__`:
   - knockback resistance (`monster.py:923, :960`)
   - stunnable (`:986`)
   - recovery (`:676`)
   - FLYING in `get_monster_ai` (`:600`)
   - the chainfire reset (`item.py:451, :459`)

   Add `self.elite = None` or an `Elite` object with `tier`, `affixes` and `tint`.
2. **F2 Per-instance scale.** Use `self.scale_vector`, a scaled `IMAGE_DISPLAY_CORRECTION`, and fix the lava sink at `:1113`. The `size` ellipse grows with it; the mask colliders stay the same size, which is acceptable.
3. **F3 Tint and elite shader data.** Use the free model slots [10, 11, 12] for RGB and [14] or [18] for strength or pulse. Mix in the shader after lighting, gated on the strength being non-zero, not on the object type. An optional outer rim pass comes later.
4. **F4 Damage context.** Change the signature to `Monster.take_damage(damage, ..., source=None, direction=None, kind=None)` and pass it from the six call sites. Add `Monster.heal`.
5. **F5 Hero statuses.** Add a slow factor to the walking speed at `main.py:167`, and a DoT or "quiet" damage path that neither flashes nor eats a ward charge per tick. Do this only if A6 or S2 are chosen.
6. **F6 `shader_effect` contention.** Copy it instead of aliasing it (`ability.py:61`), and give elite visuals their own slots (F3) so blur and lava sink are not overwritten.
7. **F7 Spawn plumbing.** Add the 4th tuple element in `plan_floor`, an `elite=` argument on `generate_monster` and `summon_new_monster`, and skip all of it in `get_new_monster`.
8. **F8 Readability.** Tier pips or a roman numeral above the elite (screen-space GUI). The tint family and the one-light aura come free with F3.
9. **F9 Rewards.** An elite kill score of `KILL_WEIGHTS[name] × (1 + tier)`, and drops on `count_kill` (not for summons). One option is gold equal to 10 × tier plus a consumable at T5+; this needs a user decision, since gold-shop said "no monster gold".
10. **F10 Feedback.** Global hit-stop and shake on every monster hit can make fights against tanky elites stutter. Consider `with_feedback` only on "heavy" or on hits that strip a charge.

A suggested **first playable slice**:
- F1, F2, F3, F7, F8 and a debug key that spawns an elite of tier *n*
- 5 S-cost affixes from different families: Swift, Anchored, Berserker, Volatile, Splinter
- then D1 Bulwark and D2 Warded, the two that need F4

This proves "elites change how you fight" before the M and L affixes.

## Code References

Permalink base: `https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/`

- [entities/characters/monster.py:50-81](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L50-L81): per-type stat dicts
- [entities/characters/monster.py:98](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L98): shared `scale_vector`
- [entities/characters/monster.py:203-248](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L203-L248): stats copied to the instance
- [entities/characters/monster.py:274-281](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L274-L281): corpse and loot block
- [entities/characters/monster.py:296](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L296): `update_eye_lights`, the per-monster light hook
- [entities/characters/monster.py:450](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L450): `update_decisions`
- [entities/characters/monster.py:809](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L809): `take_damage`, the choke point for shields and reflection
- [entities/characters/monster.py:849](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L849): `count_kill`, the single death hook
- [entities/characters/monster.py:911-1001](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/monster.py#L911-L1001): knockback, black-hole pull, stun, slam
- [entities/characters/ability.py:60-98](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/ability.py#L60-L98): teleport blur, summon, summon tile
- [utilities/monster_ai.py:75](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/monster_ai.py#L75): `hero_is_hidden` (Watcher hook)
- [utilities/combat_manager.py:9-100](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/combat_manager.py#L9-L100): melee and ranged damage both ways
- [utilities/collision_manager.py:139-191](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/collision_manager.py#L139-L191): projectile vs entity (reflect and shield hook)
- [entities/projectiles/projectile.py:619-656](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/projectiles/projectile.py#L619-L656): shards, AoE, `repel`, whirlwind pull
- [entities/characters/player.py:760-888](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/characters/player.py#L760-L888): hero knockback, i-frames, `take_damage`, ward
- [entities/effect.py:40-64](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/effect.py#L40-L64): `ThunderWave`, `Effect` (SLAM, SUMMON, PORTAL)
- [utilities/instance_renderer.py:302-307](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/instance_renderer.py#L302-L307): character instance layout (free slots)
- [utilities/instance_renderer.py:462-558](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/instance_renderer.py#L462-L558): shadow ovals, silhouettes, ward instances
- [utilities/instance_renderer.py:672](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/instance_renderer.py#L672): `render_ward`, the batched bubble pass
- [utilities/shader.py:399-454](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/shader.py#L399-L454): shadow oval, thunder wave, ward bubble paths
- [utilities/shader.py:520-554](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/shader.py#L520-L554): lighting, flash, charge glow, cloak edge (tint insertion point)
- [utilities/spawn_planner.py:98-144](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/spawn_planner.py#L98-L144): `plan_floor` and the type pick (tier roll)
- [utilities/entity_manager.py:950-1015](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/entity_manager.py#L950-L1015): random spawns, `generate_monster`, `get_new_monster`, `summon_new_monster`
- [utilities/entity_manager.py:1044](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/entity_manager.py#L1044): `drop_item`
- [utilities/high_scores.py:7-18](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/utilities/high_scores.py#L7-L18): kill weights and score
- [entities/level/level.py:288-297](https://github.com/R3qUi3M86/Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL/blob/c055861402015f3bfade32b715b079fb6faa84dc/entities/level/level.py#L288-L297): `LEVEL_SPAWN_TABLE`

## Architecture Insights

- **NAME is the type system.** Textures, sounds, AI branches (`self.NAME is IRON_LICH`), kill weights and stats all key off it. Elites must be base type + modifiers, never a new NAME.
- **Copied vs looked up.** Anything already copied to `self` can be changed per instance today. Anything read from a dict at use time cannot. F1 is the gate for most defensive affixes.
- **The game already has one modifier pattern:** `run_stats.RunStats`, with base values and source-tagged flat/percent modifiers. An elite's stat block (and Commander or Martyr buffs on monsters) could reuse it, so buffs can be removed by source when an aura ends. This is the same pattern as the hero's cards.
- **Batching is cheap; Python lists are the real cost.** N elite bubbles or auras cost one extra instanced draw. The per-frame Python list rebuilding is already done for every entity.
- **The player's tools are mirrors for elites.** The ward → Warded, the dash → Charger, the black hole → Gravity well, invisibility → Phasing, the thunder stone → Repulsor. Elites that use the hero's own vocabulary are easy to read without tutorials.

## Historical Context (from prior changes)

- `context/foundation/roadmap.md` S-05 and MS-06: elites are made from existing monsters with tint, scale and one modifier. The stated risk is "only HP". This research extends that to tiers with several modifiers, as the user asked.
- `context/archive/2026-12-04-tunable-run-stats/plan.md:66`: monster stats were left out of F-01 on purpose ("S-05 handles its own").
- `context/archive/2026-12-07-randomized-spawns-loot/plan.md:44, :78, :213`: monster drops were deferred to S-04/S-05, and the planner was built to be "extensible for S-05 elites".
- `context/archive/2026-12-08-floor-upgrade-choice/research.md:198-215`:
  - Monster depth scaling was deferred to S-07, which proposes about +10% HP per depth.
  - The colour channels are full, so a visual state needs an effect parameter or a light.
  - Lich summons are unlimited and farmable.
- `context/archive/2026-12-08-gold-shop/plan.md:169` and `research.md:213`: "no gold from monsters", with the note "exclude summoned monsters" if monster gold ever comes.
- `context/archive/2026-12-03-hit-flash-variants/`: "tiers" there means light, heavy and kill flash levels. To avoid a naming clash, call elite tiers `elite_tier` in code.
- `context/archive/2026-12-03-combat-feel/change.md:64`: the original roguelite idea lists "elite monster affixes".

## Related Research

- `context/archive/2026-12-08-floor-upgrade-choice/research.md`: the player's power curve, and the monster-scaling notes
- `context/archive/2026-12-08-gold-shop/research.md`: the economy and the monster-gold question
- `context/archive/2026-12-03-combat-feel/research.md`: hit-stop, knockback and stun design
- `context/archive/2026-12-02-light-shadows-fix/research.md`: the lighting pipeline (newer than AGENTS.md)

## Open Questions

1. **The tier model:** the point budget (recommended), pure stacked affixes, or a fixed ladder? This decides how much tuning the plan carries.
2. **Which affixes go in the first slice?** The suggestion is 5 S-cost affixes plus Bulwark and Warded. Which of the M and L ones (Necromancer, Mortar, Mirror images, Titan-touched) are worth their cost?
3. **Elite rewards:** gold from elites, which would reverse gold-shop's "no monster gold" for elites only, a guaranteed consumable at T5+, score only, or a mix?
4. **How common:** elites per floor and the depth → tier curve. With only 4 floors today, T7–T9 appear only after S-07 or on the boss floor. Should floor 3 already offer a T7 "champion" for flavour?
5. **Boss tiers:** should the Lich get phases now (they help even without tiers), or wait for S-07 loops?
6. **Readability UI:** tier pips or roman numerals over elites? A small HP bar for T5+? Affix names on screen (like "Swift Volatile Ettin")?
7. **Hero statuses:** are slows and DoT on the hero wanted? They need F5, and they change the feel of the game.
8. **Interaction with S-06 arenas:** should arena rooms guarantee an elite, the classic champion room?
9. **Housekeeping:** AGENTS.md's lighting section is out of date (lights are coloured and capped, and shadows exist). Update it in this change or separately?
