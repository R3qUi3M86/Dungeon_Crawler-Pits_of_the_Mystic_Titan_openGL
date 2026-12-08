---
date: 2026-12-08T02:41:13+01:00
researcher: Claude (Opus 5.5)
git_commit: f9a5ef0984cc5561ded1908eb90e3956b7879ebf
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Upgrade balance for floor-upgrade-choice: so that no upgrade is the best, broken, or trash"
tags: [research, balance, run-stats, upgrades, combat, floor-upgrade-choice]
status: complete
last_updated: 2026-12-08
last_updated_by: Claude (Opus 5.5)
---

# Research: Upgrade balance for floor-upgrade-choice

**Date**: 2026-12-08T02:41:13+01:00
**Researcher**: Claude (Opus 5.5)
**Git Commit**: f9a5ef0 (local `main`, 6 commits ahead of `origin/main`, so this file uses local paths, not permalinks)
**Branch**: main
**Repository**: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL

## Research Question

> Need to determine correct balance of params so that none of them comes out as "the best, or broken, or trash".

Scope agreed with the user:
- Cover both stat modifiers and behaviour upgrades, measured against one damage and time-to-kill baseline.
- Picks per run: as few as one per floor. The room-prefab-floors slice (S-07) will later make runs **endless**, so every upgrade must survive unlimited stacking.

## Summary

1. **Exposing every stat as an upgrade is not balanced.** Run as raw ±% cards on today's `run_stats`:
   - 3 stats are **broken** when stacked:
     - Dash cooldown: permanent invulnerability.
     - Charge time + pierce cost: a spammable 3× piercing stun shot.
     - Melee reach: a screen-wide cone that hits through walls.
   - 1 is effectively **the best** pick: max HP, because every raise fully heals the hero.
   - 6-7 are **trash**:
     - Sword cooldown (base 0, so percentages do nothing).
     - Black-hole duration (a slight nerf).
     - Black-hole radius beyond +30%.
     - Ranged attack speed on its own (diluted by the cooldown).
     - Percentages on the two flat damage bonuses.
     - Small percentages on whole-number costs or on flask heal (rounded away).
     - The hero-wide ranged bonus for the necrolight (+6%).
2. **The fix is a card layer, not new math.**
   - Each card carries a concrete **flat step** sized to roughly **+25-33% of the thing it improves**.
   - Each card has a **hard cap**: max stacks or a floor on the resolved value.
   - The **pool is filtered** by owned weapons and caps.
   - `run_stats` stays as it is. Caps and per-step values live in an upgrade table (S-03); `STAT_RULES` minimums only need tightening for the three broken stats.
3. **Endless needs a counterweight.** Once the capped cards are exhausted, only linear cards remain: damage, max HP, pierce multiplier. Those make the hero outgrow fixed monsters.
   - Monster stats are fixed module dicts with no scaling hook.
   - Depth scaling of monster HP and damage is required before endless (S-07). The S-03 pool should be split into capped and uncapped cards so S-07 knows what it must counter.
4. **Behaviour upgrades should be sized like a good stat pick**, roughly +25-50% in their situation.
   - Most can reuse existing code: the AoE splash, the shard fan pattern, the black-hole monster loop, and slams.
   - On-kill and on-hit triggers need a damage **source** added to `Monster.take_damage`, which today cannot tell the hero's damage from lava, slams or the Lich's red orb.

## Detailed Findings

### 1. The yardstick: baseline numbers

All values at base stats, 60 fps.

**Hero** (`entities/characters/player.py:231-241`, constants at `:29-67`):
- HP 25, move speed 3.5, melee bonus +2, ranged bonus +1, reach 1.0 (75×42 ellipse).
- Flask heals 25% of max HP (6), with a 5 s cooldown (`entities/items/item.py:24`).
- No post-hit i-frames; only dash i-frames (`player.py:814-816`).

**Weapons and alt attacks:**

