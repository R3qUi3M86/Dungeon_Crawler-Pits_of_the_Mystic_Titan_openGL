---
date: 2026-12-08T23:30:27+01:00
researcher: Claude (Opus 5.5)
git_commit: f8da958c6d33387bcce65432598d7d134fcc3102
branch: main
repository: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL
topic: "Gold shop: what can be bought (consumables, gear, ammo; no permanent buffs)"
tags: [research, codebase, gold-shop, economy, consumables, ammo, run-stats, upgrade-screen]
status: complete
last_updated: 2026-12-08
last_updated_by: Claude (Opus 5.5)
last_updated_note: "Added follow-up research for the user's item decisions: consumable hotkeys and cycling, invisibility elixir, ward stone, thunder stone"
---

# Research: Gold shop: what can be bought

**Date**: 2026-12-08T23:30:27+01:00
**Researcher**: Claude (Opus 5.5)
**Git Commit**: f8da958 (local `main`, 12 commits ahead of `origin/main`, so this document uses local paths instead of permalinks)
**Branch**: main
**Repository**: Dungeon_Crawler-Pits_of_the_Mystic_Titan_openGL

## Research Question

> research what items could be bought (im thinking consumables and gear and ammo only because permanent buffs are covered by floor progression). Need few interesting proposals.

## Summary

- **What the shop can sell today with no new systems:** quartz flasks, crossbow and necrolight ammo, and the two ranged weapons. Each can be granted by building an `Item((0,0), NAME)` and calling `entity_manager.give_item_to_player(item, notify=False)` (`utilities/entity_manager.py:1051-1080`). The sword is already granted this way.
- **Gear does not exist.** There is no armor, shield or charm concept, and no art for one. "Gear" that is not a permanent buff therefore has to mean one of these:
  - a **charge-based** item that is used up by hits or uses,
  - a **one-floor** item that lasts for the next floor only,
  - an **early weapon** bought before the floor where it is normally found.
- **Consumables:** only one type exists, the quartz flask. The hero keeps one selected consumable, there is no key to switch, and the HUD has only the flask icon (`gui/gui_consumable.py:15`). A second consumable type needs an extra key, a HUD icon and an effect branch in `apply_consumable_effect` (`utilities/entity_manager.py:1114`).
- **Budget per run:** about 800 gold, almost all from vases: ~130 after floor 1, ~400 after floor 2, ~250 after floor 3 (`utilities/upgrades.py:16`, `entities/level/level.py:288-297`). Prices must fit **one meaningful buy after floor 1** and **2–3 buys after floor 2**.
- **Two design conflicts to settle first:**
  1. Gold counts 1:1 toward the score at run end (`utilities/high_scores.py:15-18`, `main.py:433`), so every purchase lowers the score. Recommendation: score gold *collected*, not gold *held*.
  2. Roadmap S-04 lists "buying an extra upgrade" (`context/foundation/roadmap.md:147`). That is a permanent buff, which the user's intent excludes. "Reroll the upgrade offer" is borderline (see Open Questions).
- **Proposals:** 9 items in four groups (supplies, weapons, battle consumables, charms), with a recommended starter stock of 6. See **Proposals**.

## Detailed Findings

### What already exists and can be sold as-is

| Thing | Constant | What granting it does | Where |
|---|---|---|---|
| Quartz flask | `QUARTZ_FLASK` | +1 to the stack in `hero.consumables`; SPACE heals `floor(maxhealth * flask_heal)` (6 HP at base), 5 s cooldown | `entity_manager.py:1068-1074`, `:1114-1118`; `item.py:24`; `player.py:68` |
| Crossbow bolts / quiver | `EMERALD_CROSSBOW_BOLTS` / `_QUIVER` | +5 / +10 crossbow ammo, cap 200 | `item.py:280-283`; `entity_manager.py:1057-1058` |
| Necro small / large rune | `NECRO_SMALL_AMMO` / `NECRO_LARGE_AMMO` | +5 / +10 necrolight ammo, cap 200 | `item.py:284-285`; `entity_manager.py:1065-1066` |
| Emerald crossbow | `EMERALD_CROSSBOW` | the weapon plus 3 ammo; existing upgrade modifiers apply to it; its cards become eligible | `entity_manager.py:1055-1061`; `upgrades.py:122-125`; `main.py:378` |
| Necrolight | `NECROLIGHT` | same as the crossbow | same |
| Healing (service) | — | set `hero.health` directly, capped at `maxhealth` | `player.py:256-266` |

