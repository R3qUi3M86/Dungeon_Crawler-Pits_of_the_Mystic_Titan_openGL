# Floor Upgrade Choice Implementation Plan

## Overview

When the hero leaves a floor alive, the game stops on a screen offering **3 upgrade cards**. The player picks one, and the next floor loads.

- Cards come from a list of **20 cards**: 16 stat cards and 4 behaviour cards.
- Each card is a set of `run_stats` modifiers with a fixed step per stack and a cap. The steps and caps come from the balance research, so no card ends up "the best", broken or trash, even when stacked over endless floors later.
- A **gold purse** fills any slot the list can't fill.
- Hard minimums in the stat layer and the hero code keep the K test build and the future shop (S-04) safe as well.

This is the roadmap's north star (S-03): build choices that make runs feel different.

## Current State Analysis

- `utilities/run_stats.py` resolves `(base + Σflat) × (1 + Σpercent)`, clamped only to a minimum per stat. Modifiers are source-tagged, listable and removable. There are no caps, and some minimums allow degenerate states (research §2).
- The hero's base table is built in `Hero.create_run_stats` (`entities/characters/player.py:231-241`). `apply_stats` (`:243-266`) writes the resolved values onto the attributes the game reads. Raising max HP **fully heals** (`:249-250`).
- The dash cooldown is counted from the dash start, and the i-frames last dash duration + 0.05 s (`player.py:541,559-560,573,801`). A cooldown ≤ 0.23 s gives permanent invulnerability. The minimum is 0.1 s. **Decided in plan review:** the dash gets no invulnerability at all, and its base cooldown goes 0.6 → 1.0 s.
- The charged shot has no cooldown (`player.py:618-632`). `pierce_cost` and `black_hole_cost` can reach 1, and `charge_time` can reach 0.05.
- Necrolight self-damage scales with upgrades:
  - The splash hits the hero for damage/2 (`entities/projectiles/projectile.py:520-523`).
  - The collapse hits the hero for 50% of the stored damage (`:474-484`).
- Floor transition: `main.check_next_level_travel` (`main.py:356-363`) calls `start_next_level()` once the screen is fully black, but only if the hero is alive. The win on floor 4 goes through `check_win_conditions` → `end_run` and never reaches this code.
- A blocking menu screen pattern exists: `menu.show_results()` sets a state flag, then `main.end_run` calls `menu.menu()` (`utilities/menu.py:410-452`, `main.py:389-403`). Text uses `RunicText` / `RunicButton` (`utilities/runic_text.py`). Each is built once and reused, because every `GL_wraper` leaks a VAO.
- Headless checks follow `tools/check_spawns.py`: stub the `settings` module so `utilities/constants.py` imports without opening the window.
- The hero's base values live in `player.py` / `item.py` / `projectile.py`, which can't be imported headlessly.

## Desired End State

- Leaving any floor alive (the test map included) shows the **upgrade screen** on the black fade.
  - Title: "Floor N cleared". Three cards, each with a name and stack numeral plus one or two lines of effect with before → after values.
  - The player picks with mouse or keyboard. ESC does nothing, so a pick is required.
  - The chosen card applies immediately, a `[upgrade]` line prints to the console, and the next floor loads.
- Offers follow the rules:
  - 3 different cards drawn by weight.
  - At most one behaviour card per offer.
  - Only cards for owned weapons (hero cards always eligible).
  - Never a card at its cap.
  - Empty slots become a gold purse.
- Stats can't reach a degenerate state, whatever adds the modifiers (cards, the K build, a future shop):
  - the sword dash grants **no invulnerability**; its cooldown is 1.0 s base and at least 0.5 s
  - pierce cost ≥ 2, black hole cost ≥ 2
  - charge time ≥ 0.3 s
  - a ranged weapon's cooldown ≥ 40% of its base
- Max HP cards heal by the amount gained. Necrolight self-damage stays at base values.
- The 4 behaviour cards work: black hole bites, splitting bolt, slam blast, wide finisher.
- `tools/check_upgrades.py` passes headlessly and prints the before→after table of every card at every stack.