| | Per hit | Cycle | ~DPS (single target) | Notes |
|---|---|---|---|---|
| Sword combo | 4 / 4 / 6 (finisher heavy) | ~1.7 s per combo | ~8.3 | Hits every monster in the arc; ammo is infinite |
| Sword hit 1 held | 4 | 0.556 s | ~7.2 | |
| Dash attack | 6, heavy | | | Reach ×1.3 |
| Crossbow bolt | 3 | ~21 frames (~9 animation + 12 cooldown) | ~8.6 | 1 ammo; found on F2 |
| Piercing shot | 9 to every monster in the line, heavy | 0.6 s charge, no cooldown | | 3 bolts |
| Necro ball | 16 + 8 splash, heavy | ~27 frames (~9 animation + ~17 cooldown) | ~35.6 | 1 ammo; found on F3; the splash also hits the hero |
| Black hole | 16 prefed, +16 per fed ball, up to 96 | 4 s | | 3 ammo + feeds; one hole at a time; the hero takes 50% of the collapse |

- Hit-stop freezes time for 50 / 90 / 110 ms of real time per hit, kill and heavy hit (`utilities/feedback.py:11-14`). This is a real-time cost on every hit, so attack-speed upgrades flatten out at high stacks.
- Damage multipliers: ×1.5 against a monster in its recovery (`monster.py:79,774`). ×1.5 for hero projectiles against a stunned monster (`constants.py:237`). A slam deals 3 and stuns for 1 s.

**Monsters** (`entities/characters/monster.py:49-79`, weapons `item.py:18-23`):

| | HP | Damage to the hero | Speed | Notes |
|---|---|---|---|---|
| Ettin | 24 | 3 per swing, ~1.5 s cycle (~2 DPS) | 2.4 | Comment: should "survive a full sword combo plus a slam" |
| Dark Bishop | 10 | 5 × 1 volley every ~5.3 s (~0.9 DPS) | 1.5 | Teleports |
| Iron Lich | **1666** | Spike 5 + 18 shards × 1; red orb 8 + 4 splash (a direct hit deals 12); whirlwind 1 × 5 ticks | 1.8 | Never stunned; knockback ×0.15; summons every ~7.5 s with **no cap** |

**Hits to kill** (the thresholds upgrades move):

| | Ettin (24) | Bishop (10) |
|---|---|---|
| Sword (4/4/6) | 6 hits (5 with a slam) | 3 |
| Bolt (3) | 8 | 4 |
| Piercing shot (9) | 3 | 1 shot + 1 bolt (9 < 10) |
| Necro ball (16) | 2 | 1 |

**Floors** (`entities/level/level.py:288-297`, rolled by `utilities/spawn_planner.py`):

| Floor | Monsters | Flasks | Weapon found here |
|---|---|---|---|
| F1 | 8-12 Ettins | 1-3 | — |
| F2 | 22-28 | 5-8 | Crossbow |
| F3 | 54-66 | 4-6 | Necrolight |
| F4 | Lich + summons | 7 | — |

- Ammo per floor: bolts F2 ~63-88, F4 80; necro F3 ~113-138, F4 30. Cap 200 per weapon, hard-coded at `utilities/entity_manager.py:1057,1065`.
- Gold comes only from vases: ~130 / 400 / 250 / 26 per floor.

**Weapon gating:** the F1→F2 pick happens with only the sword owned, and the F2→F3 pick without the necrolight (`level.py:153,205`). Weapon cards taken early do apply on pickup (`entity_manager.py:1058-1061` → `apply_stats`), but they feel dead until then.

### 2. Verdict per stat (raw run_stats modifiers)

Formula: `(base + Σflat) × (1 + Σpercent)`, clamped to the `STAT_RULES` minimum, with no maximum (`utilities/run_stats.py:9-32,61-79`). Negative percentages stack additively, so two −50% picks reach the clamp.

