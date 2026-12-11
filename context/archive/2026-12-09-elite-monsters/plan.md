# Elite Monsters Implementation Plan

## Overview

Elite versions of the Ettin and the Dark Bishop appear in randomized packs. Each elite has a **tier T1–T9** and up to three **affixes**: abilities that change how the player has to fight it, not just bigger numbers. An elite is recognizable at a glance:

- a tint in its primary affix's family colour;
- a larger size for higher tiers;
- one coloured aura light;
- a label with the tier numeral, plus its name (e.g. "Swift Volatile Ettin") when the hero is close.

Killing an elite pays a score bonus and gold, plus a consumable from T5. The Iron Lich gets elite summons, capped at 3 alive, and three phases.

Roadmap S-05 (`elite-monsters`). Research: `context/changes/elite-monsters/research.md`, the codebase map, the 28-affix catalogue and the foundation list F1–F10. This plan keeps their numbering.

## Current State Analysis

**One Monster class, keyed by NAME** (`entities/characters/monster.py:100`)
- Ettin, Dark Bishop and Iron Lich are module dicts (`:30-81`).
- Copied to the instance: HP, base damage, speed, wind-up, interrupt chance.
- Read **by name at use time**, so a per-instance override is ignored:
  - `KNOCKBACK_RESISTANCE_DICT` (`:923`, `:960`)
  - `STUNNABLE_DICT` (`:986`)
  - `RECOVERY_DICT` (`:676`)
  - `ABILITIES_DICT` for FLYING (`:600`)
  - the weapon `chainfire` reset (`entities/items/item.py:451, :459`)
- `scale_vector = [256, 256, 1, 0]` is one module list shared by every monster (`:98`). The lava sink reads `scale_vector[1]` (`:1113`).

**Damage and death**
- Every hero → monster hit goes through `Monster.take_damage(damage, with_feedback, heavy, stagger)` (`:809`). There is no source or direction. Callers:
  - `combat_manager.py:32`
  - `collision_manager.py:130, :173, :176`
  - `entity_manager.py:1216` (thunder stone)
  - `monster.py:1005, :1019, :1028` (slam)
  - `projectile.py:513, :553, :558, :635`
  - `cutscene_manager.py:126`, the **win auto-kill** (`2*maxhealth`, no feedback)
- `count_kill()` (`:849`) fires once per death, for every cause, including the lava sink (`:1052`).
- Overkill is `health <= -maxhealth/2`.
- `is_summoned` is only true **during** the summon animation; it is cleared at `:701`. Nothing remembers later that a monster was summoned.

**Abilities** (`entities/characters/ability.py`)
- `Ability.shader_effect` is handed to the monster **by reference** (`:61`).
- `SUMMON_MONSTER` spawns a random Ettin or Bishop every 9 units, **without a cap**.

**Spawning**
- `spawn_planner.plan_floor` (`utilities/spawn_planner.py:98`) places monsters in **packs**: an anchor plus members within 2 tiles. It returns `(tile, name, facing)` triples.
- `entity_manager.generate_random_spawns` (`:950`) → `generate_monster(tile, type, facing)` (`:980`).
- `get_new_monster` (`:989`) builds a throwaway Monster only to check FLYING.
- `summon_new_monster(type, tile, summon_mode)` (`:992`).
- Floors 1–3 are randomized. Floor 4 (the boss) and the test map are not.

**Rendering**
- A character instance is 31 floats (`utilities/instance_renderer.py:302-307`).
- In the shader, `model[3].z` is `v_cloak`. Model slots 10, 11, 12, 14, 18 and 22 are always zero for monsters (research §3).
- The ward bubble (effect 8, `shader.py:438-454`) has a fixed colour and is drawn by `render_ward` (`instance_renderer.py:672`), one instance today.
- Lights: per-monster `extra_lights` are rebuilt each frame in `update_eye_lights` (`monster.py:296`), capped at 100 overall.

**HUD**
- `GuiManager` (`utilities/gui_manager.py`) draws screen-space `GuiElement`s through `gui_renderer.render_static_elements`, one draw per element.
- Text textures come from `texture_loader.get_texture` plus the fonts in `fonts/fonts.py` (see `gui/gui_main_text.py`).

**Score and economy**
- `run_state.record_kill(name)` → `high_scores.compute_score(floors, kills, gold, won)`, with `KILL_WEIGHTS` by name (`utilities/high_scores.py:7`).
- `entity_manager.drop_item(entity, name)` (`:1044`) handles the Greed idol.
- gold-shop decided "no gold from monsters". **This plan reverses that for elites only**, at the user's request.

**Hero cooldown stats**
- `run_stats` with source-tagged modifiers: `add_modifier(source, stat, weapon, flat, percent)`, `remove_source(source)` (`utilities/run_stats.py:113, :123`).
- Stats include `dash_cooldown`, `charge_time` and per-weapon `cooldown`.

**Free debug keys**
- In use: TAB, 1–3, F, SPACE, P, L, J, I, K, U, O, ESC, plus H/Q/E/R for consumables.
- **G and T are free.**

## Desired End State

**Spawning (floors 1–3)**
- Each pack may get one elite member: 15% of packs on floor 1, 25% on floor 2, 35% on floor 3.
- Tiers:

  | Floor | Tiers |
  |---|---|
  | 1 | T1–T2 |
  | 2 | T2–T4 |
  | 3 | T4–T7, at most one T7+ "champion" |
  | Boss floor | Lich summons only (see below) |

- The curve is one function, so S-07 can stretch it later.
- The spawn console line lists elites, e.g. `[spawns] ... elites: T3 Swift Ettin, T5 Bulwark Warded Dark Bishop`.

**Rolling an elite**
- Tier n gives n points, spent on affixes. Costs are in the table below.
- Rules:
  - at most 3 affixes;
  - at most one signature, and only at T7+;
  - pairs in the exclusion table never roll together;
  - leftover points raise ranks, up to rank 3.
- About 40% of rolls take a matching **preset** (a named combination) instead of a random roll.
- Rolls are seeded through the planner's rng and are reproducible with `FORCED_SEED`.

**Looks**
- The base type's sprite, tinted by the primary affix's family:

  | Family | Colour |
  |---|---|
  | Mobility | violet |
  | Assault | red |
  | Defense | blue |
  | Pack | green |
  | Death | yellow |
  | Signature | gold |

- The tint pulses gently.
- Scale: ×1.15 at T1–T3, ×1.25 at T4–T6, ×1.5 at T7–T9. The feet stay on the ground, including during the lava sink.
- One aura light in the family colour.
- A label above the head shows the tier numeral (I–IX). Within ~300 px it also shows the elite's name: the preset name, or its affixes plus the base type.

**Stats**