### Key Discoveries:

- Behaviour cards fit `run_stats` as new hero stats with a neutral base (`black_hole_bite` 0, `split_bolts` 0, `slam_blast` 0, `finisher_arc` 50, `finisher_reach` 1.15). Stack counting, caps, preview text and removal then work the same for every card.
- `Monster.take_damage(damage, with_feedback=True, heavy=False)` (`entities/characters/monster.py:770`). Passing `with_feedback=False` skips the hit-stop freeze, which small ticks (bites, blasts) need.
- `Monster.slam()` (`monster.py:955-959`) handles both wall and monster slams. Monsters never heavy-launch each other, so every slam traces back to the hero.
- The piercing branch of `projectile_vs_entity_collision` (`utilities/collision_manager.py:144-148`) runs once per monster pierced. That's where "split on every hit" goes.
- `Projectile.spawn_pierce_impact` (`projectile.py:506-516`) shows how to make a zero-damage, already-disintegrating projectile for a visual-only impact. The slam blast reuses it with the necro-ball art.
- `start_swing` takes the `COMBO_STEPS` tuple (`player.py:38-40,694`). The finisher is the last step: arc 50, reach 1.15.

## What We're NOT Doing

- Fire dash, scavenger (needs a damage source on `Monster.take_damage`), shatter: deferred.
- Monster depth scaling: deferred to S-07. A note goes into the roadmap (Phase 3).
- A line-of-sight check for melee reach. Long blade is capped at 3 stacks (1.45) instead.
- Rerolls, buying cards, a shop: S-04.
- Showing the owned upgrades list on screen or in the HUD.
- Caching resolved stats. Modifier counts stay small: one card per floor.
- Saving upgrades between runs. A new run makes a fresh hero, so upgrades reset.
- Changing the K test build values. It now runs into the new minimums (its −60% dash cooldown gives 0.4, clamped to 0.5 s), which is intended.

## Implementation Approach

1. **Phase 1 (rules):** make the stat layer safe and build the card logic as a pure module that `tools/check_upgrades.py` can check over thousands of offers. Nothing visible changes yet, apart from the safety minimums, the max HP heal rule and the necro self-damage.
2. **Phase 2 (screen):** hook the screen into the floor transition using the stat cards only, so the stat balance can be play-tested.
3. **Phase 3 (behaviour cards):** add the 4 behaviour mechanics and their cards.

### Card table (the balance decisions)

Weights: linear stat 10, capped stat 8, minor 6, behaviour 6.

- A step list such as `[4, 2, 2]` gives stack 1 / 2 / 3. Linear cards repeat their last step forever.
- A card needs its weapon to be owned. The sword is always owned.