| Stat | How it works (ref) | Verdict as a raw card | Why |
|---|---|---|---|
| `max_health` | `player.py:247-252` | **The best** | Any increase **fully heals**. With one pick per floor that beats every other card whenever HP is low |
| `move_speed` | px/frame, `main.py:139`, sub-stepped (`player.py:287-300`) | Fine to +40%, broken beyond | At 4.9 (+40%) kiting an Ettin (2.4) is trivial. At ~10.5 (+200%) walking equals the dash (`DASH_SPEED` 10.5, `player.py:28`). Tunnelling through walls is safe |
| `melee_damage_bonus` | flat per swing, `combat_manager.py:11` | Good as **+1 flat**; trash as % | Base is 2, so +50% = +1. +1 makes a Bishop die in 2 hits, a breakpoint |
| `ranged_damage_bonus` | flat per projectile, `combat_manager.py:69,95` | Lopsided | +1 is +33% for the crossbow (also passes through the pierce multiplier) but only +6% for the necrolight |
| `melee_reach` | distance + arc check, **no line of sight** (`combat_manager.py:39-56`) | Broken stacked; the sword sprite does not grow | Large reach hits through walls and smashes vases from far away |
| `flask_heal` | `floor(maxhp × heal)`, `entity_manager.py:1116-1118` | Trash in small steps | +10% of 0.25 → 0.275 → still 6 HP. Flat +0.10 → 8 HP |
| sword `damage` | `combat_manager.py:11` | Duplicate of the melee bonus | The sword is the only melee weapon |
| sword `attack_speed` | animation index rate, `player.py:478` | Good to ~+60% | Linear until hit-stop. Lunge steps (10/12/30 px) become constant forward drift |
| crossbow / necro `attack_speed` | only the ~9-frame animation | **Trash alone** | +100% gives about +30% / +20% fire rate, because the cooldown dominates |
| sword `cooldown` | base 0 | **Trash** (does nothing) | 0 × anything = 0 |
| crossbow / necro `cooldown` | `item.py:441-450` | Good in small steps; broken at the clamp (0) | −50% gives about +40% / +50% fire rate. Only ammo limits it |
| `dash_cooldown` | counted **from dash start**, `player.py:544-575` | **Broken** | i-frames = duration + 0.05 = 0.23 s. Cooldown ≤ 0.23 s means **permanent invulnerability**, and the minimum is 0.1. The K build (−60% → 0.24 s) already gives ~96% uptime |
| `dash_duration` | distance = 10.5 × 60 × duration (~113 px base), `player.py:560,572` | Fine in small steps | It also lengthens i-frames, so it pushes the cooldown problem above |
| `charge_time` | `player.py:605-632`; **no cooldown** on the piercing shot | **Broken combined** with `pierce_cost` | Minimum 0.05 s; the shot becomes a click-spammed 3× piercing heavy stun |
| `pierce_cost` | whole number, minimum 1 | Two useful steps (3→2→1); 1 is broken | A small % rounds back to 3 (trash). At 1 the pierce deals 3× damage per bolt |
| `pierce_damage_mult` | multiplies (crossbow damage + ranged bonus), `combat_manager.py:69` | Good as **+1 flat** | 9→12 (+33%), one-shots a Bishop |
| `black_hole_cost` | whole number, minimum 1, `player.py:646` | Two steps; 1 is strong | |
| `black_hole_duration` | read per frame, `projectile.py:366` | **Trash / negative** | The collapse doesn't grow with time; only one hole is allowed, so a longer hole means fewer holes |
| `black_hole_radius` | only the pull reach (550 × factor), `projectile.py:414` | **Trash beyond ~+30%** | Already most of the screen; no visual change; only monsters near the player are pulled |

**Self-damage scaling:** necrolight damage and the ranged bonus also raise damage to the hero.
- Necro splash: damage/2 within 80×44 (`projectile.py:524-526`).
- Black-hole collapse: 50% of stored damage (`projectile.py:474-489`). A fully fed hole already deals 48 to a 25-HP hero.
- A necro-damage card makes the hero's own weapon more lethal to the hero.

**Performance:** `resolve` walks the whole modifier list on every `get`. The dash, charge and black-hole code call `stats.get` every frame. With endless stacking (hundreds of modifiers), cache the resolved values on change. The F-01 plan already flagged this.

### 3. Proposed balance model (recommendation for /10x-plan)

**Principles:**
- **One card ≈ +25-33%** of what it improves, stated in **concrete units** on the card ("+1 sword damage", "−0.1 s dash cooldown"). Use flat steps, not percentages: the bases are small, so percentages round away or read oddly.
- **Every card is capped or linear.**
  - *Capped* cards leave the pool at max stacks. Use these for timers, costs, mobility and reach: anything that can hit a clamp or a degenerate state.
  - *Linear (uncapped)* cards are only damage and HP-like stats, which monster depth scaling can counter.