| Tier | HP multiplier | Damage multiplier |
|---|---|---|
| T1 | 1.4 | 1.0 |
| T2 | 1.6 | 1.0 |
| T3 | 1.8 | 1.25 |
| T4 | 1.9 | 1.25 |
| T5 | 2.1 | 1.25 |
| T6 | 2.3 | 1.5 |
| T7 | 2.5 | 1.5 |
| T8 | 2.7 | 1.5 |
| T9 | 3.0 | 1.75 |

The damage multiplier applies to the monster's total hit (weapon damage + base damage).

**Affixes shipped (17)**

| Affix | Family | Cost | Effect (rank scales the numbers) |
|---|---|---|---|
| Swift | Mobility | 1 | +40% speed, −30% wind-up, not staggered by hits |
| Anchored | Mobility | 2 | immune to knockback, black-hole pull, stun and lava sink |
| Blinker | Mobility | 2 | when hit from range, vanishes and reappears beside or behind the hero after 0.4 s |
| Phasing | Mobility | 2 | every 4 s, intangible for 1 s (projectiles pass through, melee misses), drawn faded |
| Berserker | Assault | 1 | below 50% HP: grows ×1.15, red pulse, +40% attack speed, can't be interrupted |
| Volley | Assault | 1 | Bishop: 3-way missile fan. Ettin: throws a spike ball at mid range |
| Repulsor | Assault | 1 | after 3 melee hits taken: a shockwave that knocks the hero back (heavy) |
| Bulwark | Defense | 3 | immune to damage from its front sector (facing ±1) |
| Warded | Defense | 2 | absorbs the first 3/4/5 hits (by rank); recharges after 4 s without being hit; blue bubble |
| Thorns | Defense | 1 | each melee hit on it deals 1 damage to the hero (the ward absorbs it) |
| Commander | Pack | 2 | monsters within 250 px: +25% speed and attack speed; when it dies they flee for 2 s |
| Summoner | Pack | 2 | gains `SUMMON_MONSTER`, at most 3 live summons |
| Volatile | Death | 1 | on death: 0.8 s fuse, then a blast of 6 damage to the hero **and monsters** within 180 px |
| Splinter | Death | 1 | on death: a ring of 12 spike shards |
| Undying | Death | 3 | the first death doesn't count: it falls, and after 2 s rises at 50% HP (once). An overkill or vaporise is final |
| Lich's apprentice | Signature | 3 | gains a red-orb spell (Bishop) or a spike-ball spell (Ettin) |
| Time-eater | Signature | 3 | each hit it lands adds +0.3 s to the hero's dash cooldown and weapon cooldowns for 6 s (stacking) |

**Rewards**, from a hero kill of a non-summoned elite. The win auto-kill gives nothing.
- Score: `KILL_WEIGHT × (1 + tier)` instead of the plain weight.
- Gold: 10 × tier coins, dropped (the Greed idol applies).
- From T5: also one random consumable (flask, thunder stone, ward stone or invisibility elixir).

**Iron Lich**
- At most 3 live summons. Each summon becomes an elite with 50% chance, at a tier set by the phase:

  | Phase | Summon tiers |
  |---|---|
  | 1 | T1–T3 |
  | 2 | T2–T4 |
  | 3 | T3–T5 |

- **Phase 2 at 66% HP:**
  - roar, flash and a burst of 2 summons;
  - it gains a Lich ward of 5 charges, which recharge only while at least one of its summons lives.
- **Phase 3 at 33% HP:**
  - the same transition;
  - it gains Blinker.

**Debug**
- **G** spawns an elite next to the hero: the type alternates Ettin / Bishop, at the current debug tier, with a rolled or a forced affix.
- **T** cycles the debug tier 1–9.
- **Shift+T** cycles the forced affix or preset (or "random").
- Each press prints to the console.

**Verification**
- `tools/check_elites.py` passes. It checks the rolls, budgets, exclusions, the depth curve and the presets headlessly.
- `tools/check_spawns.py` still passes.
- All touched modules compile.

### Key Discoveries:

- Per-instance stats need F1 first. Anchored, Swift's no-stagger and Berserker's no-interrupt all read stats that are looked up by name today (`monster.py:923, :960, :986, :676`).
- `Ability.shader_effect` is aliased into `monster.shader_effect` (`ability.py:61`). Elite visuals must not use `shader_effect`; they get their own model slots.
- `is_summoned` is cleared after the summon animation (`monster.py:701`). Reward exclusion and the summon caps need a persistent flag (`summoned_by`).
- `count_kill` fires on the first death. For Undying, the kill must not be counted until the final death.
- The win auto-kill (`cutscene_manager.py:126`) runs every monster through `take_damage`. Volatile, Splinter, Undying and the drops must not fire there.
- Projectiles also upload as `TYPE_CHARACTER` (`instance_renderer.py:437`). The tint must be gated on its own strength value, not on the object type.
- Score keys must stay plain strings: `high_scores` is pure and must not import `constants`, which opens the window.

## What We're NOT Doing

- No L-cost or status affixes: Mortar, Titan-touched, Necromancer, Mirror images, Hex of frost, Gravity well, Mirror, Charger, Shieldbearer, Watcher, Splitter, Martyr, Vampiric, Soul-linked pair. No hero slow, DoT or ground hazards (F5).
- No new monster NAMEs, art or sprite sheets. No outline/rim shader pass (the tint, light and label are the tell).
- No per-monster HP bars.
- No elites in fixed list spawns (`LEVEL_MONSTERS_DICT`), on the test map, or among the boss floor's own monsters, apart from Lich summons.
- No S-06 arena tie-in. No depth scaling for normal monsters (S-07).
- No change to `with_feedback` hit-stop for tanky elites (research F10). It is revisited only if play-testing shows stutter.
- No Lich-specific signatures (Soul anchor, Bone prison) and no new boss cutscene. Phase transitions are in-fight effects only.
- AGENTS.md's out-of-date lighting section is fixed only where this change touches it (debug keys, effects list).

## Implementation Approach

The pure roll logic lives in a new `utilities/elites.py`. Like `spawn_planner` and `run_stats`, it uses the standard library only and plain-string names, so `tools/check_elites.py` can test it headlessly. `Monster` gets an `elite` attribute (`None` or an `Elite`) and reads every stat from instance fields.

Affix behaviour is written as small methods on `Monster`, gated on `self.has_affix(X)`. The existing code paths call these hooks:
- `take_damage`
- `count_kill`
- `update_decisions`
- `apply_knockback`, `stun`, `apply_black_hole_pull`
- `update_eye_lights`

There is no plugin framework. This matches the existing style.

The phases are ordered so that each one is play-testable with the G/T keys:
1. spawn and size;
2. looks and rewards;
3. affix families, one phase per group;
4. presets and signatures;
5. the boss.

## Critical Implementation Details