| id | Name | Needs | Modifiers per stack (flat) | Cap | Weight | Kind |
|---|---|---|---|---|---|---|
| `vitality` | Vitality | — | max_health +5 | linear | 10 | stat |
| `swift_feet` | Swift feet | — | move_speed +0.35 | 4 | 8 | stat |
| `deep_flask` | Deep flask | — | flask_heal +0.10 | 3 | 6 | stat |
| `keen_edge` | Keen edge | sword | melee_damage_bonus +1 | linear | 10 | stat |
| `flurry` | Flurry | sword | sword.attack_speed +0.45 | 4 | 8 | stat |
| `long_blade` | Long blade | sword | melee_reach +0.15 | 3 | 6 | stat |
| `fleet_dash` | Fleet dash | sword | dash_cooldown −0.15 | 2 | 8 | stat |
| `long_dash` | Long dash | sword | dash_duration +0.04 | 3 | 6 | stat |
| `heavy_bolts` | Heavy bolts | crossbow | crossbow.damage +1 | linear | 10 | stat |
| `rapid_reload` | Rapid reload | crossbow | crossbow.cooldown −0.04, crossbow.attack_speed +1.5 | 3 | 8 | stat |
| `quick_draw` | Quick draw | crossbow | charge_time −0.1 | 3 | 6 | stat |
| `thrift_quiver` | Thrift quiver | crossbow | pierce_cost −1 | 1 | 6 | stat |
| `impaler` | Impaler | crossbow | pierce_damage_mult +1 | linear | 6 | stat |
| `grave_power` | Grave power | necrolight | necrolight.damage +4 | linear | 8 | stat |
| `necro_haste` | Necro haste | necrolight | necrolight.cooldown −0.06, necrolight.attack_speed +1.5 | 2 | 6 | stat |
| `cheap_void` | Cheap void | necrolight | black_hole_cost −1 | 1 | 6 | stat |
| `slam_blast` | Slam blast | — | slam_blast [4, 2, 2] | 3 | 6 | behaviour (Phase 3) |
| `wide_finisher` | Wide finisher | sword | finisher_arc +40, finisher_reach +0.2 | 1 | 6 | behaviour (Phase 3) |
| `splitting_bolt` | Splitting bolt | crossbow | split_bolts [2, 1, 1] | 3 | 6 | behaviour (Phase 3) |
| `black_hole_bites` | Black hole bites | necrolight | black_hole_bite [2, 1, 1] | 3 | 6 | behaviour (Phase 3) |
| `gold_purse` | Gold purse | fallback only | + (50 + 100 × floor number just cleared) gold | — | — | fallback |

Why the numbers (research §1-3):
- Each step is about +25-33% of what it improves.
- Necro haste is capped at 2 and Rapid reload at 3, because the necrolight is already the strongest weapon.
- Fire-rate cards always pair a cooldown cut with attack speed, because attack speed alone is diluted by the cooldown.
- The gold purse gives 150 / 250 / 350 after floors 1 / 2 / 3, compared with ~130 / 400 / 250 gold from a floor's vases. That makes it generous, as asked.

## Critical Implementation Details

- **Timing & lifecycle:** the upgrade screen opens inside `check_next_level_travel`, after the "hero is living" check and before `start_next_level()`.
  - At that point the fade is fully black and the old floor is still loaded.
  - Cancel the crossbow charge first, as the ESC path does (`main.py:286-292`).
  - After `menu.menu()` returns, call `pause_mouse_input()` so the click that picked the card doesn't fire a shot. `start_next_level()` already resets `t_ctrl.last_time`.
- **State sequencing:** apply the card (which triggers `apply_stats`) **before** `start_next_level()`, so the new floor's GUI and weapons are built from the upgraded stats.

## Phase 1: Safe stats and card rules

### Overview

Hard minimums so no modifier can reach a degenerate state, max HP heals by the gain only, and necro self-damage stays at base. The sword dash loses its invulnerability and its base cooldown rises to 1.0 s. Plus the pure card module and its headless check. Nothing else in play changes.

### Changes Required:

#### 1. Stat minimums and preview

**File**: `utilities/run_stats.py`

**Intent**: Tighten the minimums that allow broken states, add a floor relative to the base for ranged cooldowns, and let callers preview a stat with extra modifiers without changing anything (for the before→after card text).

**Contract**:
- `STAT_RULES` minimums:
  - `dash_cooldown` (0.5)
  - `pierce_cost` (2, whole number)
  - `black_hole_cost` (2, whole number)
  - `charge_time` (0.3)
- New per-stat minimum as a fraction of the base: `cooldown` → 0.4. It applies to modified values only, so the sword's base 0 stays 0.
- New method, e.g. `preview(stat, weapon=None, extra=[(flat, percent), ...])`, returning the resolved value as if those modifiers were added. It does not mutate and does not call `on_change`.
- Update the header comment to describe the new rules.

#### 2. Hero rules

**File**: `entities/characters/player.py`

**Intent**: Three changes:
- Raising max HP heals only by the amount gained.
- The sword dash no longer grants invulnerability, and its base cooldown is 1.0 s (decided in plan review).
- A helper gives the base necro shot damage, used for self-damage.