Notes:

- Ammo is added even when the weapon is not owned (`entity_manager.py:1063-1064`), so a player can buy ammo before buying the weapon.
- The crossbow normally appears at a fixed spot on floor 2 (`level.py:152`) and the necrolight on floor 3 (`level.py:205`). Until then, the after-floor-1 upgrade offer has only sword and hero cards.
- Bolt pickups were deliberately left scarce, because the crossbow is meant as a burst weapon (`context/archive/2026-12-03-combat-changes/plan-brief.md:43`). Cheap bolts in the shop would undo that, so bolts should be priced high or limited in stock.
- Ammo must never be set to `-1`, because `-1` means infinite (`context/archive/2026-12-03-combat-changes/plan.md:92-94`).

### Consumable system: limits for new consumable types

- **Storage:** `hero.consumables: Dict[name, Item]` plus `hero.selected_consumable` (`player.py:183, 189`). The selection is set on the first pickup and cleared when the stack is empty (`entity_manager.py:1069`, `:1090-1092`). There is no stack limit.
- **Use:** SPACE calls `main.use_consumable` (`main.py:237-239, 277-278`), then `entity_manager.use_consumable_item` (`:1083-1092`), then `apply_consumable_effect` (`:1114`).
- **Cooldown:** per type, in `CONSUMABLE_COOLDOWN_DICT` (`item.py:24`).
- **HUD:** `gui/gui_consumable.py` (`CONS_TEX0 = {QUARTZ_FLASK: 5}`, line 15) and `gui/gui_cons_counter.py`. The sheet `images/ui/gui_consumables.png` holds 5 blue swirl frames (the cooldown overlay) and the flask icon. There is no unused consumable icon.
- **Sound:** `consumable_artifact_use` (ARTIUSE.wav) exists for non-potion consumables but nothing uses it yet (`sound_player.py:338-342`).
- **Art:** the only unused item art comes from third-party ripped sheets (`images/items/146010.png`, `146013.png`, from Heretic/Hexen). Don't use them without the user's explicit OK.
- **Cost of each new consumable type:**
  - a HUD icon cell and a world sprite,
  - a `CONS_TEX0` entry and a cooldown entry,
  - an effect branch,
  - a way to select it (a cycle key, or using it from the shop screen).
- **Cheaper alternative:** an **"active item" slot on a second key**, separate from the flask, or a rule that SPACE always uses the last item bought.

### Systems the proposals would reuse

- **Slam blast** (`entities/characters/monster.py:968-995`): an ellipse around a point that damages, stuns and lightly pushes, with an effect (`SLAM_EFF`) and a sound (`play_slam_blast_sound`).
  - It is currently a `Monster` method centred on the slammed monster.
  - Centring it on the hero needs a small extraction to a function that takes a centre, a damage value and a radius.
  - This is the base for a **thunder stone** consumable.
- **Black hole** (`player.py:653-662`): `combat_manager.launch_alt_projectile(BLACK_HOLE_BALL, self.weapons[NECROLIGHT], 1)`. All of its behaviour lives in the projectile (`entities/projectiles/projectile.py:371-437`).
  - A consumable could launch it with a temporary `Item` for the necrolight weapon, so a hero without the necrolight could use it.