- **Pool filter:** no card for an unowned weapon (F1 offers only hero and sword cards). No duplicates within one offer of three.
- **No full heal from max HP:** heal only the amount gained. This needs a change to `apply_stats` (`player.py:249-250`).
- **Hard floors that do not depend on card caps** (so the K test build and the shop can't break them either):
  - `dash_cooldown ≥ dash_duration + 0.2` (i-frame uptime of about 55-60% at most).
  - `pierce_cost ≥ 2`.
  - `charge_time ≥ 0.3`.
  - `black_hole_cost ≥ 2`.
  - Ranged `cooldown` ≥ 40% of base.

**Proposed card values:**

| Card | Effect per stack | Max stacks | Resolved at cap | Effect |
|---|---|---|---|---|
| Vitality | max_health +5 (heals +5) | linear | — | +20% effective HP per stack |
| Swift feet | move_speed +0.35 | 4 | 4.9 (K build value) | Outruns everything; dash still faster |
| Keen edge | melee_damage_bonus +1 | linear | — | Hits 4→5 (+25%); Bishop dies in 2 |
| Flurry | sword attack_speed +0.45 (+15%) | 4 | +60% | Hit-stop flattens the gains further |
| Long blade | melee_reach +0.15 | 3 | 1.45 | Same as the K build. Optional: add a line-of-sight check in `is_in_melee_arc` instead of a lower cap |
| Fleet dash | dash_cooldown −0.1 | 2 | 0.4 s | Also bounded by the floor rule above |
| Long dash | dash_duration +0.04 | 3 | 0.30 s (~190 px) | The cooldown floor rises with it (0.5 s) |
| Heavy bolts | crossbow damage +1 | linear | — | Bolt 3→4 (+33%); pierce 9→12 |
| Rapid reload | crossbow cooldown −0.04 **and** attack_speed +1.5 | 3 | cooldown 0.08 (40%), attack speed +75% | ~+30% fire rate per stack. Never sell attack_speed alone |
| Quick draw | charge_time −0.1 | 3 | 0.3 s | |
| Thrift quiver | pierce_cost −1 | 1 | 2 | |
| Impaler | pierce_damage_mult +1 | linear | — | +33% pierce damage |
| Grave power | necrolight damage +4 | linear | — | 16→20 (+25%). Recommend the hero's self-damage use the base value or a cap (see Open Questions) |
| Necro haste | necrolight cooldown −0.06 **and** attack_speed +1.5 | 3 | cooldown 0.11 (~38%) | ~+30% fire rate per stack |
| Cheap void | black_hole_cost −1 | 1 | 2 | |
| Deep flask | flask_heal +0.10 | 3 | 0.55 | 6→8→11→13 HP at 25 max. Weak; give it low weight or pair it with a behaviour |
| ~~ranged_damage_bonus~~ | — | — | — | Don't offer: lopsided. Use per-weapon damage cards |
| ~~sword cooldown, black-hole duration, black-hole radius~~ | — | — | — | Don't offer as stat cards. Radius could ride on a behaviour card |

### 4. Behaviour upgrades: hooks, reuse, sizing

Target each card at about +25-50% of the weapon's effect *in its situation*, with a smaller step for repeat stacks, and a cap where it could combine into a lock.

| Idea | Hook (ref) | What it reuses | Proposed size |
|---|---|---|---|
| **Black hole bites**: the open hole damages monsters in its core | `pull_monsters_into_black_hole` loop, `projectile.py:413` | The existing loop over monsters; the hero excluded | 2 per 0.5 s in the core: 16 over 4 s (one ball's worth). +1 per tick per extra stack, cap 3 |
| **Splitting bolt**: the charged bolt fans out on its first monster hit | `projectile_vs_entity_collision` pierce hit-set, `collision_manager.py:144-148`; spawn like the spike shards (`projectile.py:517`) with `launcher=PLAYER` | `combat_manager.launch_projectile` at any angle | +2 bolts at ±25°, 3 dmg each (~+33% typical, +66% max). +1 bolt per stack, cap 4 |
| **Slam blast**: a monster slammed into a wall or another monster explodes | `monster.py:956-959` → `deal_aoe_damage` (`projectile.py:521`) | The necro AoE; no new art (impact light) | 4 dmg in 100×55. The blast must not knock back, or slams chain. +2 per stack, cap 3 |
| **Wide finisher**: the finisher swing reaches wider | `COMBO_STEPS` finisher arc/reach, `player.py:38-40` | Constants only | Arc ±50°→±90°, reach 1.15→1.35. One stack |
| **Fire dash**: the dash leaves burning ground | `Hero.update_position` sub-steps, `player.py:303-333`; stationary player projectiles ticking like the whirlwind (`projectile.py:310-320`) without its pull | Whirlwind tick logic; fire art exists only as torch items, so this is the **highest art/engine risk** | 1 per 0.5 s for 2 s (4 per monster), 2-3 zones per dash. Relies on the dash-cooldown floor |
| **Scavenger**: sword kills refund ammo | Needs a `source` on `Monster.take_damage` (`monster.py:770`); kill at `:788-807` | — | +1 bolt and +1 necro ammo per sword kill. The Lich floor's uncapped summons make it farmable (fine for ammo; bad for heal-on-kill) |
| **Shatter**: stunned monsters take more | `STUN_BONUS_MULT`, `constants.py:237` (projectiles only) | Constant | ×1.5 → ×2.0, and it also applies to the sword. One stack |

- The combat-feel change set the theme for upgrades: they should **modify the verbs** (dash, launch/slam, pull, combo) (`context/archive/2026-12-03-combat-feel/change.md` item 5). The table above follows that.
- **On-hit / on-kill infrastructure:** `Monster.take_damage(damage, with_feedback, heavy)` has no source parameter.
  - Hero damage enters from melee (`combat_manager.py:31`), projectiles (`collision_manager.py:158`), AoE (`projectile.py:529`) and the collapse (`projectile.py:467,472`).
  - Non-hero damage also enters there: slams (`monster.py:959`), monster-into-monster hits (`collision_manager.py:117-124`), red-orb splash.
  - Lava kills skip `take_damage` entirely (`monster.py:965-976`).
- **The colour channels are full** (`a_color` r/g/b are all used). A visual "burning" or "empowered" state would need an effect parameter. Coloured point lights are cheap.

### 5. Endless-mode counterweight (input for S-07, constraint for S-03)

- Monster stats are module dicts read once in `Monster.__init__` (`monster.py:202-245`). `run_state.floor_index` is already imported there, so a per-depth multiplier fits in `__init__` or in `generate_monster` / `summon_new_monster` (`entity_manager.py:966,978`).
- Scale damage through `monster.base_damage`, not `WEAPON_DAMAGE_DICT`, because the hero's weapons share that dict (`item.py:18`).
  - Base damage values are tiny (missile 1, shard 1), so scaling needs fractional damage.
  - Hero health is a float, so fractions work.
- Rough rate: with one card per floor spread over 3 weapons and the hero, the active weapon's power grows about +8-12% per floor. Monster HP growing about +10% per depth, and damage growing more slowly, keeps time-to-kill roughly flat. This is a starting point to play-test, not a measured value.
- **Lich**: 1666 HP is far outside the band (~200 s with the sword alone). Damage cards shorten the fight a lot, and flat picks don't make it trivial; this is fine. Its uncapped summons are a farm for kills, score and any on-kill card.

## Code References

- `utilities/run_stats.py:9-32` — `STAT_RULES` (minimums only, no maximums)
- `utilities/run_stats.py:61-79` — resolve formula and clamp; walks every modifier on every call
- `entities/characters/player.py:231-266` — base stat table, `apply_stats` (full heal at `:249-250`)
- `entities/characters/player.py:38-42` — `COMBO_STEPS`, `DASH_ATTACK`
- `entities/characters/player.py:538-593` — dash; cooldown counted from the start; i-frames = duration + 0.05
- `entities/characters/player.py:596-632` — charge / piercing shot; no cooldown
- `entities/characters/player.py:640-648` — black hole fire / cost
- `entities/characters/player.py:814-840` — hero `take_damage`; only dash i-frames
- `entities/projectiles/projectile.py:355-502` — black-hole update, pull, collapse (self-damage at `:474-489`)
- `entities/projectiles/projectile.py:517-529` — spike-shard fan, AoE splash (hits the hero)
- `utilities/combat_manager.py:9-95` — melee/ranged damage formulas, arc check without line of sight
- `utilities/collision_manager.py:134-176` — projectile hit resolution, pierce hit-set, stun bonus
- `entities/characters/monster.py:49-79, 770-807, 956-959` — monster stats, `take_damage` (no source), slam
- `entities/level/level.py:288-297` — per-floor spawn table
- `utilities/entity_manager.py:1051-1066, 1114-1118` — ammo cap 200, flask heal
- `utilities/feedback.py:11-14` — hit-stop durations
- `main.py:307-319` — K debug test build (the author's "strong" values)
- `main.py:356-363, 489-502` — floor transition; the choice screen goes before `start_next_level()`
- `utilities/menu.py:180-191, 347-363, 396-452` — results-screen pattern to copy for the 1-of-3 screen; `utilities/runic_text.py` buttons

## Architecture Insights

- `run_stats` is a good base: it is pure, its modifiers carry a source tag and are removable, and it is importable headlessly. It knows nothing about caps per card, pool weights or gating. That belongs in a new upgrade-definition table (S-03), with `run_stats` keeping only safety floors.
- Alt-attack stats are hero stats (`hero_base`), not per-weapon ones, even though the `STAT_RULES` comments group them by weapon.
- A headless "balance sheet" script can import `run_stats` and print resolved values and hits-to-kill after N stacks of each card. That checks the caps without running the game; play-testing stays with the user.
- Pausing means calling the blocking `menu.menu()` loop and then resetting `t_ctrl.last_time`. The choice screen can follow the results-screen pattern. Build texts once (each `GL_wraper` leaks a VAO, `context/archive/2026-12-07-run-loop-permadeath/plan.md:225`).

## Historical Context (from prior changes)

- `context/archive/2026-12-04-tunable-run-stats/plan-brief.md`:
  - The stats were exposed to "cover any likely first upgrade list without touching fragile combo/knockback tuning".
  - Additive percentages were chosen for "slower power creep than compounding".
  - The F-01 plan warned to cache resolved values if S-03 stacks hundreds of modifiers.
- `context/archive/2026-12-03-combat-changes/plan-brief.md` sets the weapon roles: "a mobile sword, a rapid-fire crossbow with a powerful line shot, a crowd-controlling Necrolight".
  - The crossbow was deliberately kept "without overtaking the Necrolight's burst".
  - Scarce crossbow ammo is accepted ("burst weapon").
  - The black hole was made to deal no damage of its own, so "Black hole bites" is a deliberate reversal for a card, not the default.
- `context/archive/2026-12-03-combat-feel/change.md`: power-ups "should modify the verbs" (dash fire trail, slams explode, pull slows, wall slams chain lightning).
- `context/archive/2026-12-03-combat-feel/reviews/impl-review.md:112-130`: a free-shot exploit was found once (swap follow-up spam). It shows the same failure mode as charge_time + pierce_cost: a cost-free fire path dominates.
- `context/archive/2026-12-07-randomized-spawns-loot/plan.md:14-16`: the floor curve is centred on the old hand-tuned counts (10 / 25 / 60). Monster drops were deferred to S-04/S-05.

## Related Research

- `context/archive/2026-12-03-combat-feel/research.md`

## Open Questions

1. **Self-damage:** should the necrolight's self-damage (splash, collapse) follow the upgraded damage or stay at base (or be capped)? If it follows, "Grave power" is partly a curse.
2. **Max HP heal rule:** change `apply_stats` to heal only the gain (recommended), or keep the full heal and make Vitality rarer?
3. **Melee reach:** cap it at 3 stacks only, or also add a line-of-sight check so reach can never hit through walls?
4. **Weapon gating:** filter weapon cards by owned weapons (recommended), or allow "pre-buying" upgrades for weapons found later?
5. **Pool composition per offer:** guarantee one behaviour card in every three? Use rarity weights?
6. **Monster depth scaling:** in S-03 (simple HP/damage multiplier per floor, also useful for floors 1-4) or deferred to S-07?
7. **Fire dash visuals:** fire art exists only as torch/pedestal items. Is a recoloured necro/orb sprite good enough, or should this card wait?
8. Numbers in section 3 are derived from code, not measured in play. They are a starting point for the user's play-tests.