**Contract**:
- `apply_stats`: on a max HP increase, `health += new_max - old_max` (still only while living). Update the docstring.
- `DASH_COOLDOWN` 0.6 → 1.0 (`player.py:30`); update its comment.
- The dash gives no i-frames:
  - `start_dash` no longer sets `iframe_timer` (`:560`).
  - `IFRAME_EXTRA` and the dash-attack reset of `iframe_timer` (`:710`) go.
  - `is_invulnerable()` (`:788`) stays, but nothing sets i-frames any more, so it returns False.
  - The checks that call it (`take_damage`, projectile pass-through `collision_manager.py:138`, black hole collapse `projectile.py:478`) stay as they are.
  - Update the comments that say projectiles pass through a dashing hero (`player.py:27`, `collision_manager.py:136-137`, `projectile.py:476`).
- A helper returning `stats.weapon_base[NECROLIGHT]["damage"] + stats.hero_base["ranged_damage_bonus"]` (16 at base).
- `self.upgrade_stacks = {}` (card id → stacks taken) on the hero. A new run makes a new hero, so it resets.

#### 3. Necro self-damage at base

**File**: `entities/projectiles/projectile.py`

**Intent**: The hero's own necrolight hurts the hero exactly as it does today, whatever damage upgrades were taken.

**Contract**:
- `deal_aoe_damage`: for a `PLAYER`-launched shot, the hero takes `min(aoe_damage, base_shot / 2)`. Monster shots are unchanged.
- `collapse_black_hole`: the hero's share is computed from `min(stored_damage, base_shot × feeds)` with the same falloff and ×0.5. Monsters still take the full stored damage.

#### 4. Card module

**File**: `utilities/upgrades.py` (new)

**Intent**: The card table above (stat cards only in this phase), the offer roll, applying a card, and the card text. It is pure: it imports only `random` and the weapon-name constants from `utilities.constants`, so the tool can load it with the `settings` stub.

**Contract**:
- `CARDS`: card id → name, needed weapon (None / constant name), list of modifiers `(stat, weapon, steps)`, cap (None = linear), weight, kind (`stat` / `behaviour`), and a label per modifier for the text (e.g. "Sword hits", "Reload s").
- `roll_offer(rng, stacks, owned_weapons) -> list[str]`: 3 entries:
  - Card ids drawn by weight without repeats, from eligible cards (weapon owned, not at cap), at most one `behaviour`.
  - Missing slots are `"gold_purse"`. Two purses may appear if the pool has only one card; acceptable, as it's very late endless.
- `apply_card(stats, card_id, stacks)`: adds the stack's modifiers under source `f"upgrade:{card_id}#{n}"` and returns the new stack count. The caller stores it in `hero.upgrade_stacks`.
- `describe(stats, card_id, stacks) -> (title, lines)`: title "Keen edge II" (numeral = the stack you would get); lines "Sword hits  4 → 5" from `stats.preview`. The hero-wide melee bonus is shown as the hit value (bonus + sword damage) so the number means something.
- `gold_purse_amount(floor_number)` and `describe` support for the purse ("Gold purse" / "+150 gold").
- `validate(stats)`: raises if any card names a stat or weapon the stats don't have. Call it from `Hero.create_run_stats`, so a typo fails at launch instead of on the first pick.

#### 5. Headless check

**File**: `tools/check_upgrades.py` (new)

**Intent**: Prove the balance rules without the game, the same way `check_spawns.py` does.

**Contract**:
- Stubs `settings`. Builds a `RunStats` from a **snapshot** of today's base values, with a comment naming the source lines to keep in sync.
- Exits 1 on the first broken rule:
  - `validate` passes.
  - Every stack of every card changes its value in the right direction (no step rounded away).
  - At cap (linear cards: 20 stacks) the hard minimums hold: dash cooldown ≥ 0.5, pierce/black hole cost ≥ 2, charge ≥ 0.3, ranged cooldown ≥ 40% of base.
  - Move speed ≤ 4.9 and reach ≤ 1.45 at cap.
  - The K test build values stay within the minimums.
  - Offers over 10,000 seeds for each scenario:
    - Scenarios: sword only / + crossbow / all weapons / some cards capped / everything capped.
    - Each offer has exactly 3 entries, no duplicate cards, ≤ 1 behaviour, no unowned-weapon card, no capped card.
    - `gold_purse` appears only when fewer than 3 cards are eligible.