- **Hero damage gate** (`player.py:833-835`): `take_damage` already returns early when `is_invulnerable()`. A **ward** that absorbs N hits needs a counter check in the same place.
- **Run stats** (`utilities/run_stats.py`): `add_modifier(source, stat, weapon, flat, percent)` and `remove_source(source)`.
  - There are **no timed or per-floor modifiers.**
  - A timed potion or one-floor charm needs either:
    - a source convention (`shop:<id>`) plus removal on a timer or in `start_next_level` (`main.py:531-544`), or
    - a `remove_prefix` helper.
  - Removing a max-HP modifier clamps current health (`player.py:256-266`), so temporary items should **never touch `max_health`**.
  - The safety floors from floor-upgrade-choice apply to shop modifiers too: dash cooldown ≥ 0.5 s, pierce and black hole cost ≥ 2, charge time ≥ 0.3 s, ranged cooldown ≥ 40% of base (`context/archive/2026-12-08-floor-upgrade-choice/plan.md:40-44`).
- **Vase gold drop** (`item.py:347-351`, `:431-437`): 1–25 gold per vase. A one-floor "greed" charm would multiply it here.
- **Kills:** `run_state.kills` is incremented on monster death. An on-kill charm effect (e.g. heal) can hook the same spot. Note that the Lich's endless summons make anything on-kill farmable (`context/archive/2026-12-07-run-loop-permadeath/reviews/impl-review.md:111`), so on-kill effects should exclude summoned monsters (`monster.is_summoned`).

### Economy

- **Gold sources:** vases only (1–25 gold each, average ~13) and the rare gold-purse card (`50 + 100 × floor`, only when fewer than 3 cards are eligible). Monsters drop nothing.
- **Per floor**, with all vases broken (vase counts from `level.py:288-297` and `:262`; the gold estimates are in the comment at `upgrades.py:16`):

| Floor | Vases | Gold | Shop visit after it |
|---|---|---|---|
| 1 | 8–12 | ~130 (range 60–150) | 1st visit: one buy |
| 2 | 26–36 | ~400 (200–550) | 2nd visit: main spending |
| 3 | 16–22 | ~250 (120–320) | 3rd visit, before the boss |
| 4 (boss) | 2 fixed | ~26 | none, the run ends |

- There is **no gold counter on the HUD**; gold appears only in pickup text (`gui/gui_main_text.py:63`). Players won't know what they can afford until the shop opens, so the shop needs a gold readout, and a HUD counter would help.

### Where the shop plugs in

- The floor exit runs `check_next_level_travel` (`main.py:361-369`), then `offer_upgrade` (`main.py:371-398`), then `start_next_level`. A shop call fits right after `offer_upgrade`, on the same black fade.
- The upgrade screen picks one option and exits: `use_upgrade_button` fades out at once (`menu.py:597-605`). A shop has to differ in three ways:
  - stay open while the player buys several items,
  - update price and gold texts in place (`RunicText.set_text`),
  - grey out items the player can't afford, and close only on a Leave button or ESC.
- `RunicText` objects must be built once and reused, because their GL buffers are never freed (`utilities/runic_text.py:3`).
- **Font:** the menu font has only letters, digits, space and `. , ! ?`. Prices must be written as "60 gold" and amounts as "10 bolts"; `+`, `%`, `:`, `x` or `-` can't be used (`utilities/upgrades.py:17-18`).
- **Layout:** the screen is 1280×720 with three columns at x = −400 / 0 / 400. A vertical list of "name … price" rows, like the map-select screen (`menu.py:480+`), fits 6–8 rows.
- **Logic module:** a pure `utilities/shop.py` (stock, prices, apply functions) in the style of `utilities/upgrades.py` could be checked headlessly like `tools/check_upgrades.py`.

## Proposals

Prices are starting points, set against ~130 / 400 / 250 gold per visit. "Effort" is relative: **S** = wire up existing code, **M** = a small new hook, **L** = needs a new system (timed modifiers, extra key, or art).

### A. Supplies (things the game already has)

1. **Quartz flask** — **40 gold**, max 2 per visit. **S.** It's the only healing besides Vitality and is fully wired. After floor 1 it competes directly with everything else, which is a real choice.
2. **Ammo bundle** — **Bolt bundle**: 10 bolts for **60 gold**, 1 per visit; **Rune pouch**: 15 necro ammo for **45 gold**. **S.** Bolts cost more to keep the crossbow's burst role. Offer a bundle only when the hero owns that weapon or the weapon is also in stock.
3. **Field dressing (service)** — heal **50% of max HP** for **50 gold**, once per visit. **S.** HP does not refill between floors, so this matters. It is deliberately weaker than "heal to full", so flasks bought earlier keep their value.