- **Undying and kill counting.** When an Undying elite first reaches HP ≤ 0, it must enter a "fallen" state:
  - no `count_kill`;
  - not counted as dead by the floor clear or the arena;
  - no corpse handling.

  The kill is counted when it dies the second time. An overkill, any lava sink, or the win auto-kill ends it for good on the first death. Any code that treats `is_dying` as final, such as the vaporise/removal block at `monster.py:274-281`, must check the fallen state first.
- **Feet anchoring with scale.** `IMAGE_DISPLAY_CORRECTION` is the offset from the quad's centre to the feet at 256 px. Scaled monsters must multiply it by the same scale. Otherwise a ×1.5 elite floats above its shadow and collider. The lava-sink cut-line maths (`:1113-1114`) must use the instance's quad height.
- **The win auto-kill** passes `kind="auto_kill"` (Phase 4's damage context). Before Phase 4, it is recognised by `with_feedback=False` together with damage ≥ `2*maxhealth`. Either way, death affixes, drops and the elite score bonus skip it.

## Phase 1: Elite core, plumbing and debug keys

### Overview

Elites exist and spawn. They are bigger and tougher and carry their rolled affixes, but the affixes do nothing yet. All rolls can be checked headlessly.

### Changes Required:

#### 1. Pure elite module

**File**: `utilities/elites.py` (new)

**Intent**: The tier, affix and preset data plus the seeded roll, with no game imports, so it can be checked headlessly.

**Contract**:
- Affix names are plain-string constants (e.g. `SWIFT = "swift"`).
- `AFFIXES`: `{name: Affix(family, cost, max_rank, signature, allowed_types)}`. `allowed_types` holds plain strings `"ettin"` / `"dark bishop"`. Volley and Lich's apprentice behave per type but both types are allowed.
- `EXCLUSIONS`: a set of frozenset pairs:
  - Volatile + Splinter (two on-death effects);
  - Phasing + Warded;
  - Phasing + Blinker;
  - Bulwark + Warded;
  - Undying + Summoner;
  - the two signatures (already covered by the one-signature rule).
- `FAMILY_TINT`: family → RGB.
- `TIER_STATS`: tier → `(hp_mult, dmg_mult, scale)`.
- `PRESETS`: `[(name, type, min_tier, [(affix, rank)])]`. In Phase 1, only the presets made of Phase 3–5 affixes are listed; they are **not rolled until Phase 6** (`PRESET_CHANCE = 0` until then). See the Phase 6 table.
- `Elite(tier, affixes: dict[name→rank], preset_name=None)`. Properties:
  - `primary_family`: the family of the most expensive affix, signature first;
  - `tint`;
  - `hp_mult`, `dmg_mult`, `scale`;
  - `display_name(base_name)` → e.g. `"Swift Volatile Ettin"`, or the preset name;
  - `numeral` → `"I"`–`"IX"`.
- `roll_elite(tier, monster_type, rng, forced=None)`:
  - spends the budget: at most 3 affixes, signature only at tier ≥ 7, exclusions and type restrictions respected;
  - leftover points raise ranks (rank 2 costs +1, rank 3 costs +1 more);
  - `forced` is an affix or preset name, used by the debug key.
- `floor_elite_chance(depth)` → 0.15 / 0.25 / 0.35 for depth 1 / 2 / 3, +0.10 per floor beyond, capped at 0.5.
- `floor_tier_range(depth)` → (1,2) / (2,4) / (4,7), then +2 per floor, capped at 9.
- `CHAMPION_TIER = 7` and `MAX_CHAMPIONS_PER_FLOOR = 1`.
- `boss_summon_tier_range(phase)` → (1,3) / (2,4) / (3,5).

#### 2. Spawn planner: elite roll per pack

**File**: `utilities/spawn_planner.py`

**Intent**: Each pack rolls for one elite member using the same rng, so floors stay reproducible from the seed.

**Contract**:
- `plan_floor(layout, table, taken_tiles, rng, depth=None)`. With `depth=None`, no elites (backwards compatible).
- Monster entries become 4-tuples `(tile, name, facing, elite)`, where `elite` is an `Elite` or `None`.
- **Elites are rolled after all placement**: at the end of `plan_floor`, after the monsters, pickups and wall items, walking the packs in anchor order. Every placement draw happens first, so a seed gives the same layout with or without elites, and S-02 seeds and `FORCED_SEED` replays keep their floors. Elite draws come from the same rng after that point.
- At most one elite per pack (a random member of the pack), and at most `MAX_CHAMPIONS_PER_FLOOR` at T7+: a second champion roll is lowered to T6.
- `tools/check_spawns.py` also asserts that the tiles and names of a seed are identical with `depth=None` and with a depth.
- `result["elites"]` is a count, for the console line.
- `tools/check_spawns.py` unpacks 4-tuples. It also asserts there is at most one elite per pack and that the champion cap holds.

#### 3. Spawn plumbing

**File**: `utilities/entity_manager.py`

**Intent**: Elites flow from the plan into Monster instances. Summons and the ghost monster stay clean.

**Contract**:
- `generate_random_spawns` passes `depth=run_state.floor_index + 1` and forwards `elite` to `generate_monster(tile, type, facing, elite=None)`.
- The console line lists elites, e.g. `T3 Swift Ettin`.
- `summon_new_monster(type, tile, summon_mode, elite=None, summoner=None)`. It sets `new_monster.summoned_by = summoner` when `summon_mode == SUMMON_MONSTER`.
- `get_new_monster` builds a Monster with `elite=None` and `ghost=True`, which skips elite side effects such as lights and labels.

#### 4. Monster per-instance stats and scale (F1, F2, F6)

**File**: `entities/characters/monster.py`, `entities/characters/ability.py`, `entities/items/item.py`

**Intent**: Every stat an affix may change becomes an instance attribute, and every monster gets its own scale. The elite multipliers are applied at construction.

**Contract**:
- `Monster.__init__(tile_index, name, facing_direction=..., elite=None, ghost=False)`.
- New instance attributes, initialised from the dicts and used at the old lookup sites:
  - `knockback_resistance`
  - `is_stunnable`
  - `recovery_time`
  - `is_flying`
  - `summoned_by` (persistent)
  - `elite`
- `get_monster_ai` / `get_abilities_dict` read `self.is_flying` and the instance ability names, so an affix can add an ability (Summoner).
- Weapon `chainfire` reset: the weapon keeps `self.base_chainfire`, set from the dict at creation, and resets to it (`item.py:451, :459`). An affix can then change `base_chainfire`.
- `self.scale_vector` is a per-instance copy of `[256·s, 256·s, 1, 0]`, and `self.IMAGE_DISPLAY_CORRECTION` is multiplied by `s`. The model build (`:127`, `:384`) and the lava sink (`:1113`) use them.
- Elite stats: `health` and `maxhealth` × `hp_mult`; a `damage_mult` attribute that `combat_manager.py:83` and the monster projectile damage apply.
- `has_affix(name)` and `affix_rank(name)` helpers, safe when `elite is None`.
- F6: `Ability.apply_blur_visual_effect` copies its list into `monster.shader_effect` instead of aliasing it.

#### 5. Debug keys

**File**: `main.py`

**Intent**: Any tier and affix can be spawned next to the hero for testing, following the U/O debug-key pattern.

**Contract**:
- Module state: `debug_elite_tier = 1`, `debug_elite_forced = None` (cycles through `[None] + affix names + preset names`), and the next type, alternating.
- **G**: rolls `elites.roll_elite(tier, type, random, forced)`, finds a free tile next to the hero (the `get_summon_tile` logic or the nearest legal floor tile), and calls `summon_new_monster(type, tile, summon_mode=None, elite=elite)`. That is not `SUMMON_MONSTER`, so it is not flagged as summoned and **does give rewards**, which helps testing. Prints `[elite debug] T4 Bulwark Thorns Ettin`.
- **T**: increments the tier (wrapping 9 → 1) and prints it.
- **Shift+T**: cycles `forced` and prints it.
- Same guards as the U/O keys (hero alive, in game).

#### 6. Headless check

**File**: `tools/check_elites.py` (new)

**Intent**: Prove the roll rules over many seeds without a window, following `tools/check_upgrades.py`.

**Contract**: for 2000 seeds per tier and type, it asserts:
- spent cost ≤ tier;
- at most 3 affixes;
- signature only at T7+;
- no excluded pair;
- type restrictions hold;
- ranks ≤ max;
- `forced` always appears;
- the depth curve and chance values match the table;
- display names use runic-safe characters only.

It prints the affix frequency per tier.

#### 7. Docs

**File**: `AGENTS.md`

**Intent**: Document the G, T and Shift+T debug keys, and `utilities/elites.py` in the layout list.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe tools/check_elites.py` passes
- `./venv/Scripts/python.exe tools/check_spawns.py` passes with 4-tuples
- `./venv/Scripts/python.exe -m py_compile main.py utilities/elites.py utilities/spawn_planner.py utilities/entity_manager.py entities/characters/monster.py entities/characters/ability.py entities/items/item.py` succeeds

#### Manual Verification:

- Floors 1–3 print elites in the `[spawns]` line, roughly matching the chance and tier tables
- G spawns an elite beside the hero. T and Shift+T change what spawns, and the console says what it is
- T7–T9 elites are visibly larger, with their feet on the ground (also while sinking in lava)
- An elite takes noticeably more hits to kill. Normal monsters, the Lich, knockback, stun and the Bishop blur behave exactly as before

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Readability and rewards

### Overview

Elites are tinted, glow and are labelled. Killing one pays out.

### Changes Required:

#### 1. Tint in the entity shader (F3)

**File**: `utilities/instance_renderer.py`, `utilities/shader.py`

**Intent**: A per-instance colour mix after lighting, gated on its own strength, so only elites are affected.

**Contract**:
- `character_instance` writes the elite tint RGB into instance floats 10, 14 and 18, and the tint strength into float 22. All of them are 0 for non-elites, projectiles and the hero.
- Those are the `.w` components of `model[0]`, `model[1]` and `model[2]`, plus `model[3].w`. The packed path uses only `.xyz` of the first three rows (translation, **rotation**, scale; `shader.py:73-75`) and `model[3].xyz` for ground_y, upright and cloak. Floats 11–13 are the rotation and must stay 0.
- Silhouette instances (effect 2) use `model[3].zw` as their width direction. They are separate instances, so the strength in float 22 must be 0 for them.
- The vertex shader passes them as `v_elite_tint` / `v_elite_strength`, both read from `model[i].w`.
- The fragment shader, after the hit-flash mix and only when `v_elite_strength > 0`, mixes the texel towards the tint, preserving luminance. Strength = base (~0.35) + pulse (`0.1·sin(time·3)`). The light level doesn't matter. The hit flash still reads on top.
- Monster attribute `elite_tint_strength`, so Berserker can push it later.

#### 2. Aura light

**File**: `entities/characters/monster.py`

**Intent**: One light in the family colour under each living elite. This is the tell in dark corridors.

**Contract**: `update_eye_lights` appends one row in the family colour (radius ~110, low intensity) to `extra_lights` while the elite is living and not sinking. It must keep the existing death and splash rows, which overwrite the list.

#### 3. Elite labels

**File**: `gui/gui_elite_label.py` (new), `utilities/gui_manager.py`, `fonts/fonts.py` (font reuse only)

**Intent**: A world-anchored label: the tier numeral always, the name only near the hero.

**Contract**:
- `GuiEliteLabel(monster)` is a `GuiElement`.
- Two textures, built **once** at creation: the numeral, and "numeral + name". It must not rebuild a texture per frame. Use the runic pickup font, with alpha around 0.85.
- Screen position each frame: `monster.map_position − hero.map_position + hero screen pos`, offset above the scaled sprite top.
- The name shows when `distance < 300` px.
- It is hidden when the monster is not in far proximity, or is dead or fallen. It stays visible while the hero is cloaked.
- `GuiManager.sync_elite_labels()` runs each frame:
  - adds a label for each elite in `entity_manager.far_proximity_character_list`;
  - removes labels for elites that left or died;
  - deletes their textures (`glDeleteTextures`, as in `gui_main_text.py`).
- Labels draw after the world, with the rest of the GUI.

#### 4. Rewards

**File**: `utilities/run_state.py`, `utilities/high_scores.py`, `entities/characters/monster.py`, `utilities/entity_manager.py`

**Intent**: An elite kill is worth fighting for: a score bonus, gold and, from T5, a consumable.

**Contract**:
- `run_state.record_kill(name, elite_tier=0)` keeps `kills[name]` and adds to a new `elite_bonus` total (`KILL_WEIGHT[name] × elite_tier`, so the total is weight × (1 + tier)). The total is reset in `start_run`.
- `high_scores.compute_score(..., elite_bonus=0)` adds it. `end_run` passes it.
- The results screen shows an "Elites slain N" line if elites were killed (runic-safe text).
- `Monster.grant_elite_rewards()` is called from `count_kill`, only when all of these hold:
  - the monster is an elite;
  - `summoned_by is None`;
  - it is not an auto-kill;
  - it is not sinking. **Lava kills still pay the score but drop nothing**: the drop would land in lava.

  It drops `GOLD_COINS` with quantity `10 × tier` through `drop_item`. This needs `drop_item(..., quantity=None)` so the dropped coin stack has that amount. From T5 it also drops one random consumable from the four, as a world pickup (see §5).

#### 5. World pickups for the shop consumables

**File**: `images/items/item_images.py`, `entities/items/item.py`, `utilities/entity_manager.py` (pickup path check only)

**Intent**: The thunder stone, ward stone and invisibility elixir become droppable items. Today they are shop-only and have no world sprite (`item.py:18`). They reuse their 35×35 HUD icons and get a soft coloured glow, so no new art is needed.

**Contract**:
- `item_images.py` appends three layers to the pickable item texture array: cells 6, 7 and 8 of `images/ui/gui_consumables.png` (thunder stone, ward stone, elixir), each centred in a transparent pickable-size cell.
- New entries in `pickable_item_tex_index_map` for `THUNDER_STONE`, `WARD_STONE` and `INVISIBILITY_ELIXIR`, plus the matching count in the index map.
- `ITEM_DISPLAY_CORRECTION`: values so each icon sits on the floor like the flask (54). Replace the "shop-only" comment.
- `ITEM_LIGHT_DICT`: a small, low glow for each (radius ~90, intensity ~0.6, low height):

  | Item | Glow colour |
  |---|---|
  | Ward stone | cyan |
  | Thunder stone | yellow |
  | Invisibility elixir | white |

- Picking one up goes through the existing consumable branch of `give_item_to_player`: count +1, pickup text, HUD selection. Verify that an `Item` of these names built on the map is pickable (`is_pickable` / consumable flags) and has no animation length entry (static).

#### 6. Docs

**File**: `AGENTS.md`

**Intent**: Document the elite tint slots (instance floats 10/14/18/22, the `model[i].w` components) next to the effect-number list.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` and `tools/check_spawns.py` still pass
- py_compile of the touched modules succeeds

#### Manual Verification:

- The game starts to the main menu without shader compile errors
- Elites are tinted in the expected family colour with a soft pulse. Normal monsters, the hero and projectiles are unchanged
- An elite's aura light shows in dark areas. No light count problems in big fights (I key stats)
- Each elite shows its numeral; walking close shows its name; labels don't flicker or leak (no slowdown over a full floor)
- Killing an elite drops gold (10×tier) and from T5 a consumable. Summoned elites and lava deaths drop nothing
- Dropped thunder stones, ward stones and elixirs show their icon on the floor with a yellow, cyan or white glow, and picking one up adds it to the consumables
- The run results score includes the elite bonus

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Mobility and Assault affixes

### Overview

Swift, Anchored, Blinker, Phasing, Berserker, Volley and Repulsor. Each one changes how the player has to fight.

### Changes Required:

#### 1. Mobility

**File**: `entities/characters/monster.py`, `utilities/collision_manager.py`, `utilities/combat_manager.py`

**Intent**: Each mobility affix as a small gated behaviour.

**Contract**:
- **Swift:**
  - at construction: `speed ×1.4`, `windup ×0.7` (rank 2/3: ×1.5/×1.6 and ×0.65/×0.6);
  - `take_damage` skips the pain/stagger branch;
  - a faint dash-trail tell, using `shader_effect` 6 at low strength **only while no ability effect is active**. First check that the effect-6 path in `shader.py` works for a monster instance (it was written for the hero). If it needs hero-only data, there is no trail: the violet tint is the tell.
- **Anchored:**
  - `knockback_resistance = 0`, `is_stunnable = False`;
  - `apply_black_hole_pull` and the lava-sink start return early;
  - scale +0.1 over its tier scale;
  - no sound change.
- **Blinker:**
  - a cooldown timer (4/3.5/3 s);
  - triggers when the monster takes a ranged hit (projectile source in Phase 4; until then, any hit while the distance to the hero is over 150 px);
  - it plays `SUMMON_EFF` plus the teleport sound, goes non-colliding for 0.4 s, then sets `map_position` to a legal floor tile 60–90 px beside or behind the hero, calls `update_tile_index` and the matrix move, and plays `SUMMON_EFF` again;
  - reuse the summon-tile legality checks.
- **Phasing:**
  - a cycle timer (4 s off, 1/1.2/1.4 s on);
  - while on, `color[3]` (alpha) is 0.35 and `take_damage` returns early;
  - projectile collision skips it so bolts pass through: in `collision_manager.py:145-176`, treat it as non-colliding;
  - melee in `combat_manager.py:31` skips it.

#### 2. Assault

**File**: `entities/characters/monster.py`, `entities/projectiles/projectile.py` (spawning only)

**Intent**: Pressure affixes driven by HP thresholds, attack hooks and hit counters.

**Contract**:
- **Berserker:**
  - once, when HP drops below 50% in `take_damage`: scale ×1.15, `attack_interruption_chance = 0`, weapon cooldown ×0.6, `elite_tint_strength` up with a red pulse, and a roar (an existing monster sight/active sound);
  - the scale change keeps the feet anchored.
- **Volley:**
  - Bishop: at the hit frame, fire 2 extra magic missiles at ±15° (rank 3: 4 missiles at ±12°/±24°);
  - Ettin: when the hero is 150–350 px away and the timer (5 s) is ready, throw one spike ball (the Lich's spike-ball projectile) at the hero;
  - spawned with `Projectile(..., MONSTER)` + `put_projectile_in_matrices_and_lists`;
  - a hand-light tell row in `extra_lights` 0.3 s before.
- **Repulsor:**
  - counts melee hits taken; at 3 (rank 3: 2), resets and emits a shockwave: `SLAM_EFF` under it, a sound, and if the hero is within 120 px, `hero.apply_knockback(away, 150, heavy=True)`;
  - before Phase 4, "melee" means the caller is `combat_manager`. Pass a temporary `melee=True` kwarg there; Phase 4 replaces it with `kind`.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` passes
- py_compile of the touched modules succeeds

#### Manual Verification:

- Using G with a forced affix, each of the 7 affixes behaves as described and shows its tell
- Swift is not stunlocked by sword combos. Anchored ignores thunder stone, black-hole pull and slam knockback, and does not sink in lava
- Blinker reappears on a legal tile near the hero, never inside walls
- Phasing lets bolts pass through only while faded
- Berserker triggers once at 50%
- Bishop Volley fans hit the hero; the Ettin's spike ball works and its shards hurt
- Repulsor knocks the hero back and doesn't trap them in walls

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Damage context and Defense affixes

### Overview

`take_damage` learns where a hit came from. Bulwark, Warded and Thorns are built on it.

### Changes Required:

#### 1. Damage context (F4)

**File**: `entities/characters/monster.py`, `utilities/combat_manager.py`, `utilities/collision_manager.py`, `utilities/entity_manager.py`, `entities/projectiles/projectile.py`, `utilities/cutscene_manager.py`

**Intent**: Every hero → monster damage call says what kind of hit it is and from which direction.

**Contract**:
- `Monster.take_damage(damage, with_feedback=True, heavy=False, stagger=True, kind=None, direction=None)`.
- `kind` is one of:

  | Kind | Call sites |
  |---|---|
  | `"melee"` | combat_manager |
  | `"projectile"` | collision_manager 173/176 |
  | `"slam"` | monster.py 1005/1019/1028, collision_manager 130 |
  | `"thunder"` | entity_manager 1216 |
  | `"black_hole"` | projectile 513/553/558 |
  | `"aoe"` | projectile 635 |
  | `"auto_kill"` | cutscene_manager 126 |

- `direction` is the map-space vector from the source to the monster:
  - melee: monster − hero;
  - projectile: its travel direction;
  - slam, thunder, aoe: from the centre;
  - black hole: from the hole.
- Phase 3's temporary `melee=True` and the auto-kill heuristic are replaced by `kind`.
- `Monster.heal(amount)` clamps at `maxhealth`.

#### 2. Defense affixes

**File**: `entities/characters/monster.py`, `utilities/instance_renderer.py`, `utilities/shader.py`

**Intent**: Shields the player must out-play.

**Contract**:
- **Bulwark:**
  - in `take_damage`, if `kind in ("melee", "projectile")` and the direction's facing sector is within ±1 of `facing_direction` (sector difference mod 8), the hit is blocked: no damage, a shield sound and a small blue flash;
  - slam, thunder, black hole and aoe get through;
  - facing is not changed. It snaps toward the hero at the start of an attack (`monster.py:799`) and follows the path while chasing, so a Bulwark nearly always faces the hero. The counter-play is the alt and AoE tools (slam, thunder stone, black hole, Volatile blasts), dashing behind it during its wind-up and recovery, or pack monsters distracting it.
- **Warded:**
  - `ward_charges = 3/4/5`. Each damaging hit removes one charge instead of HP (a hit flash and a bubble flash);
  - recharges to full after 4 s without being hit;
  - the bubble renders through a generalised ward pass: `generate_ward_instance_buffer` takes a list of `(entity, charges, charges_max, rgb)`, the hero's plus every warded elite in far proximity, and `render_ward` draws N instances;
  - the shader's ward colour comes from `v_color.rgb`: the hero keeps today's colour, elites are blue;
  - **The black-hole bites (`kind="black_hole"`, no stagger) strip a charge per bite.** That is intended: many small hits counter Warded.
- **Thorns:**
  - each `kind="melee"` hit deals `hero.take_damage(1, from_monster=True)`. The ward absorbs it, and it may kill the hero;
  - rank 3 deals 2.

#### 3. Docs

**File**: `AGENTS.md`

**Intent**: Note that the ward bubble pass now draws N bubbles with per-instance colour.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` passes
- py_compile of the touched modules succeeds
- `grep -n "take_damage(" -r --include=*.py` shows a `kind=` on every monster call site (the hero's `take_damage` is separate)

#### Manual Verification:

- Bulwark blocks sword and bolt hits from the front with a clear tell, and takes damage from behind and from slam, thunder and black hole
- A warded elite shows a blue bubble; small hits strip charges; it recharges after 4 s of peace. The hero's own ward still looks and works the same
- Thorns hurts the hero on melee hits, and the ward absorbs it
- The win auto-kill on the boss floor still works

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 5: Pack and Death affixes

### Overview

Commander, Summoner, Volatile, Splinter and Undying. Elites shape the fight around them and after their death.

### Changes Required:

#### 1. Pack

**File**: `entities/characters/monster.py`, `entities/characters/ability.py`, `utilities/entity_manager.py`

**Intent**: Pack-level effects with caps.

**Contract**:
- **Commander:**
  - once per second, scans living non-elite monsters within 250 px and gives them `commanded_until = now + 1.2 s`;
  - while it is set, a monster's speed is ×1.25 and its weapon cooldown ticks ×1.25 faster. Apply this where speed and cooldown are read, not by mutating the base values;
  - on the Commander's death, monsters within 250 px get `flee_until = now + 2 s`: they move away from the hero (reusing the no-aggro / wander state) and don't attack;
  - green tell: its aura light is brighter.
- **Summoner:**
  - adds a `SUMMON_MONSTER` ability instance at construction;
  - the summon cap: count living monsters with `summoned_by is self`; if there are 3 or more, the ability doesn't fire (the cooldown still runs);
  - `use_summon_monster_ability` passes `summoner=self.monster`;
  - summons are never elites (no recursion).

#### 2. Death

**File**: `entities/characters/monster.py`, `utilities/entity_manager.py`, `entities/effect.py` (reuse only)

**Intent**: Effects on death that can be turned into a weapon or must be respected. None of them fire on `kind="auto_kill"`.

**Contract**:
- **Volatile:**
  - on death (in `count_kill`'s caller path, not during a lava sink), registers a pending blast `{pos, timer 0.8 s}` in an `entity_manager.pending_blasts` list, ticked in the per-frame update;
  - during the fuse the corpse flashes white (hit-flash pulses) with a ticking sound;
  - at 0: `ThunderWave` + `SLAM_EFF`, then 6 damage (rank 2/3: 8/10) to the hero within 180 px (`from_monster=True`) and to every living monster within 180 px (`kind="aoe"`, so it can chain into other Volatiles).
- **Splinter:** on death, `entity_manager.launch_shard_ring(pos, tile, count=12, launched_by=MONSTER)` at the corpse position.
  - `launch_shard_ring` is a new helper. It builds the ring the way `Projectile.launch_spike_shards` does today (`projectile.py:619`, `combat_manager.launch_projectile` at 20° steps) from a plain position, with no source projectile.
  - `launch_spike_shards` is changed to call it (18 shards), so there is one implementation.
- **Undying:**
  - the first time HP ≤ 0 from any `kind` except `auto_kill`, **if the hit is not an overkill** (`health > -maxhealth/2`) and not a lava sink, it enters `is_fallen`:
    - plays the death animation;
    - is not living, not collidable;
    - no `count_kill`, no death affixes, no rewards;
    - its label is hidden;
  - **An overkill (or vaporise) is a final death**: normal count, rewards and death affixes, with no rise;
  - after 2 s it rises: `health = maxhealth/2`, flags reset to living, plays the death animation backwards (or a `SUMMON_EFF` puff plus a rise sound if reversing is awkward), and sets `undying_used = True`;
  - the second death is a normal death. A lava sink or auto-kill while fallen or alive ends it at once (counted as a final death);
  - **while fallen it ignores damage, overkill and knockback until it rises**. The sites that must check `is_fallen`:
    - `take_damage`: return early before the death/overkill branch, so a fallen Bishop is never vaporised;
    - the corpse/vaporise block (`monster.py:274-281`): it must not treat a fallen monster as a corpse;
    - the `is_dead` / `is_living` guards in `apply_knockback` (`:916`), `apply_black_hole_pull` (`:958`) and `stun`;
    - black-hole targeting (`projectile.py:476`) and slam-blast targeting (`monster.py:1022`): skip fallen monsters;
    - elite label sync and the Commander scan: skip fallen monsters.
  - There are no floor-clear checks for Ettins and Bishops. The win auto-kill comes through `kind="auto_kill"`, which is always final.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` passes
- py_compile of the touched modules succeeds

#### Manual Verification:

- Commander visibly speeds up its pack; killing it makes the others flee briefly
- A Summoner never has more than 3 live summons, and its summons give no reward
- Volatile: killing it inside a pack and stepping back damages the pack; standing next to it hurts. Chained Volatiles chain
- Splinter's shard ring hurts at point-blank range
- Undying falls, rises once at half HP, and the second kill counts exactly one kill with one reward. An overkill (a vaporised Bishop) keeps it down at once
- None of the death affixes fire during the boss-floor win auto-kill

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 6: Signatures and presets

### Overview

Lich's apprentice and Time-eater make T7+ special. Named presets give recognisable elites.

### Changes Required:

#### 1. Signatures

**File**: `entities/characters/monster.py`, `utilities/run_stats.py` (use only), `entities/characters/player.py`

**Intent**: Two T7+ abilities that test the hero's whole kit.

**Contract**:
- **Lich's apprentice:**
  - at construction, adds a second weapon `Item` to `self.weapons`: `RED_ORB_SPELL` for a Bishop, `SPIKE_BALL_SPELL` for an Ettin;
  - the existing `switch_weapons` / ETA logic rotates it;
  - confirm the Ettin's attack animation can fire a ranged weapon. If it can't, the Ettin gets the spike ball through the Volley-style throw timer instead.
- **Time-eater:**
  - when its hit lands on the hero (`combat_manager.py:83` or its projectile), adds `run_stats` flat modifiers `+0.3` to `dash_cooldown` and to each owned weapon's `cooldown`, under the source tag `"time_eater:<n>"`, and schedules removal after 6 s (a list ticked in the entity_manager update);
  - stacking is capped at 3 tags;
  - all its tags are removed when the floor ends or the run restarts.

#### 2. Presets on

**File**: `utilities/elites.py`, `tools/check_elites.py`

**Intent**: About 40% of rolls take a matching preset.

**Contract**:
- `PRESET_CHANCE = 0.4`. A preset is eligible when `type` matches, `min_tier ≤ tier`, and its cost ≤ tier.
- Leftover points raise ranks as in a normal roll.
- Starting presets:

  | Name | Type | Min tier | Affixes |
  |---|---|---|---|
  | Brute | Ettin | T1 | Swift |
  | Ironhide | Ettin | T2 | Anchored |
  | Bulwark Guard | Ettin | T3 | Bulwark |
  | Powder Keg | Ettin | T2 | Volatile + Swift |
  | Raging Thorn | Ettin | T2 | Berserker + Thorns |
  | Juggernaut | Ettin | T8 | Anchored + Bulwark + Undying |
  | Warlord | Ettin | T7 | Commander + Swift + Lich's apprentice |
  | Zealot | Bishop | T1 | Volley |
  | Blinker | Bishop | T2 | Blinker |
  | Warder | Bishop | T2 | Warded |
  | Conjurer | Bishop | T4 | Summoner + Volley |
  | Archbishop | Bishop | T7 | Warded + Volley + Time-eater |

- The check asserts:
  - every preset respects the exclusions and its own cost;
  - presets appear at about 40% (±5%) among eligible rolls;
  - preset names are runic-safe.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` passes, including the preset assertions
- `tools/check_spawns.py` passes
- py_compile of the touched modules succeeds

#### Manual Verification:

- G with a forced preset spawns it under its preset name
- Lich's apprentice Bishops alternate missiles and red orbs; Ettins throw spike balls
- After Time-eater hits, the hero's dash and weapon cooldowns are visibly longer and recover after 6 s
- Floor 3 shows at most one T7+ champion

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 7: Iron Lich: capped elite summons and phases

### Overview

The boss fight uses the elite system: limited, tiered summons and two phase transitions.

### Changes Required:

#### 1. Capped elite summons

**File**: `entities/characters/ability.py`, `utilities/entity_manager.py`

**Intent**: The Lich's summons stop being farmable and become part of the puzzle.

**Contract**:
- The Lich's `SUMMON_MONSTER` uses the same `summoned_by` cap (3).
- Each summon rolls `elite` with 50% chance at a tier from `elites.boss_summon_tier_range(lich.phase)`.
- No rewards (already true through `summoned_by`).

#### 2. Phases

**File**: `entities/characters/monster.py`, `sounds/sound_player.py` (reuse only)

**Intent**: Two in-fight transitions that change how the boss plays.

**Contract**:
- `self.phase = 1` for the Iron Lich. In `take_damage`, crossing 66% and then 33% of `maxhealth` triggers `enter_phase(n)` **once each**. If one hit crosses both, both run in order.
- **Transition:**
  - 0.8 s invulnerable (`take_damage` returns early);
  - a white flash pulse and a roar (an existing Lich sound);
  - a `ThunderWave` ring at the Lich (visual only, no damage);
  - immediately summons 2 monsters, respecting the cap.
- **Phase 2:**
  - gains a Lich ward of 5 charges, drawn with the Phase 4 ward pass in purple;
  - charges absorb hits as with Warded, but they **recharge (1 charge per 2 s) only while at least one summon whose `summoned_by` is the Lich is alive**.
- **Phase 3:**
  - keeps the ward and gains Blinker (cooldown 5 s, reappears 120–180 px from the hero), so it no longer sits still.
- `GuiBossHealth` is unchanged; the ward is the visual tell.
- `entity_manager.boss` stays a single global.

### Success Criteria:

#### Automated Verification:

- `tools/check_elites.py` passes
- py_compile of the touched modules succeeds

#### Manual Verification:

- The Lich never has more than 3 summons alive; some summons are tinted elites with labels
- At 66% the Lich roars, flashes, summons 2 and gets a purple ward that only recharges while its summons live; killing the summons lets the ward run out
- At 33% it starts blinking around the hero
- The cutscene, the boss bar, the win auto-kill and the victory flow work as before

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful.

---

## Testing Strategy

### Unit Tests:

There is no test framework. The headless check scripts follow `tools/check_upgrades.py`.
- `tools/check_elites.py`:
  - budget, affix count, signature gating, exclusions, type restrictions and ranks over 2000 seeds per tier/type;
  - forced affixes and presets;
  - the depth curve and chance tables;
  - the preset rate (Phase 6);
  - runic-safe names.
- `tools/check_spawns.py`: 4-tuples, at most one elite per pack, the champion cap.

### Integration Tests:

None. The game is verified by play-testing.

### Manual Testing Steps:

The user does all play-testing.
1. On each phase, use G/T/Shift+T to spawn each new affix at tiers 1, 5 and 9, and fight it with each weapon.
2. Play a full run from floor 1. Check the elite frequency, the tier ranges, the labels, the rewards and the score.
3. On floor 4, check the Lich's summon cap, both phases and the win auto-kill.
4. Stress: floor 3 with several elites on screen. Watch the frame rate (I key) and the light count.

## Performance Considerations

- **Labels** cost one GUI draw each and are created only for elites in far proximity. Their textures are built once per elite. Measure on floor 3 with the I key.
- **Aura lights** add one light per elite, within the cap of 100.
- **Commander** scans once per second, not per frame.
- The **ward pass** batches every bubble into one draw.

## Migration Notes

- `plan_floor`'s return value changes from 3-tuples to 4-tuples. Only `entity_manager.generate_random_spawns` and `tools/check_spawns.py` read it.
- `compute_score` gains an `elite_bonus` argument with a default of 0. Old `scores.json` entries are unaffected.

## References

- Research: `context/changes/elite-monsters/research.md`
- Roadmap: `context/foundation/roadmap.md` S-05
- Debug-key pattern: `main.py:328-331` (U, O)
- Headless check pattern: `tools/check_upgrades.py`, `tools/check_spawns.py`
- Ward pass: `utilities/instance_renderer.py:541, :672`; `utilities/shader.py:438-454`
- Modifier pattern: `utilities/run_stats.py:113-131`
- Prior decisions: `context/archive/2026-12-08-gold-shop/plan.md:169` (no monster gold, now reversed for elites only); `context/archive/2026-12-07-randomized-spawns-loot/plan.md:44` (planner extensible for elites)

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Elite core, plumbing and debug keys

#### Automated

- [x] 1.1 `tools/check_elites.py` passes — c9e810f
- [x] 1.2 `tools/check_spawns.py` passes with 4-tuples — c9e810f
- [x] 1.3 py_compile of the touched modules succeeds — c9e810f

#### Manual

- [x] 1.4 Floors 1–3 print elites in the `[spawns]` line, roughly matching the chance and tier tables — c9e810f
- [x] 1.5 G spawns an elite; T and Shift+T change what spawns; the console says what it is — c9e810f
- [x] 1.6 T7–T9 elites are larger with their feet on the ground (also while sinking in lava) — c9e810f
- [x] 1.7 Elites are tougher; normal monsters, the Lich, knockback, stun and the Bishop blur are unchanged — c9e810f

### Phase 2: Readability and rewards

#### Automated

- [x] 2.1 `tools/check_elites.py` and `tools/check_spawns.py` still pass — 1632b62
- [x] 2.2 py_compile of the touched modules succeeds — 1632b62

#### Manual

- [x] 2.3 The game starts to the main menu without shader compile errors — 1632b62
- [x] 2.4 Elites are tinted in their family colour with a pulse; others are unchanged — 1632b62
- [x] 2.5 The aura light shows; no light count problems in big fights — 1632b62
- [x] 2.6 Numerals always shown, names when close; no flicker or leak — 1632b62
- [x] 2.7 Elite kills drop gold (10×tier) and from T5 a consumable; summoned elites and lava deaths drop nothing — 1632b62
- [x] 2.8 The run results score includes the elite bonus — 1632b62
- [x] 2.9 Dropped shop consumables show their icon with a coloured glow and can be picked up — 1632b62

### Phase 3: Mobility and Assault affixes

#### Automated

- [x] 3.1 `tools/check_elites.py` passes — 5723f8b
- [x] 3.2 py_compile of the touched modules succeeds — 5723f8b

#### Manual

- [x] 3.3 Each of the 7 affixes behaves as described and shows its tell — 5723f8b
- [x] 3.4 Swift not stunlocked; Anchored ignores thunder, pull and slam and doesn't sink — 5723f8b
- [x] 3.5 Blinker reappears on legal tiles only — 5723f8b
- [x] 3.6 Phasing lets bolts through only while faded — 5723f8b
- [x] 3.7 Berserker triggers once at 50% — 5723f8b
- [x] 3.8 Volley works for both types — 5723f8b
- [x] 3.9 Repulsor knocks the hero back without trapping them — 5723f8b

### Phase 4: Damage context and Defense affixes

#### Automated

- [x] 4.1 `tools/check_elites.py` passes — 981962b
- [x] 4.2 py_compile of the touched modules succeeds — 981962b
- [x] 4.3 Every monster `take_damage` call site passes `kind=` — 981962b

#### Manual

- [x] 4.4 Bulwark blocks frontal sword and bolt hits; takes damage from behind and from slam, thunder and black hole — 981962b
- [x] 4.5 Warded bubble, charge stripping and 4 s recharge work; the hero's ward is unchanged — 981962b
- [x] 4.6 Thorns hurts the hero on melee; the ward absorbs it — 981962b
- [x] 4.7 The win auto-kill still works — 981962b

### Phase 5: Pack and Death affixes

#### Automated

- [x] 5.1 `tools/check_elites.py` passes — efd5553
- [x] 5.2 py_compile of the touched modules succeeds — efd5553

#### Manual

- [x] 5.3 Commander speeds up its pack; its death makes them flee — efd5553
- [x] 5.4 Summoner capped at 3; summons give no reward — efd5553
- [x] 5.5 Volatile blast hurts the hero and monsters; chains — efd5553
- [x] 5.6 Splinter's shard ring works — efd5553
- [x] 5.7 Undying rises once; one kill and one reward on the second death; an overkill is final — efd5553
- [x] 5.8 No death affix fires during the win auto-kill — efd5553

### Phase 6: Signatures and presets

#### Automated

- [x] 6.1 `tools/check_elites.py` passes, including preset assertions — 6f0ac90
- [x] 6.2 `tools/check_spawns.py` passes — 6f0ac90
- [x] 6.3 py_compile of the touched modules succeeds — 6f0ac90

#### Manual

- [x] 6.4 G with a forced preset spawns it under its preset name — 6f0ac90
- [x] 6.5 Lich's apprentice weapons work for both types — 6f0ac90
- [x] 6.6 Time-eater lengthens the hero's cooldowns for 6 s — 6f0ac90
- [x] 6.7 Floor 3 shows at most one T7+ champion — 6f0ac90

### Phase 7: Iron Lich: capped elite summons and phases

#### Automated

- [x] 7.1 `tools/check_elites.py` passes — 9e52335
- [x] 7.2 py_compile of the touched modules succeeds — 9e52335

#### Manual

- [x] 7.3 At most 3 live summons; some are elites — 9e52335
- [x] 7.4 Phase 2 at 66%: transition, burst summon, purple ward that recharges only while summons live — 9e52335
- [x] 7.5 Phase 3 at 33%: the Lich blinks — 9e52335
- [x] 7.6 Cutscene, boss bar, win auto-kill and victory flow unchanged — 9e52335