- Prints a before→after table per card and stack, plus the offer frequency per card per scenario, for reading.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/run_stats.py utilities/upgrades.py entities/characters/player.py entities/projectiles/projectile.py tools/check_upgrades.py`
- The balance check passes: `./venv/Scripts/python.exe tools/check_upgrades.py` exits 0 (no game window opens)
- `utilities/upgrades.py` imports only standard library and `utilities.constants`: `grep -n "^import\|^from" utilities/upgrades.py`

#### Manual Verification:

- Dash: about one dash per second, and a projectile or melee hit lands during a dash (no pass-through).
- K build on: the console shows `dash_cooldown` 0.5 (clamped). Max HP 45 adds +20 current HP instead of a full heal.
- A necro ball exploding next to the hero still costs 8 HP. A fed black hole collapsing on the hero hurts as much as before.
- The check's before→after table reads sensibly: no card looks pointless or absurd.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Upgrade screen between floors

### Overview

The 1-of-3 screen in the menu, hooked into the floor transition, applying stat cards and the gold purse. After this phase the stat balance can be play-tested.

### Changes Required:

#### 1. Upgrade screen

**File**: `utilities/menu.py`

**Intent**: A new menu state that shows the offer and records the pick, following the results-screen pattern.

**Contract**:
- `upgrade_menu` flag. Texts built once (title, 3 card `RunicButton`s for names, 2 `RunicText` lines each) and reused with `set_text`.
- `show_upgrade_choice(title, cards)`, where `cards` = list of `(title, lines)`. It resets selection and highlights and sets `upgrade_menu = True`.
  - It **clears** `pause_menu`, `main_menu`, `settings_menu` and `yes_or_no_menu`. `pause_menu` stays True during play (every `menu()` exit sets it, `menu.py:916`); left set, the pause screen draws over the cards and ESC RESUMEs without a pick.
  - It **keeps `in_game` True**: unlike `show_results`, the run goes on, and the BACK/NO/YES branches read it.
- Mouse hover/click; keyboard cycles with the arrow keys and confirms with RETURN, using the existing `cycle_options_*` / `enter_selected_option` branches. Each of those checks `pause_menu` before the other states, so the `upgrade_menu` branch must not be shadowed.
- ESC: `go_back_or_quit_prompt` gets an `upgrade_menu` branch that does nothing.
- On a pick:
  - Store the index (e.g. `upgrade_choice`), then set `fade_overlay.fading_out = True` and `entering_game = True`, as `start_new_run` does (`:818-820`), but without starting a run. `menu()` then fades to black and breaks with `fading_in` True / alpha 255, so the game's usual fade-in shows the next floor.
  - Don't reuse `use_results_button`, `start_new_run` or the main-menu helpers.
  - The exit branch (`:914-920`) also clears `upgrade_menu`.
- Keep the card buttons away from the volume slider rects: clicks and LEFT/RIGHT there change the volume in any state.
- Three columns across the 1280 px screen. Font sizes are chosen so the longest name ("Black hole bites III") and value lines fit a column.

#### 2. Floor transition hook

**File**: `main.py`

**Intent**: Offer, show and apply a card whenever the hero leaves a floor alive.

**Contract**:
- New `offer_upgrade()`, called in `check_next_level_travel` right before `start_next_level()`. It:
  - cancels the charge (`hero.cancel_charge()`)
  - calls `feedback.reset()` and sets `t_ctrl.dt = 1` before `menu.menu()`. Reason: the menu's fade step is `int(5 * t_ctrl.dt)` from the **last game frame** (`fade_overlay.py:26,41`). After a hit-stop frame (dt × 0.05) the step is 0 and `menu()` would never exit.
  - does **not** check `settings.starting_new_game`. That flag stays True for the whole run, so copying the ESC path's `request_restart()` would restart the run.
  - rolls the offer from `hero.upgrade_stacks` and the owned weapons (`hero.weapons[name]` set)
  - describes the cards with `upgrades.describe`
  - calls `menu.show_upgrade_choice(f"{run_state.floor_label()} cleared", …)` then `menu.menu()` and `pause_mouse_input()`
  - applies the pick: `upgrades.apply_card` and update `hero.upgrade_stacks`, or add the purse gold to `hero.currency[GOLD_COINS]`
- Console: `[upgrade] offer: a, b, c -> picked b (Keen edge II)`.
- Uses an unseeded `random.Random()`.

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile main.py utilities/menu.py`
- The balance check still passes: `./venv/Scripts/python.exe tools/check_upgrades.py`