### B. Weapons as gear

4. **Early weapon** — the **Emerald crossbow** is in stock after floor 1, for **120 gold**; the **Necrolight** after floors 1–2, for **200 gold**. Each comes with 10 ammo. **S** (the weapon pickup path already exists). Taken off sale once owned.
   - **Why it's interesting:** buying a weapon early unlocks its upgrade cards one floor sooner (`upgrades.py:122-125`). That gives the player a real build decision ("go crossbow from floor 2") without the shop selling a stat buff.
   - **Cost to the player:** after floor 1 it takes almost all their gold, which is the trade-off.
   - **Caveat:** the weapon still lies on its usual floor. Picking it up then is harmless, since it is already owned and only adds 3 ammo.

### C. Battle consumables (a new type, used with SPACE or a second key)

5. **Thunder stone** — **60 gold**. Throw it at your feet: a slam-blast shockwave (6 dmg in a larger ellipse, stun, push) centred on the hero. **M.** Reuses the code at `monster.py:968-995`, the effect and the sound. An emergency "get off me", useful when surrounded with any weapon.
6. **Void phial** — **80 gold**. Fires a black hole at the cursor without needing the necrolight. **M.** Reuses `launch_alt_projectile(BLACK_HOLE_BALL, …)` with a temporary necrolight `Item`. It gives sword and crossbow builds the crowd-control combo (pull, then sweep or pierce), so the player sees the necrolight's alt attack before owning the weapon.
7. **Fury draught** — **50 gold**. For 8 s: attack speed +50% on all weapons and dash cooldown at the floor of 0.5 s. **L.** Needs a timed run-stats source (`shop:fury`) removed on a timer. Must not touch `max_health`. This is the cheapest way to get a "power spike" button.

### D. Charms (gear that is used up or lasts one floor)

8. **Ward stone** — **70 gold**. Absorbs the next **3 hits** completely, then breaks. Carries across floors until used up. **M.** One counter check next to `is_invulnerable()` in `player.py:833-835`; a hit sound or flash gives feedback. It is real "gear" without being a permanent stat: armour that runs out.
9. **Greed idol** — **40 gold**, **next floor only**. Vases on that floor drop **double gold**. **M.** One flag read in the vase drop (`item.py:431-437`), cleared in `start_next_level`. An investment gamble: it pays back if the next floor has enough vases (floor 2: very likely; floor 3: probably). It is worthless before the boss floor, so don't stock it on the 3rd visit.
   - **Alternative / second charm:** **Bloodstone** — next floor only, each kill of a non-summoned monster heals 1 HP. Needs the kill hook and must exclude `is_summoned` to avoid farming the Lich.

### Recommended starter stock

**Shop v1 (6 items):**
- flask
- ammo bundle
- field dressing
- early weapon
- thunder stone
- ward stone

Together these cover healing, ammo, a build decision and two new interesting buys. Only **S/M** effort is needed, no timed-modifier system, and the only new consumable type is the thunder stone (or the ward stone, if it should be passive).

The fury draught, void phial and greed idol / bloodstone are good **v2** candidates once there is a second active slot and per-floor or timed sources.

**Stock rotation:** show ~4–5 of the pool per visit, with weapons only when unowned and the greed idol never on the last visit. That keeps visits from all looking the same, like the card offers.

## Code References