#### Manual Verification:

- Leaving floor 1: the screen shows 3 different hero/sword cards with sensible before→after text. Picking one with the mouse, and in another run with the keyboard, loads floor 2 without firing a shot or swinging.
- The picked card is felt on the next floor (e.g. Keen edge: Bishops die in 2 sword hits), and its numeral rises when offered again.
- Crossbow cards appear only after the crossbow is picked up; necrolight cards only after the necrolight.
- ESC on the screen does nothing. Dying during the fade still skips the screen and ends the run.
- After the pick, the screen fades to black and the next floor fades in normally (no pop-in). The floor's music plays. ESC in the next floor opens the normal pause menu.
- Starting a run on the test map and leaving it shows the screen ("Test map cleared").

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Behaviour cards

### Overview

Four mechanics that change how attacks work, as new hero stats with a neutral base, plus their cards. Also a roadmap note so S-07 picks up monster depth scaling.

### Changes Required:

#### 1. Behaviour stats

**Files**: `utilities/run_stats.py`, `entities/characters/player.py`

**Intent**: Register the behaviour stats so cards can stack them like any other stat.

**Contract**:
- `STAT_RULES` entries:
  - `black_hole_bite` (0)
  - `split_bolts` (0, whole number)
  - `slam_blast` (0)
  - `finisher_arc` (0)
  - `finisher_reach` (0.1)
- Hero base table: `black_hole_bite` 0, `split_bolts` 0, `slam_blast` 0. `finisher_arc` and `finisher_reach` come from the finisher's `COMBO_STEPS` entry (50, 1.15), not new literals.
- Update the tool's base snapshot.

#### 2. Wide finisher

**File**: `entities/characters/player.py`

**Intent**: The finisher swing uses the run-stat arc and reach instead of its table values.

**Contract**: only when the swing is `COMBO_STEPS[-1]` (the 3rd combo hit; in `choose_next_swing` (`:694`) or by identity in `start_swing`) and never for `DASH_ATTACK`, which also goes through `start_swing` (`:724`), it uses `stats.get("finisher_arc")` and `stats.get("finisher_reach")` for the arc and reach. Other steps and `DASH_ATTACK` are unchanged. With no card the values are identical to today.

#### 3. Black hole bites

**File**: `entities/projectiles/projectile.py`

**Intent**: While the hole is open, monsters in its core take periodic damage.

**Contract**:
- New `BLACK_HOLE_BITE_INTERVAL = 0.5` s and a per-hole bite timer in `update_black_hole`.
- Every interval, if `black_hole_bite > 0`, each living, non-summoned, non-sinking monster within the core distance takes `take_damage(bite, with_feedback=False, stagger=False)`. The core distance uses the collapse formula `max(BLACK_HOLE_CORE × factor, BLACK_HOLE_CORE_MIN)`.
- New `stagger=True` parameter on `Monster.take_damage` (`monster.py:770`). With `stagger=False` it applies the damage (with the recovery multiplier), wake-up and death handling, but **no** pain state, no movement stop, no attack interruption and no pain sound. Reason: a pained monster stops for ~0.33 s, so a bite every 0.5 s would keep it stuck about two-thirds of the time and play ~3 pain sounds/s in a pack. That's crowd control the card wasn't sized for. Only bites use it. Side bolts and slam blasts keep the normal stagger.
- The hero is never bitten.

#### 4. Splitting bolt (split on every hit)

**Files**: `utilities/collision_manager.py`, `entities/projectiles/projectile.py`

**Intent**: Each monster the piercing shot passes through releases a fan of side bolts at half a normal bolt's damage. The main bolt keeps flying and piercing.

**Contract**:
- In the piercing branch (`collision_manager.py:144-148`), for a `PLAYER` piercing shot with `split_bolts > 0`, spawn that many `CROSSBOW_BOLT` projectiles:
  - Launched by `PLAYER`, from the hit position.
  - Spread evenly across ±35° of the main bolt's angle (2 → ±35°; 3 → −35°/0°/+35°; 4 → −35°/−12°/+12°/+35°).
  - Damage = (crossbow damage + ranged bonus) / 2, so 1.5 at base.
- Side bolts get an `ignored_target`, the monster that released them. `projectile_vs_entity_collision` skips that character for them.
- Side bolts are normal bolts: they don't pierce and don't split again.

#### 5. Slam blast

**File**: `entities/characters/monster.py`

**Intent**: A slammed monster explodes, damaging the monsters around it.

**Contract**:
- In `slam()`, if `slam_blast > 0`, every other living, non-summoned, non-sinking monster within a (100, 55) ellipse of the slammed monster takes `take_damage(blast, with_feedback=False)`. There is no knockback, so blasts can't chain.
- The hero is never hit.
- Visual and sound: a zero-damage, already-disintegrating `NECRO_BALL` impact at the monster, the same way `spawn_pierce_impact` does it.

#### 6. Behaviour cards

**Files**: `utilities/upgrades.py`, `tools/check_upgrades.py`

**Intent**: Add the 4 behaviour cards from the card table and their text, and cover them in the check.

**Contract**:
- Labels: "Finisher arc ±50° → ±90°" + "Finisher reach 1.15 → 1.35"; "Side bolts per hit 0 → 2"; "Slam blast 0 → 4"; "Core bite 0 → 2 / 0.5 s".
- The check's offer scenarios now verify the at-most-one-behaviour rule with real behaviour cards.

#### 7. Roadmap note

**File**: `context/foundation/roadmap.md`

**Intent**: Record that S-07 (room-prefab-floors) must add monster depth scaling.

**Contract**: one new Unknown under S-07, owner user, Block: no. Text: linear cards (Vitality, Keen edge, Heavy bolts, Impaler, Grave power) are uncapped; the starting proposal is monster HP about +10% per depth in `Monster.__init__`, with damage via `base_damage` (fractional).

### Success Criteria:

#### Automated Verification:

- Touched files compile: `./venv/Scripts/python.exe -m py_compile utilities/run_stats.py utilities/upgrades.py utilities/collision_manager.py entities/characters/player.py entities/characters/monster.py entities/projectiles/projectile.py tools/check_upgrades.py`
- The balance check passes with the behaviour cards: `./venv/Scripts/python.exe tools/check_upgrades.py`
- The roadmap note exists: `grep -n "depth scaling" context/foundation/roadmap.md`

#### Manual Verification:

- Without any behaviour card, the finisher, black hole, piercing shot and slams play exactly as before.
- Wide finisher: the third combo hit catches monsters to the sides that hit 1 misses.
- Black hole bites: monsters held in the core visibly lose health during the hold, with no hit-stop stutter. A monster held for the full 4 s takes about 16. The hero standing in it takes nothing.
- Splitting bolt: a pierce through a line of monsters sprays side bolts at each hit. The main bolt keeps going. Side bolts never hit the monster that released them. The many side-bolt hits don't make the game stutter from hit-stop. If they do, side-bolt hits switch to `with_feedback=False`.
- Slam blast: a finisher launching an Ettin into a pack shows a necro-style burst and damages the pack, with no chain reaction. The hero next to it is unhurt.
- Each behaviour card appears at most once per offer, and only once its weapon is owned (slam blast always).

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Testing Strategy