- `utilities/entity_manager.py:1051-1080` — `give_item_to_player`: the granting path for every sellable item
- `utilities/entity_manager.py:1083-1092`, `:1114-1118` — consumable use and the flask effect
- `utilities/entity_manager.py:1057-1058`, `:1065-1066` — hard-coded ammo cap of 200
- `entities/items/item.py:24` — consumable cooldowns; `:272-285` ammo amounts; `:347-351` vase gold 1–25; `:431-437` vase drop
- `entities/characters/player.py:183-193` — hero inventory (consumables, weapons, ammo, currency, upgrade_stacks)
- `entities/characters/player.py:256-266` — `apply_stats`, max-HP heal/clamp
- `entities/characters/player.py:653-662` — `fire_black_hole`
- `entities/characters/player.py:833-835` — `take_damage` invulnerability gate (ward hook)
- `entities/characters/monster.py:968-995` — `slam_blast` (thunder stone base)
- `entities/level/level.py:288-297` — per-floor spawn table (vases, flasks, ammo)
- `utilities/run_stats.py` — modifier API, stat floors; no timed modifiers
- `utilities/upgrades.py:9-18`, `:122-158` — card offer rules, gold purse, font charset note
- `main.py:361-398`, `:531-544` — floor exit → upgrade offer → next floor (shop insertion point)
- `utilities/menu.py:546-605`, `:990-1248` — upgrade screen build/show/use and the blocking menu loop
- `utilities/high_scores.py:15-18`, `main.py:433` — score includes gold held
- `gui/gui_consumable.py:15`, `images/ui/gui_consumables.png` — consumable HUD icon (flask only)

## Architecture Insights

- **Item granting:** every sellable "thing" already flows through `give_item_to_player`, so the shop shouldn't build its own inventory path. Pass `notify=False`, because `gui_manager` is `None` during the transition.
- **Stat effects:** any stat effect must go through `RunStats.add_modifier` with a `shop:` source prefix. That keeps the safety floors and `apply_stats` in charge.
- **Shop logic:** keep it pure (`shop.py`) with menu code thin, mirroring `upgrades.py`/`menu.py` from floor-upgrade-choice.

## Historical Context (from prior changes)

- `context/foundation/roadmap.md:147` — S-04 lists healing, ammo, reroll and extra upgrade. The extra upgrade conflicts with this change's intent.
- `context/archive/2026-12-08-floor-upgrade-choice/plan.md:63` — "Rerolls, buying cards, a shop: S-04."
- `context/archive/2026-12-08-floor-upgrade-choice/change.md:17-39` — the 19 shipped cards after re-tuning. Shop items must not duplicate them (e.g. no "+flask heal" or "+move speed" items).
- `context/archive/2026-12-08-floor-upgrade-choice/research.md` §4 — deferred behaviour ideas (fire dash, scavenger, shatter). These are upgrade-pool material, not shop items.
- `context/archive/2026-12-07-randomized-spawns-loot/plan.md:44, :48` — monster drops deferred "to S-04 / S-05"; vase gold (1–25) left untuned.
- `context/archive/2026-12-03-combat-changes/plan-brief.md:43` — bolts kept scarce on purpose.
- `context/archive/2026-12-03-combat-feel/change.md:14` — the user called "a single consumable (quartz flask)" a pain point. New consumable types answer this directly.
- `context/archive/2026-12-04-tunable-run-stats/plan.md:67` — ammo cap and ammo-per-pickup deliberately left as constants.

## Related Research

- `context/archive/2026-12-08-floor-upgrade-choice/research.md`
- `context/archive/2026-12-07-randomized-spawns-loot/research.md`

## Open Questions

1. **Score:** count gold *collected* (new `run_state` counter) instead of gold *held*, so shopping doesn't lower the score? (Recommended: yes.)
2. **Roadmap scope:** drop "buy an extra upgrade" from S-04, since it's a permanent buff? Is **reroll the upgrade offer** in or out? It isn't a buff, but it does strengthen builds. If it stays in, the shop must come *before* the upgrade screen, or the reroll applies to the next visit.
3. **Shop placement:** a screen between floors (cheapest: reuses the upgrade-screen pattern), or a merchant in the level?
4. **New consumables:** a second key (e.g. Q) for an "active item" slot next to the flask, or a cycle key? Which icons? A tinted flask icon or new art? Whether the GUI shader can tint per element is unverified.
5. **Monster gold drops** (deferred here from randomized-spawns-loot): add them now, so combat feeds the economy too? If so, exclude summoned monsters.
6. **Prices:** tune by playtesting. A gold counter on the HUD would help the player plan purchases.