### Unit Tests:

The project has no test suite. `tools/check_upgrades.py` plays that role for the pure logic:
- every card at every stack
- the hard minimums at cap
- offer rules over 10,000 seeds per scenario
- the K test build

### Integration Tests:

None automated. Per the project rule, the user does all play-testing; the agent never runs the game.

### Manual Testing Steps:

1. Run from floor 1. Pick a card on each floor exit and check the text, the immediate effect and the console line.
2. Take the same card twice (stack numeral II, numbers continue from the first stack).
3. Play a whole run to the Lich with a mix of stat and behaviour cards. Watch for any card that feels must-pick, broken or pointless, and note the console `[upgrade]` lines for tuning.
4. K build on top of picked cards: dashes no faster than one every 0.5 s, no click-spam piercing shots.

## Performance Considerations

- `resolve` walks every modifier on each `get`. With one card per floor (one or two modifiers each) the list stays short.
- Black hole bites loop over nearby monsters only every 0.5 s.
- Split bolts add at most 4 projectiles per pierced monster.
- Revisit caching only if endless runs reach hundreds of modifiers.

## Migration Notes

No saved data changes. High scores are unaffected, except that gold purse gold counts toward the score like any gold.

## References

- Research: `context/changes/floor-upgrade-choice/research.md`
- Stat layer origin: `context/archive/2026-12-04-tunable-run-stats/plan.md`
- Results screen pattern: `utilities/menu.py:396-517`, `main.py:389-403`
- Headless check pattern: `tools/check_spawns.py`
- Pierce impact pattern: `entities/projectiles/projectile.py:506-516`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Safe stats and card rules

#### Automated

- [x] 1.1 Touched files compile — 2142537
- [x] 1.2 The balance check passes — 2142537
- [x] 1.3 upgrades.py has only pure imports — 2142537

#### Manual

- [x] 1.4 The dash has no i-frames and a 1 s cooldown — 2142537
- [x] 1.5 K build respects the new minimums and the max HP heal rule — 2142537
- [x] 1.6 Necro self-damage is unchanged — 2142537
- [x] 1.7 The before→after table reads sensibly — 2142537

### Phase 2: Upgrade screen between floors

#### Automated

- [x] 2.1 Touched files compile — ce97f05
- [x] 2.2 The balance check still passes — ce97f05

#### Manual

- [x] 2.3 Floor 1 exit shows 3 cards and picking loads floor 2 without an attack — ce97f05
- [x] 2.4 The picked card is felt and its numeral rises — ce97f05
- [x] 2.5 Weapon cards appear only for owned weapons — ce97f05
- [x] 2.6 ESC does nothing; dying during the fade skips the screen — ce97f05
- [x] 2.7 The next floor fades in normally after the pick — ce97f05
- [x] 2.8 The test map exit shows the screen — ce97f05

### Phase 3: Behaviour cards

#### Automated

- [x] 3.1 Touched files compile — 8404cd0
- [x] 3.2 The balance check passes with the behaviour cards — 8404cd0
- [x] 3.3 The roadmap note exists — 8404cd0

#### Manual

- [x] 3.4 No behaviour card: combat unchanged — 8404cd0
- [x] 3.5 Wide finisher widens the third hit — 8404cd0
- [x] 3.6 Black hole bites damage the core without stutter or hero damage — 8404cd0
- [x] 3.7 Splitting bolt splits on every pierced monster without stutter — 8404cd0
- [x] 3.8 Slam blast bursts on slams, no chain, hero unhurt — 8404cd0
- [x] 3.9 Behaviour cards follow the offer rules — 8404cd0