## Follow-up Research 2026-12-08T23:55+01:00: the user's item decisions

### Decisions (user, 2026-12-08)

- **Score:** counts **gold collected**, not gold held, so shopping never lowers the score.
- **Consumables:**
  - A **cycle key** selects the active consumable; **SPACE** uses the selected one.
  - Each consumable type also has its **own hotkey**, which selects that consumable and uses it in one press.
  - **H = quartz flask.** The other hotkeys are still open; see the proposal below.
- **Dropped:** field dressing, void phial, early weapon.
- **New:** **invisibility elixir**:
  - All monsters lose aggro.
  - The hero is drawn as a see-through distortion of what's behind them, like a "predator" cloak.
  - It lasts **15 s**.
  - It breaks when the hero picks up an item, attacks, breaks a vase, or bumps into a monster.
- **Ward stone:** kept. Shown as a protective sphere or shader effect around the hero.
- **Thunder stone:** kept and made into **massive crowd control**. It launches monsters with a **heavy** knockback, and a launched monster that hits another monster launches that one heavily too (chain).
- Not discussed, so parked as v2 candidates: fury draught, greed idol, bloodstone.

**Shop stock v1:**
- quartz flask
- bolt bundle and rune pouch
- thunder stone
- ward stone
- invisibility elixir

### Consumable hotkeys and cycling

- **H is taken.** It is the debug shadow toggle (`main.py:283-284`, `toggle_shadows`), so that toggle has to move. **J** and **O** are free.
- **Keys already used:**
  - game: WASD, 1/2/3, F, SPACE, ESC
  - debug: TAB, P, L, H, I, K, U (`main.py:266-297`)
- **The mouse wheel is unused**: no `MOUSEWHEEL` or button 4/5 handler exists. It is the natural **cycle** input next to LMB/RMB.
- Proposed hotkeys, picked to be easy to remember and to avoid the keys above:

| Consumable | Key | Why |
|---|---|---|
| Quartz flask | **H** | health (user's choice); move the debug shadow toggle to **J** |
| Thunder stone | **T** | thunder |
| Ward stone | **G** | guard; R is also free |
| Invisibility elixir | **C** | cloak (**I** is the debug render-stats key) |
| Cycle selection | **mouse wheel**, or **Q** as a keyboard fallback | |

- **Storage:** `hero.consumables` is already a dict keyed by name, and `hero.selected_consumable` already exists (`player.py:183, 189`). Two things are missing:
  - **Cycling:** walk the owned types in a fixed order.
  - **A hotkey helper** that sets `selected_consumable` and calls `use_consumable_item()`. It must respect the per-type cooldown (`CONSUMABLE_COOLDOWN_DICT`, `item.py:24`).
- **Selection when a stack runs out:** today `selected_consumable` is cleared (`entity_manager.py:1090-1092`). It should move to the next owned type instead.
- **HUD:** shows only the selected consumable (`gui/gui_consumable.py`). Each new type needs an icon cell in `images/ui/gui_consumables.png` (`CONS_TEX0`). A small "other consumables" strip with counts is optional.
- **Placement:** these three are **shop-only**. They don't need a world sprite unless they should also show up as loot later.

### Invisibility elixir: what the code allows

**How aggro works today** (`utilities/monster_ai.py`, `entities/characters/monster.py`):
- A monster is `is_idle` until something wakes it:
  - line of sight within its view cone (`emit_los_particle_and_wake_up_if_player_is_seen`, `monster.py:831-846`, every ~1 s through `increment_los_emmision_timer`, `monster_ai.py:267-271`),
  - taking damage (`monster.py:782-783`),
  - the player bumping into it (`collision_manager.py:36-37`),
  - `wake_up_any_sleeping_monsters_in_far_proximity_matrix` (`entity_manager.py:1137-1140`).
- After a 0.5 s wake-up it becomes `is_roaming`, faces the hero (`monster_ai.py:273-280`) and **never goes back to idle**. There is no de-aggro code.
- Attack checks use the hero's position and line of sight directly (`monster_can_melee_attack_player` / `monster_can_range_attack_player`, `monster_ai.py:220-245`).

**What "loses all aggro" needs:**
1. On drinking: every monster in the far-proximity list resets to idle: `is_idle = True`, `is_roaming = False`, `end_pathfinding()`, `reset_obstacle_avoidance_flags()`, no pending wind-up (`is_preparing_attack = False`, `attack_decision_timer = 0`), and an attack in progress interrupted.
2. While invisible:
   - The line-of-sight wake-up returns early (one `hero.is_invisible` check in `monster.py:831`).
   - The bump wake-up in `collision_manager.py:36-37` is replaced by **breaking the cloak**.
   - The attack checks return False.
   - Monsters loaded later (far-proximity window moving) start idle anyway.
3. **Breaking it** (each is one call to `hero.break_invisibility()`):
   - Picking up an item: `give_item_to_player` (`entity_manager.py:1051`) or `player_vs_item_collision` (`collision_manager.py:185-191`).
   - Attacking: the attack start in `main.py` / `player.py`; alt attacks too (`alt_attack`, `main.py:264`).
   - Breaking a vase: `Item.smash` (`item.py:367-379`); covers walking into a vase as well.
   - Bumping a monster: `collision_manager.py:28-37`.
   - The 15 s timer running out.
   - Using another consumable: probably not, needs confirming (Open Question F2).
4. **Edge cases:**
   - Projectiles already flying still hit.
   - Black-hole bites, slam-blast and lava damage need no attack, so they don't break the cloak unless the plan says otherwise.
   - The hero is a **light source**. A walking light reveals the hero visually but not to the AI, which is fine; dim it while cloaked for consistency.
   - **The Iron Lich** fight: should invisibility work on the boss and its summons? (Open Question F1.)
   - Shadows: the hero's silhouette shadow (`render_shadows`) should fade out too, or the cloak gives itself away.

**"Predator" distortion: rendering feasibility**
- **What the renderer has:**
  - It draws straight to the back buffer: tiles, characters, items, effects, projectiles, shadows (`main.py:465-479`).
  - Depth testing and alpha blending are on (`shader.py:743-745`).
  - There are **no framebuffers or render-to-texture** anywhere: no `glGenFramebuffers` or `glCopyTex*` in the code.
- A true see-through distortion needs the colours *behind* the hero, so it needs one new step:
  1. Draw the world as now, but **skip the hero** in the character batch (alpha 0 or not added) while cloaked.
  2. After the world (before the GUI), **copy the back buffer into a screen texture** with `glCopyTexSubImage2D`. That is one 1280×720 copy per frame, only while cloaked.
  3. Draw the hero alone with a new entity-shader effect number. The fragment shader uses the hero's sprite alpha as a mask and samples the screen texture at `gl_FragCoord.xy / screenSize` plus a small offset from a time-animated noise or ripple (the `time` uniform already exists, `shader.py:144`). It adds a faint edge shimmer at the alpha borders.
  4. Depth testing still lets walls in front of the hero hide the cloak.
- **Effort:** M–L. It is the first render-to-texture in the project, needs a new sampler uniform on `entity_shader`, and needs a separate hero draw call. Rough edges: the HUD must not be in the copied texture (it isn't, because the GUI draws later), and the window size must match the copied texture.
- **Cheap fallback** if the distortion proves fiddly: draw the hero at ~15% alpha with an animated shimmer at the edges, without sampling the scene. That is S effort and still reads as "cloaked".

### Ward stone: what the code allows

- **Damage gate:** `Hero.take_damage` already returns early when `is_invulnerable()` (`player.py:833-835`). `iframe_timer` exists, but nothing sets it any more (`player.py:805-808`).
- **The ward:** a charge counter checked in the same place: `if self.ward_charges > 0: self.ward_charges -= 1; <pulse feedback>; return`.
- **The sphere visual:** a procedural effect like the black hole's ring (`blackHole(...)` in `fragment_src1`, effect 7, `shader.py:364-368`).
  - A ward "bubble" can be one effect instance that follows the hero: a soft translucent ellipse with a bright rim, flickering, and a quick flash when a hit is absorbed.
  - It needs a new effect number in the `switcher == 0` branch and a quad drawn in the effects batch, in front of and behind the hero by depth: either one quad in front with a low alpha, or two half-quads.
  - No sprite art is needed.
- **Design choices** (Open Question F3):
  - Is it an **activated** consumable (press G, the bubble appears and absorbs the next 3 hits), or **passive gear** (active from the moment it's bought)?
  - Activation fits the new hotkey system and makes it a decision in the moment, so I recommend it.
  - Should it expire after a time (e.g. 20 s) as well as after 3 hits?

### Thunder stone: what the code allows

- **Heavy launch exists:** `Monster.apply_knockback(direction, distance, heavy=True)` (`monster.py:873-897`). A heavy launch cancels the monster's attack and pathfinding; when it hits a wall or a monster, the monster **slams**: `SLAM_DAMAGE = 3`, stun, and a slam blast if the card is owned (`collision_manager.py:74-77`, `monster.py:960-966`). It can also **sink in lava** (`can_sink_in_lava`, `monster.py:997`).
- **Chain launches don't exist yet:** in `knocked_back_monster_vs_monster` (`collision_manager.py:117-124`), a monster hit by a heavy-launched monster takes slam damage and a stun but only a **light** push (`LIGHT_KNOCKBACK_PX = 20`). The user's "heavy knockback upon bump" needs a variant:
  - A launch from a thunder stone carries a **chain generation** (e.g. `launch_chain = 2`).
  - On collision, the struck monster gets `apply_knockback(direction, HEAVY_KNOCKBACK_PX * falloff, heavy=True)` with `launch_chain - 1`.
  - The chain stops at 0, so it stays finite, like the existing rule that "a light push never slams, so blasts never chain" (`monster.py:969-972`).
  - Normal sword and crossbow heavy hits keep the current light pass-on, so the thunder stone stays special.
- **The stone itself:**
  - A ring around the hero (larger than `SLAM_BLAST_RADIUS = (100, 55)`, e.g. (220, 120)).
  - Every living, non-summoned monster in it gets a small damage hit plus `apply_knockback(away from hero, HEAVY_KNOCKBACK_PX * 1.5, heavy=True)`.
  - The shockwave visual reuses `SLAM_EFF` (scaled up) and `play_slam_blast_sound`.
  - Vases in the ring smash (`item.smash`, as the black hole collapse does at `projectile.py:582`).
- **Limits:**
  - The Iron Lich is not stunnable and has knockback resistance 0.15 (`monster.py:62-63`). It barely moves and never slams, which is good for boss balance.
  - Summoned monsters ignore knockback (`monster.py:877`).

### Updated prices (starting points)

| Item | Price | Hotkey |
|---|---|---|
| Quartz flask | 40 | H |
| Bolt bundle (10) / rune pouch (15) | 60 / 45 | — |
| Thunder stone | 60 | T |
| Ward stone (3 hits) | 70 | G |
| Invisibility elixir (15 s) | 60 | C |

### Follow-up Open Questions

- **F1.** Does invisibility work in the Iron Lich fight (boss and summons)? If not, drinking it on floor 4 should be blocked or wasted.
- **F2.** Does using another consumable (flask, ward, thunder stone) break invisibility? I'd say the flask and the ward don't and the thunder stone does, since it's an attack.
- **F3.** Ward stone: activated with G (recommended) or passive from purchase? Should it also expire after a time?
- **F4.** Final hotkeys (proposed: T, G, C), and moving the debug shadow toggle from H to J.
- **F5.** Cloak visuals: try the real screen-sampled distortion first, with the ghost-alpha fallback ready, or ship the fallback first?
- **F6.** Stack limits per type (e.g. max 3 thunder stones carried)? There's no limit today.
