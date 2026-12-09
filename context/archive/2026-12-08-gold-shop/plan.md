# Gold Shop Implementation Plan

## Overview

A shop opens between floors, right after the floor-upgrade card. The player spends collected gold on supplies (quartz flasks, crossbow and necrolight ammo) and three new consumables:

- **Thunder stone**: a crowd-control shockwave with chained heavy launches.
- **Ward stone**: a bubble that absorbs 3 hits.
- **Invisibility elixir**: 15 s cloak; every monster on the floor loses track of the hero.

To support several consumable types, the hero gets mouse-wheel cycling, SPACE to use the selected consumable, and one hotkey per type that selects and uses it. The run score counts gold **collected**, so shopping never lowers it.

Roadmap S-04 (`gold-shop`). Research: `context/changes/gold-shop/research.md` (including the follow-up section).

## Current State Analysis

**Gold and score**
- Gold comes only from vase coins (1–25 each, `entities/items/item.py:351`) and the gold-purse card (`main.py:393`).
- It is never spent.
- It counts 1:1 toward the score from the amount **held** at the end of the run (`main.py:433` → `run_state.end_run` → `high_scores.compute_score`, `utilities/high_scores.py:15-18`).

**Between floors**
- `check_next_level_travel` (`main.py:361-369`) → `offer_upgrade` (`:371-398`, a blocking `menu.menu()` on the black fade) → `start_next_level` (`:531-544`).
- The upgrade screen picks one card and fades out immediately (`menu.py:597-605`).

**Consumables**
- One type exists (`QUARTZ_FLASK`) and the hero has one `selected_consumable` (`player.py:183, 189`).
- Effect: `apply_consumable_effect` (`entity_manager.py:1114-1118`).
- Cooldown per type: one Item instance per type, `CONSUMABLE_COOLDOWN_DICT` (`item.py:24`), ticked in `player.py:861-870`.
- When a stack runs out the selection is cleared (`entity_manager.py:1090-1092`).
- HUD:
  - `gui/gui_consumable.py:15` (`CONS_TEX0`).
  - `images/ui/gui_consumables.png`: 6 cells of 35×35; cell 5 is the flask, cells 1–4 are the ready-sparkle, cell 0 is blank.
  - The gui shader has no per-element tint.

**Monster AI**
- `is_idle` → LOS wake-up (`monster.py:831-846`) → `is_roaming`, which turns toward the hero 6/8 of the time (`monster_ai.py:79-92`).
- Pathfinding always targets the hero and starts on collisions (`collision_manager.py:57`, `:218`).
- Nothing ever drops aggro.
- `update_decisions` (`monster.py:449-504`) has a "hero dead" stand-down branch (`:482`) that is the template for a no-aggro state.
- Every monster on the floor lives in `entity_manager.all_monsters`; dead ones are not removed.

**Knockback**
- A heavy launch slams into walls and monsters.
- A monster struck by a heavy-launched one gets only a light push (`collision_manager.py:117-126`).
- The Iron Lich is not stunnable and has 0.15 knockback resistance (`monster.py:62-63`).

**Hero damage**
- Every loss of health goes through `Player.take_damage` (`player.py:833-859`), after the `is_invulnerable()` gate.

**Rendering**
- Per-instance effect numbers 0–7 are used; 8, 9 and 10 are free.
- The hero's `shader_effect` slot is overwritten by the dash trail (6).
- `model[3].z/.w` of character instances is unused (silhouettes only).
- No framebuffers and no texture unit other than 0.
- The draw order is `draw_sprites` (`main.py:465-479`), then `draw_gui`, then flip.

**Fonts and keys**
- The runic menu font has only letters, digits, space and `. , ! ?`.
- Keys in use: WASD, 1–3, F, SPACE, ESC; debug keys TAB, P, L, **H** (shadows), I, K, U.
- Q, E, R, J, O are free. The mouse wheel is unused.

## Desired End State

**Leaving floors 1–3**
1. After picking the upgrade card, the player sees the **shop**:
   - a gold readout;
   - a list of items, each with a price, a per-visit limit and the amount owned;
   - Leave.
2. Clicking or pressing Enter on an affordable item buys it, and the texts update in place.
3. Items that can't be bought are drawn faded: not enough gold, visit limit reached, ammo for a weapon not owned yet, ammo at the 200 cap.
4. ESC or Leave closes the shop and the next floor starts.

**Consumable keys**

| Key | Effect |
|---|---|
| SPACE | uses the selected consumable |
| Mouse wheel | cycles through the owned types |
| **H** | flask: selects it and uses it |
| **Q** | thunder stone: selects it and uses it |
| **E** | ward stone: selects it and uses it |
| **R** | invisibility elixir: selects it and uses it |

- The HUD shows the selected type's icon and count.
- An empty stack moves the selection to the next owned type.

**Thunder stone**
- Every living monster within a ring around the hero takes damage and is heavily launched away from the hero.
- A launched monster that hits another monster launches it heavily too, for up to 2 links. Then the chain stops.
- Vases in the ring smash.

**Ward stone**
- A translucent bubble with a bright rim surrounds the hero.
- It absorbs the next 3 hits from monsters, flashing on each, then disappears.
- It has no timer and carries over between floors.

**Invisibility elixir**
- For 15 s the hero is cloaked:
  - Every monster on the floor stops attacking and drops its target.
  - Monsters that were chasing keep wandering around.
  - Line of sight doesn't wake anyone.
- The cloak breaks when the hero:
  - attacks or alt-attacks (including the dash and starting a crossbow charge);
  - picks up an item;
  - smashes a vase with their own body or melee;
  - touches a monster, in either direction;
  - uses a thunder stone;
  - leaves the floor;
  - or the timer runs out.
- After it ends, wandering monsters re-aggro only when they see the hero again.
- Visual: the final version is a "predator" distortion, where the hero's silhouette bends the scene behind it. The shadow fades and the hero's lantern dims.

**Score and results**
- The score uses gold collected.
- The results screen labels it "Gold collected".

**Verification**
- The headless checks (`tools/check_shop.py`) pass.
- All touched modules compile.
- The developer play-tests each phase.

### Key Discoveries:

- `Item((0,0), NAME)` works for a consumable with no world sprite, given four things:
  - an `ITEM_DISPLAY_CORRECTION` entry (`item.py:17`, otherwise KeyError at `:54`);
  - an entry in `CONSUMABLES`;
  - an entry in `CONSUMABLE_COOLDOWN_DICT` (KeyError at `:345`);
  - the name stays out of `PICKABLES`.
  
  The sword is granted the same way (`entity_manager.py:106`).
- **Fade chaining:** a second `menu.menu()` call right after the upgrade screen fades in from black (`menu.py:1243`). The shop chains exactly like the upgrade screen.
- **Greyed-out text:** `RunicText.draw(depth, highlight, alpha)` honours alpha (`runic_text.py:46`; shader `col.a *= v_color.a`). Faded entries need no shader work.
- **Hero contact:** `collision_manager.player_vs_monster_movement_collision` (`:25-37`) runs every frame, even while the hero stands still. It catches monster-into-hero contact as well, so one hook covers "touch in either direction".
- **Wake-up paths** to guard:
  - the LOS emitter (`monster.py:831`);
  - damage (`monster.py:782`);
  - contact (`collision_manager.py:36`);
  - `wake_up_any_sleeping_monsters_in_far_proximity_matrix`, called from hero and monster attacks (`combat_manager.py:37, 63, 73, 83, 91`).
- **Vase smash paths:**
  - hero body: `collision_manager.py:192-195`, which calls `destroy_item` directly;
  - hero melee: `combat_manager.py:21-24`;
  - projectiles and knocked-back bodies: `collision_manager.py:175, 180, 208`, `projectile.py:582, 639`. These must **not** break the cloak.
- **Hero damage sources:**
  - monster melee: `combat_manager.py:80`;
  - monster projectiles: `collision_manager.py:165`;
  - AoE splash: `projectile.py:631`;
  - the hero's own black-hole collapse: `projectile.py:572`.
  
  The ward must check where the damage came from.
- **`is_summoned`** is only true during a summon's 1.5 s spawn flash (`monster.py:690-696`). It is not a "summoned monster" marker. Existing guards (knockback, slam blast) use it as "mid-flash" and so does this plan.
- **Effects** have no scale parameter and are built once (`entities/effect.py:68-72`). Effects can't carry an effectNo either (`instance_renderer.py:317, 330`). So the ward bubble gets its own small instance buffer on `charVAO`, the same way the black hole gets its own draw (`instance_renderer.py:347-364, 525-534`).
- **Hero colour channels** are all used: flash strength, charge glow, flash tint, alpha (`shader.py:93-95, 433, 458`). The cloak strength goes in the free `model[3].z`, so it coexists with the dash trail's effectNo 6.
- **Shadows** scale with `sprite.color[3] * get_shadow_factor()` (`instance_renderer.py:409, 449`). `Hero.get_shadow_factor()` returns 1 today (`player.py:400-401`).
- **Hero lantern:** `lighting.collect` re-reads `hero.light_intensity` every frame (`lighting.py:74-92`).
- **Screen copy:** the window is 1280×720 with DOUBLEBUF|OPENGL, no MSAA, no viewport changes (`settings.py:12-16`), so `glCopyTexSubImage2D` from `GL_BACK` at 1280×720 is valid. Everything binds on texture unit 0 and assumes it, so a screen texture must use unit 1 and restore unit 0.
- **Headless checks:** `tools/check_upgrades.py` shows the pattern: stub `settings`, import only pure modules, `fail()` → exit 1, print `OK`.

## What We're NOT Doing

- **Shop items:** no reroll of the upgrade offer, no "buy an extra upgrade", no permanent stat items. Roadmap S-04's wording is updated to say so.
- **Weapons:** no early weapon purchase (crossbow, necrolight).
- **Dropped item ideas:** no field dressing (heal service), void phial, fury draught or bloodstone. (The greed idol was
  added after the epilogue: 40 gold, 1 per visit, next floor's vases drop ×2 gold, sold on every visit, last one included,
  because collected gold adds to the score.)
- **Stock and inventory:**
  - No rotating or random stock: the stock is fixed, filtered only by state.
  - No carry caps on consumables: only per-visit purchase limits.
- **Monster gold drops:** no gold from monsters and no change to vase gold amounts.
- **Placement and HUD:**
  - No merchant in the level.
  - No HUD gold counter (the shop shows the gold).
  - No world spawns of the new consumables (shop only).
- **Art and visuals:**
  - No new art. Icons are recoloured copies of the flask cell.
  - No shader tint for GUI icons.
- **Cloak timing:** no cloak carry-over between floors, and no cloak timer on menu screens. The menu loop doesn't tick gameplay, so the timer doesn't run while menus are open.
- **Ward:**
  - No timer on the ward.
  - The ward doesn't absorb the hero's own black-hole collapse or necrolight splash damage.
- **Ammo:** no change to the ammo cap (200) or to pickup amounts.

## Implementation Approach

The work goes in five phases, each playable on its own and each adding its item to the shop stock:

1. **Shop core.** Score from collected gold, a pure `utilities/shop.py` (catalogue, prices, rules), `tools/check_shop.py`, and a shop screen in `menu.py` modelled on the map-select list and the upgrade screen. Stock: flask and ammo.
2. **Consumable system and thunder stone.** It proves the multi-type system with the simplest new consumable.
3. **Ward stone.** A damage-gate counter plus a procedural bubble shader.
4. **Invisibility elixir.** Gameplay plus a cheap ghost look, so the elixir can be play-tested before the risky rendering.
5. **Predator distortion.** The first screen copy in the project, isolated so it can be judged on its own.

Code conventions:
- Shop logic stays pure, like `upgrades.py`. `menu.py` and `main.py` only wrap it.
- Consumable behaviour lives where its hooks are: `entity_manager.apply_consumable_effect`, `Player`, `Monster`, `collision_manager`.
- Follow the existing module-global style.

## Critical Implementation Details

**Timing and lifecycle**
- The shop runs inside the same black-fade window as the upgrade screen. In `check_next_level_travel` the order is `offer_upgrade(...)` → `offer_shop()` → `start_next_level()`.
- Repeat `hero.cancel_charge()` and `feedback.reset(); t_ctrl.dt = 1` before the shop's `menu.menu()` call (the hit-stop workaround at `main.py:382-385`), and `pause_mouse_input()` after it.
- The old level is still loaded during the shop, so building `Item((0,0), NAME)` for purchases is safe there.
- Use `give_item_to_player(item, notify=False)`. The GuiManager is rebuilt on the next floor.

**State sequencing (thunder chain)**
- In `knocked_back_monster_vs_monster`, read `monster.knockback_vector` and `monster.knockback_chain` **before** `monster.slam()`, because `slam()` → `end_knockback()` clears them.

**State sequencing (cloak)**
- Breaking the cloak is one function, `hero.break_cloak()`. It is idempotent and does nothing when not cloaked.
- Drinking the elixir:
  1. Reset monsters first: every living monster in `all_monsters` cancels its wind-up/attack. Roaming or chasing ones switch to the searching state; idle ones stay idle.
  2. Then set the cloak timer.

**Performance**
- The distortion pass copies the 1280×720 back buffer **only while the cloak is active**. The texture is allocated once.

## Phase 1: Shop core: score from collected gold, shop screen, flask and ammo

### Overview

Gold gets a use. The score stops punishing spending. A shop screen appears after the upgrade card on floors 1–3, selling quartz flasks and ammo.

### Changes Required:

#### 1. Gold-collected score

**File**: `utilities/run_state.py`, `utilities/entity_manager.py`, `main.py`, `utilities/menu.py`

**Intent**: The score and the results screen count all gold picked up or granted during the run, whatever was spent.

**Contract**:
- `run_state.gold_collected` (reset in `start_run`) and `run_state.add_gold(amount)`.
- Called from:
  - the currency branch of `give_item_to_player` (`entity_manager.py:1076-1077`);
  - the gold-purse branch of `offer_upgrade` (`main.py:393`).
- `main.py:433` passes `run_state.gold_collected` to `end_run`.
- The results line at `menu.py:451` reads "Gold collected …".

#### 2. Pure shop module

**File**: `utilities/shop.py` (new)

**Intent**: The catalogue, prices, per-visit limits and buy rules, as pure logic working on plain values, checkable headlessly. It imports only `utilities.constants`.

**Contract**:
- `ShopItem(id, name, price, visit_limit, grants, needs_weapon=None)`, where `grants` is the item constant plus a quantity.
- `STOCK` is ordered. Phase 1 entries:

  | id | Price | Grants | Visit limit | Needs |
  |---|---|---|---|---|
  | quartz flask | 40 | 1 flask | 2 | — |
  | bolt bundle | 60 | 10 crossbow ammo | 1 | crossbow |
  | rune pouch | 45 | 15 necrolight ammo | 1 | necrolight |

- `new_visit()` returns per-visit bought counts.
- `can_buy(item_id, gold, bought, owned_weapons, ammo)` returns `(ok, reason)`. `reason` is one of `None`, `"gold"`, `"limit"`, `"weapon"`, `"full"`; `"full"` means ammo at the 200 cap.
- `buy(...)` returns the new gold and bought counts, plus what to grant. It does not grant anything itself.
- `describe(item_id, gold, bought, owned_count, reason)` returns runic-safe strings: no `+ - : % / ( )`.
- `AMMO_CAP = 200` mirrors the constant hard-coded in `give_item_to_player`. Keep them in sync.

#### 3. Shop screen

**File**: `utilities/menu.py`

**Intent**: A vertical list screen that stays open for several purchases and closes only on Leave or ESC.

**Contract**:
- A `shop_menu` flag, handled at every place listed in research:
  - globals;
  - `draw_menu_elements`, before `pause_menu`;
  - a new `show_shop(...)` that clears all other menu flags, including `pause_menu`;
  - `cycle_options_up/down`;
  - ESC → Leave in `go_back_or_quit_prompt`;
  - Enter → buy the selected entry, or leave;
  - the mouse branch, before `pause_menu`;
  - the `menu()` globals and the exit reset at `:1012-1019`.
- Texts are built once (`build_shop_texts`): a title, a gold readout, one `RunicButton` per stock entry plus a detail line (price, limit or reason, owned count), a hint, and a final `RunicButton("Leave")`.
- Faded entries are drawn with alpha around 0.4. Clicking one plays no purchase and buys nothing.
- **Callback:** `show_shop(on_buy, refresh)`, where `main` supplies the callbacks so `menu.py` stays free of game logic. Buying calls `on_buy(index)`, then refreshes all texts with `set_text`. It does not set `entering_game`. Only Leave fades out.

#### 4. Wiring and debug key

**File**: `main.py`

**Intent**: Open the shop after the upgrade card on every floor exit while the hero is alive, and provide a debug way to open it mid-floor.

**Contract**:
- `offer_shop()` builds the visit state and runs `menu.show_shop` + `menu.menu()` with the same pre/post steps as `offer_upgrade`.
- On buy it:
  - deducts `hero.currency[GOLD_COINS]`;
  - grants each flask through `Item((0,0), QUARTZ_FLASK)` + `give_item_to_player(..., notify=False)`;
  - grants ammo through one `Item((0,0), EMERALD_CROSSBOW_QUIVER)` or `Item((0,0), NECRO_LARGE_AMMO)` with `item.ammo` set to the ShopItem amount before `give_item_to_player`. `give_item_to_player` adds `item.ammo`, which Item derives from its name (5 or 10, `item.py:279-283`), so `quantity` has no effect for ammo;
  - plays a pickup sound (`sound_player.play_item_picked_sound`).
- Called in `check_next_level_travel` between `offer_upgrade(...)` and `start_next_level()`.
- Debug key **O**: `debug_shop()` adds 500 gold straight to `currency` (not to `gold_collected`), then opens the shop. Same guards and `t_ctrl.last_time` reset as `debug_upgrade`.

#### 5. Headless check

**File**: `tools/check_shop.py` (new)

**Intent**: Verify the shop rules without a window, following `tools/check_upgrades.py`.

**Contract**: checks that:
- every price and description string uses only runic-safe characters;
- `can_buy` reasons are right for not enough gold, the visit limit, a missing weapon, and ammo at the cap;
- `buy` never makes gold negative and respects limits over random sequences;
- `run_state.add_gold` + `end_run` score collected gold, not held gold.

Ends with `OK`.

#### 6. Docs

**File**: `AGENTS.md`, `context/foundation/roadmap.md`

**Intent**:
- AGENTS.md lists debug key O (shop with 500 gold).
- The roadmap's S-04 outcome drops "rerolling the upgrade choice, buying an extra upgrade" and names the shop items instead.

### Success Criteria:

#### Automated Verification:

- Shop rules check passes: `./venv/Scripts/python.exe tools/check_shop.py`
- Upgrade check still passes: `./venv/Scripts/python.exe tools/check_upgrades.py`
- Touched modules compile: `./venv/Scripts/python.exe -m py_compile main.py utilities/menu.py utilities/shop.py utilities/run_state.py utilities/entity_manager.py`

#### Manual Verification:

- After the upgrade card on floor 1, the shop appears with gold, three entries and Leave. Ammo entries are faded with "needs crossbow" / "needs necrolight" until those weapons are owned.
- Buying a flask lowers the gold, raises the owned count, and the flask works with SPACE on the next floor. The second flask in one visit works; a third is faded.
- Entries you can't afford are faded and clicking them does nothing.
- ESC and Leave both close the shop and the next floor loads normally. The fade looks the same as after the upgrade screen.
- Debug O mid-floor opens the shop with 500 extra gold, and closing it returns to play without a dt jump.
- Dying after spending gold shows the results screen with "Gold collected" equal to all gold picked up. The score doesn't drop from spending.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 2: Consumable system and thunder stone

### Overview

Several consumable types become usable through cycling and hotkeys. The thunder stone is the first new type: a massive crowd-control shockwave.

### Changes Required:

#### 1. Consumable constants and items

**File**: `utilities/constants.py`, `entities/items/item.py`

**Intent**: Register the three new consumable names now, so later phases only add behaviour.

**Contract**:
- New constants: `THUNDER_STONE`, `WARD_STONE`, `INVISIBILITY_ELIXIR`.
- `CONSUMABLES` order: flask, thunder stone, ward stone, invisibility elixir. This is also the cycle order.
- Each new name gets:
  - an `ITEM_DISPLAY_CORRECTION` entry (0);
  - a `CONSUMABLE_COOLDOWN_DICT` entry: thunder stone 1 s, ward stone 1 s, elixir 1 s.
- `CONSUMABLE_HOTKEYS`: H → flask, Q → thunder stone, E → ward stone, R → elixir.

#### 2. Selection, cycling, hotkeys

**File**: `utilities/entity_manager.py`, `main.py`

**Intent**:
- SPACE uses the selected consumable.
- The mouse wheel cycles through owned types in `CONSUMABLES` order, in both directions.
- A hotkey selects its type and uses it if owned and ready, and does nothing otherwise.
- When a stack hits 0, the selection moves to the next owned type, or `None`.

**Contract**:
- `entity_manager.select_next_consumable(step)`.
- `entity_manager.use_consumable_of(name)`: select, then `use_consumable_item()`, with the existing ready and alive checks.
- In `main.check_keyboard_events`:
  - `pygame.MOUSEWHEEL` → `select_next_consumable(-event.y)`. Don't also handle buttons 4/5.
  - K_h, K_q, K_e, K_r → `use_consumable_of`.
- Debug shadow toggle: K_h → **K_j**.

#### 3. HUD icons without new art

**File**: `images/ui/gui_images.py`, `gui/gui_consumable.py`

**Intent**: Each new type gets a distinct icon by recolouring the flask cell when images load.

**Contract**:
- `gui_images.py` copies the flask cell (`subsurface((175,0,35,35))`) three times, recolours each by swapping or rotating the RGB channels, and blits them onto a new 315×35 surface after the original 6 cells.
- `gui_consumables_index_map` becomes `[9]`.
- Colours: thunder stone yellow, ward stone blue, elixir green-violet.
- `CONS_TEX0` maps the new names to layers 6, 7, 8.

#### 4. Thunder stone effect

**File**: `utilities/entity_manager.py` (`apply_consumable_effect`), `entities/characters/monster.py`, `utilities/collision_manager.py`, `utilities/constants.py`

**Intent**:
- **Shockwave:** every living, non-sinking, not-mid-summon-flash monster within `THUNDER_RADIUS` takes `THUNDER_DAMAGE` and gets a heavy launch away from the hero with `THUNDER_KNOCKBACK_PX`, carrying chain 2.
- **Chain:** a chained flier that hits another monster passes on a heavy launch with chain − 1. Ordinary heavy hits keep today's light pass-on.
- **Vases** in the ring smash.
- **Feedback:** reuses `SLAM_EFF` and `play_slam_blast_sound`, plus a camera shake via `feedback`.

**Contract**:
- Constants: `THUNDER_RADIUS = (220, 120)` (ground ellipse), `THUNDER_DAMAGE = 3`, `THUNDER_KNOCKBACK_PX = HEAVY_KNOCKBACK_PX * 1.5`, `THUNDER_CHAIN = 2`.
- `Monster.knockback_chain` (init 0, cleared in `end_knockback`).
- `apply_knockback(direction, distance, heavy=False, chain=0)`.
- `knocked_back_monster_vs_monster`: if `monster.knockback_chain > 0`, then `struck.apply_knockback(direction, THUNDER_KNOCKBACK_PX, True, chain=monster.knockback_chain - 1)` instead of the light push. Slam damage and stun stay as today.
- The ring uses the squashed-distance test from `projectile.py:546-548`.
- The vase loop follows `projectile.py:579-582`.

#### 5. Shop stock

**File**: `utilities/shop.py`

**Contract**: add thunder stone: price 60, visit limit 2.

#### 6. Docs

**File**: `AGENTS.md`

**Intent**: Keep the key list current:
- Gameplay: SPACE uses the selected consumable, the mouse wheel cycles, H / Q / E / R select and use flask / thunder stone / ward stone / invisibility elixir.
- Debug: J toggles shadows (H no longer does).

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe tools/check_shop.py` passes (with the new entry)
- `./venv/Scripts/python.exe tools/check_upgrades.py` passes
- Touched modules compile: `./venv/Scripts/python.exe -m py_compile main.py utilities/entity_manager.py utilities/collision_manager.py entities/characters/monster.py entities/items/item.py images/ui/gui_images.py gui/gui_consumable.py utilities/constants.py`

#### Manual Verification:

- Owning a flask and a thunder stone: the wheel switches the HUD icon both ways, and SPACE uses the shown one.
- H always drinks a flask, even when the thunder stone is selected, and leaves the flask selected. Q does the same for the thunder stone. Hotkeys for types you don't own do nothing.
- Using the last of a type moves the HUD to the next owned type.
- J toggles shadows; H no longer does.
- The thunder stone among a group of Ettins:
  - they fly outward;
  - one thrown into another launches it heavily, and that one hits a third, but the chain stops after 2 links;
  - monsters slammed into walls take slam damage and are stunned;
  - vases in the ring break.
- Normal sword heavy hits still give only a light push to a struck monster.
- The Iron Lich barely moves when hit by the thunder stone.
- Icons for the three new types look distinct from the flask.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 3: Ward stone

### Overview

E raises a bubble that absorbs the next 3 hits from monsters, shown as a procedural shader bubble.

### Changes Required:

#### 1. Ward gameplay

**File**: `entities/characters/player.py`, `utilities/entity_manager.py`, `utilities/combat_manager.py`, `utilities/collision_manager.py`, `entities/projectiles/projectile.py`

**Intent**:
- Using a ward stone sets `hero.ward_charges = WARD_CHARGES` (3). Using another one while active refills to 3; charges don't add up.
- A hit from a monster source consumes a charge instead of health:
  - no health loss, no pain state, no combo reset;
  - a bubble flash and an absorb sound (reuse an existing impact or artifact sound).
- At 0 charges the bubble disappears.
- Self-damage (own black-hole collapse, own necrolight splash) goes through the ward unchanged.

**Contract**:
- `Player.take_damage(damage, from_monster=True)`. The ward check comes right after `is_invulnerable()`.
- Callers pass `from_monster=False` at the self-damage sites:
  - `projectile.py:572`;
  - `projectile.py:631` when `launched_by == PLAYER`.
- Knockback that comes with an absorbed hit still applies.
- `ward_charges` lives on the persistent hero, so it carries across floors. It resets only on a new run, because the hero is recreated.

#### 2. Bubble rendering

**File**: `utilities/instance_renderer.py`, `utilities/shader.py`, `utilities/entity_manager.py`, `main.py` (`draw_sprites`)

**Intent**:
- While `ward_charges > 0`: a translucent ellipse around the hero with a bright, slowly flickering rim.
- It brightens briefly when a hit is absorbed, and its fill thins as charges drop.
- Unlit, no sprite art.

**Contract**:
- **Buffer:** a one-instance `ward_inst_buffer`, built after the hero in `update_all_objects_in_far_proximity`, drawn on `charVAO`:
  - object type 1;
  - centred offset (y = 0), positioned at the hero's centre;
  - scale about 1.4× the hero's footprint;
  - depth = hero depth + 0.5.
- **effectNo 8:** `.x` opacity/charges, `.y` absorb-flash 0..1. Time comes from the existing `time` uniform.
- **Draw:** a new `render_ward()` called after `render_shadows()`, with `glDepthMask(GL_FALSE)` and restored afterwards.
- **Shader:** effect 8 is a procedural branch in `fragment_src1` (`switcher == 0`) that **returns before** the shared `texture(s_texture…)`/alpha-map discard path, modelled on effect 3 (oval) and effect 7 (ring).
- **Flash:** the absorb flash decays on a hero timer, ticked in `Player.update`.

#### 3. Shop stock

**File**: `utilities/shop.py`

**Contract**: add ward stone: price 70, visit limit 1.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe tools/check_shop.py` passes
- Touched modules compile: `./venv/Scripts/python.exe -m py_compile utilities/shader.py utilities/instance_renderer.py entities/characters/player.py entities/projectiles/projectile.py utilities/entity_manager.py main.py`

#### Manual Verification:

- The game starts with no shader compile error (the developer launches it; per the project's testing rule, no automated run).
- E with a ward stone shows the bubble. Three Ettin hits flash the bubble without losing HP and without a pain stagger. The fourth hit hurts.
- Bishop missiles and Lich spells are absorbed too.
- Your own black-hole collapse and necrolight splash still hurt through the ward.
- The bubble stays through a floor transition with the same number of charges left.
- The bubble draws around the hero without hiding the hero. Walls in front of the hero still cover the bubble, or it reads acceptably.
- Pressing E again while the ward is active refills it to 3 charges.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 4: Invisibility elixir: gameplay and ghost look

### Overview

R cloaks the hero for 15 s. Every monster on the floor drops its target: chasers keep wandering, nobody wakes from line of sight, nobody attacks. The cloak breaks on the user's list of triggers. The hero looks like a faint shimmering ghost.

### Changes Required:

#### 1. Cloak state

**File**: `entities/characters/player.py`, `utilities/entity_manager.py`, `utilities/constants.py`

**Intent**: The hero carries a cloak timer. Drinking resets every monster on the floor, then starts the cloak. Breaking it stops the cloak and nothing else: monsters stay searching until they see the hero.

**Contract**:
- `INVISIBILITY_SECONDS = 15`.
- `hero.cloak_timer` and `hero.is_cloaked()`.
- `hero.break_cloak()`: idempotent; plays an existing artifact or blur sound when a cloak actually ends.
- The timer ticks in `Player.update` and doesn't tick while `cutscene_manager.playing_cutscene`.
- **Reset on drinking:** `entity_manager.drop_all_aggro()` walks `all_monsters`, filtered to living, not sinking, not dead. For each monster:
  1. Read `was_idle = ai.is_idle` **first**.
  2. Cancel the wind-up and attack (`is_preparing_attack = False`, `attack_decision_timer = 0`, `interrupt_attack()` if attacking).
  3. Call `end_pathfinding()`, `reset_obstacle_avoidance_flags()`.
  4. If not `was_idle`, set `ai.is_searching = True`. Idle monsters stay idle.

  Don't write `is_roaming`: `end_pathfinding` and `reset_obstacle_avoidance_flags` set it back to True (`monster_ai.py:207, :212`), and so do knockback, deactivation and avoidance. `is_searching` is the only gate.
- **Floor change:** `start_next_level` calls `break_cloak()`.

#### 2. Searching AI state and cloak guards

**File**: `utilities/monster_ai.py`, `entities/characters/monster.py`, `utilities/collision_manager.py`, `utilities/entity_manager.py`, `entities/characters/ability.py` (only if needed)

**Intent**:
- **Searching monsters wander:** random direction changes like idle monsters, but they keep walking. No pathfinding, no abilities, no attacks.
- **Hero-aware code is silenced** while the hero is cloaked. This includes monsters summoned during the cloak and monsters that come into range later:
  - LOS wake-up;
  - attack checks;
  - pathfinding starts;
  - hero-relative obstacle avoidance;
  - the wake-ups in `wake_up_any_sleeping_monsters_in_far_proximity_matrix`.
- **After the cloak ends:** searching monsters keep wandering, and the LOS emitter runs for them again. When it fires they go through the normal wake-up into `is_roaming`.

**Contract**:
- New `Ai.is_searching` flag.
- In `Monster.update_decisions`, a new branch placed before the attack check (`monster.py:488`) handles `hero.is_cloaked() or ai.is_searching`:
  - searching monsters walk in random directions;
  - the LOS emitter runs only when the hero isn't cloaked;
  - idle monsters keep the existing idle branch.
- `monster_can_melee_attack_player` / `monster_can_range_attack_player` return False while cloaked.
- The pathfinding starts at `collision_manager.py:57, :218` are skipped while cloaked or searching.
- `Ai.direction_change` checks `is_searching` **before** its `is_roaming` branch (`monster_ai.py:79-92`, which faces the hero 6 times out of 8) and picks a random sector. It never enters the final-approach branch (`:101-103`) while searching.
- The hero-relative avoidance helpers (`change_to_parallel_direction` / `set_avoidance_direction_sector`, `:133-167`) pick a random side while searching. `adjust_monster_movement_vector`/`avoid_obstacle` otherwise run as today.
- The same gate applies while the hero is cloaked, for monsters that aren't searching (e.g. ones woken by the thunder stone's damage just before it broke the cloak).
- `Monster.take_damage` waking an idle monster is unchanged. Only thunder-stone damage can happen while cloaked, and that already breaks the cloak.
- `increment_waking_up_timer` clears `is_searching`.

#### 3. Break triggers

**File**: `main.py`, `utilities/collision_manager.py`, `utilities/combat_manager.py`, `entities/items/item.py` or `utilities/entity_manager.py`

**Intent**: Every break condition the user chose calls `hero.break_cloak()`. Nothing else does.

**Contract**: hook points:

| Trigger | Hook |
|---|---|
| LMB attack start | `main.get_player_mouse_input` (`main.py:171-178`) |
| Swap follow-up | `switch_weapon` → `follow_up_with` (`main.py:197-199`) |
| RMB alt attack | `main.alt_attack` (`main.py:225-235`): covers the dash, crossbow charge start and black hole |
| Item pickup | `give_item_to_player` when `notify=True` |
| Vase broken by the hero's body | `collision_manager.py:192-195` |
| Vase broken by the hero's melee | `combat_manager.py:21-24`; already covered by the attack start |
| Hero–monster contact | `collision_manager.py:33` |
| Thunder stone use | `apply_consumable_effect` |

Not hooked:
- projectile or knocked-back-body vase breaks (`collision_manager.py:175, 180, 208`, `projectile.py:582, 639`);
- flask and ward use;
- the hero being hit by a projectile already in flight.

#### 4. Ghost look

**File**: `entities/characters/player.py`, `utilities/instance_renderer.py`, `utilities/shader.py`

**Intent**:
- **Hero sprite:** drawn at low alpha with an animated shimmer at its alpha edges.
- **Shadow:** fades out.
- **Lantern:** dims to about 30%.
- **Ending:** all of it eases back over about 0.3 s.

**Contract**:
- **Cloak strength:** 0..1 with a short ease, passed in the character instance's free `model[3].z`. It is read in the vertex shader as a new varying, so it coexists with the dash trail's effectNo 6.
- **Shader:** the fragment shader applies the ghost after the texel is computed, for object type 1 when the cloak strength is > 0. It lowers alpha and adds the edge shimmer using `time`.
- **Draw:** the ghost hero is drawn in a late pass with depth writes off, so items, effects and projectiles behind the hero aren't cut out. This means the hero is skipped from the character batch while the cloak strength is > 0 and drawn alone after `render_shadows()` (and before `render_ward()`). Phase 5 reuses this pass.
- **Shadow:** `Hero.get_shadow_factor()` returns `1 - cloak strength`.
- **Lantern:** `light_intensity` = base × (1 − 0.7 × strength). Store the base value.

#### 5. Shop stock

**File**: `utilities/shop.py`

**Contract**: add invisibility elixir: price 60, visit limit 1.

### Success Criteria:

#### Automated Verification:

- `./venv/Scripts/python.exe tools/check_shop.py` passes
- Touched modules compile: `./venv/Scripts/python.exe -m py_compile main.py utilities/monster_ai.py entities/characters/monster.py entities/characters/player.py utilities/collision_manager.py utilities/combat_manager.py utilities/entity_manager.py utilities/instance_renderer.py utilities/shader.py`

#### Manual Verification:

- Being chased by Ettins and a Bishop, R makes them stop attacking and wander around instead of freezing. None of them attack during the 15 s.
- Idle monsters you walk past in plain sight while cloaked don't wake.
- After the timer ends, wandering monsters re-aggro only when they see you.
- A searching monster that is knocked back, bumps into a wall or another monster, or leaves and re-enters the update range keeps wandering. It doesn't turn toward the hero.
- A monster you fled from earlier, out of range when you drank, doesn't chase when you meet it while cloaked.
- Each trigger breaks the cloak at once:
  - attacking;
  - dashing;
  - starting a crossbow charge;
  - picking up a coin;
  - walking into a vase;
  - bumping into an Ettin;
  - an Ettin walking into you while you stand still;
  - using a thunder stone.
- None of these break the cloak:
  - a bolt fired before drinking that breaks a vase;
  - drinking a flask;
  - raising the ward.
- Leaving the floor while cloaked: the next floor starts uncloaked.
- The Iron Lich and its summons also lose track while you're cloaked.
- The ghost hero looks faint and shimmering, the shadow fades, and the lantern dims.
- Items and projectiles behind the hero aren't cut out.
- The dash trail still works when the dash is used right after drinking (it breaks the cloak).

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful before proceeding to the next phase.

---

## Phase 5: Predator distortion

### Overview

The ghost look is replaced by a screen-sampled distortion: the hero's silhouette bends the scene behind them, with a faint shimmering edge.

### Changes Required:

#### 1. Screen texture

**File**: `utilities/shader.py`, `utilities/instance_renderer.py`

**Intent**: A 1280×720 RGBA `GL_TEXTURE_2D` with linear filtering and clamp to edge, allocated once.

**Contract**:
- **Shader:** a new `uniform sampler2D screenTex` in `fragment_src1`, set to unit 1 in `prepare_GL_env`.
- **Copy:** `instance_renderer.capture_screen()` binds the texture on `GL_TEXTURE1`, calls `glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0,0, 0,0, screen_width, screen_height)` and **restores `glActiveTexture(GL_TEXTURE0)`**.

#### 2. Distortion pass

**File**: `utilities/shader.py`, `utilities/instance_renderer.py`, `main.py` (`draw_sprites`)

**Intent**: While the cloak strength is > 0, after `render_shadows()`:
1. Capture the screen.
2. Draw the hero alone with effectNo 10 (the ghost pass from Phase 4 becomes this pass).

The fragment shader:
- uses the sprite's alpha as a mask;
- samples `screenTex` at `gl_FragCoord.xy / vec2(screen size)` plus a small time-animated ripple offset, scaled by cloak strength;
- adds a thin bright edge shimmer.

**Contract**:
- Depth test on, depth writes off, so walls in front still hide the hero.
- The hero is still skipped from the character batch while cloaked (from Phase 4).
- When the cloak strength eases out, it blends from the distortion back to the normal sprite.
- The Phase 4 ghost branch (effect 9 / alpha path) stays as the fallback: a module constant `CLOAK_DISTORTION = True` switches between them.

#### 3. Docs

**File**: `AGENTS.md`

**Intent**: The rendering-pipeline section mentions:
- the screen texture (`screenTex`, texture unit 1, copied only while cloaked; all other code assumes unit 0);
- the late one-instance passes (cloaked hero, ward bubble) and effect numbers 8–10;
- the `CLOAK_DISTORTION` switch.

### Success Criteria:

#### Automated Verification:

- Touched modules compile: `./venv/Scripts/python.exe -m py_compile utilities/shader.py utilities/instance_renderer.py main.py`
- `./venv/Scripts/python.exe tools/check_shop.py` passes

#### Manual Verification:

- While cloaked, the hero shows as a rippling see-through distortion of the floor and walls behind them, with a faint edge. It reads as a "predator" cloak.
- Walls in front of the hero still hide the cloaked hero.
- The screen shake during a cloak doesn't shift the distortion away from the hero.
- No colour or texture glitches elsewhere after cloaking (the texture unit was restored): menus, HUD and all sprites look normal.
- The frame rate stays playable while cloaked (check with I).
- Setting `CLOAK_DISTORTION = False` brings back the ghost look.

**Implementation Note**: After completing this phase and all automated verification passes, pause here for manual confirmation from the human that the manual testing was successful.

---

## Testing Strategy

### Unit Tests:

The project has no test suite. `tools/check_shop.py` is the headless check, in the style of `tools/check_upgrades.py`. It covers:
- runic-safe strings;
- `can_buy` reasons (gold, limit, weapon, full);
- no negative gold over random purchase sequences;
- visit limits;
- collected-gold scoring through `run_state`.

### Integration Tests:

None automated. The game needs a window and GL. Per the project rule, the developer play-tests.

### Manual Testing Steps:

1. Use debug O on floor 1 to fill gold. Buy everything available and check faded states and counts.
2. Clear floor 1 normally: upgrade card, then shop, then floor 2. Check the fade chain.
3. On floor 2 (crossbow owned), buy bolts at the next shop. Check that bolts are refused at the 200 cap.
4. Thunder stone in a crowd near walls, lava and vases.
5. Ward stone against melee, missiles, Lich spells and your own black-hole collapse.
6. Invisibility: the full list of break triggers and non-triggers. Cloak on the boss floor.
7. Die after shopping: the results screen shows collected gold and the score isn't reduced.

## Performance Considerations

- The screen copy (1280×720) runs only while cloaked. The texture is allocated once.
- `drop_all_aggro` walks `all_monsters` once per drink.
- The ward and cloaked-hero passes add at most one or two one-instance draws per frame.

## Migration Notes

No saved data changes. `high_scores` stores only score numbers, so the meaning of gold in older entries (gold held) differs slightly from new ones (gold collected). This is acceptable for a hobby leaderboard.

## References

- Research: `context/changes/gold-shop/research.md`
- Upgrade screen pattern: `utilities/menu.py:546-605`, `main.py:371-398`
- Vertical list pattern: `utilities/menu.py:480-519`
- Black-hole separate draw: `utilities/instance_renderer.py:347-364, 525-534`
- Slam / knockback: `entities/characters/monster.py:873-995`, `utilities/collision_manager.py:64-126`
- Headless check pattern: `tools/check_upgrades.py`

## Implementation addendum

The build was play-tested and kept these deviations from the phases above (recorded at the implementation review, `reviews/impl-review.md`).

**Shop**
- Every stock entry has `visit_limit = None` (unlimited). This replaces the planned limits of 2/2/1/1/1/1. `check_shop.py` still checks the limit rule on a temporary limited entry.

**Thunder stone (Phase 2–3)**
- `THUNDER_RADIUS = (360, 198)`, not (220, 120).
- Each monster in the ring is launched to the ring's edge plus `THUNDER_OVERSHOOT_PX`. `THUNDER_KNOCKBACK_PX` is used only for chained launches.
- A flash stuns every monster with line of sight to the hero (`THUNDER_FLASH_STUN_SECONDS`) and wakes the idle ones.
- Enemy projectiles in the ring are repelled (`Projectile.repel`).
- Feedback: a `ThunderWave` refraction shockwave (effect 9, `entities/effect.py`, from a screen copy) and a trimmed, boosted thunder sound. These replace the planned SLAM_EFF and slam-blast sound.

**Art**
- The thunder stone and ward stone have their own icons in `images/ui/gui_consumables.png` (cells 6 and 7). This goes against "No new art". Only the invisibility elixir is still a recoloured flask (cell 8).

**Ward bubble (Phase 3)**
- Drawn on `shadowVAO` with `TYPE_SHADOW`, its centre 34 px above the hero's ground point (`WARD_TEMPLATE`), not on `charVAO` as type 1 at offset y = 0. The rest is as planned: procedural, unlit, effect 8, depth writes off, after the shadows.

**Invisibility elixir (Phase 4)**
- While the hero is visible, a searching monster also wakes when it is hit or touched. The waking-up timer resets after each wake-up.
- A wake-up that ends while the hero is cloaked leaves the monster searching.
- The floor exit breaks the cloak silently.
- Hero attacks also break the cloak where they fire (`combat_manager` melee, ranged and alt-projectile functions), so a swing or charge started before drinking still reveals the hero.
- Consumables can't be used during the boss cutscene.

**Predator distortion (Phase 5)**
- The screen texture and `capture_screen()` were built in Phase 3 for the thunder wave. It is copied while a wave plays or while the hero is cloaked.
- No effect 10. The cloak strength rides in the hero instance's `model[3].z` (`v_cloak`), so it coexists with the dash trail. A `CLOAK_DISTORTION` constant injected into the shader picks the distortion or the ghost look.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Shop core: score from collected gold, shop screen, flask and ammo

#### Automated

- [x] 1.1 Shop rules check passes: `tools/check_shop.py` — ab358a2
- [x] 1.2 Upgrade check still passes: `tools/check_upgrades.py` — ab358a2
- [x] 1.3 Touched modules compile — ab358a2

#### Manual

- [x] 1.4 Shop appears after the upgrade card with gold, entries and Leave; ammo faded until the weapon is owned — ab358a2
- [x] 1.5 Buying a flask works; visit limit of 2 enforced — ab358a2
- [x] 1.6 Unaffordable entries faded and inert — ab358a2
- [x] 1.7 ESC/Leave close the shop; next floor loads; fade matches the upgrade screen — ab358a2
- [x] 1.8 Debug O opens the shop with 500 gold without a dt jump — ab358a2
- [x] 1.9 Results show "Gold collected" and spending doesn't lower the score — ab358a2

### Phase 2: Consumable system and thunder stone

#### Automated

- [x] 2.1 `tools/check_shop.py` passes — ae99e02
- [x] 2.2 `tools/check_upgrades.py` passes — ae99e02
- [x] 2.3 Touched modules compile — ae99e02

#### Manual

- [x] 2.4 Wheel cycles the HUD icon both ways; SPACE uses the shown one — ae99e02
- [x] 2.5 H/Q select and use their type; hotkeys for unowned types do nothing — ae99e02
- [x] 2.6 Using the last of a type moves the selection to the next owned type — ae99e02
- [x] 2.7 J toggles shadows; H doesn't — ae99e02
- [x] 2.8 Thunder stone launches, chains 2 links then stops, slams into walls, breaks vases — ae99e02
- [x] 2.9 Normal heavy hits still give a light push to a struck monster — ae99e02
- [x] 2.10 Iron Lich barely moves under the thunder stone — ae99e02
- [x] 2.11 New icons look distinct from the flask — ae99e02

### Phase 3: Ward stone

#### Automated

- [x] 3.1 `tools/check_shop.py` passes — 3b3417c
- [x] 3.2 Touched modules compile — 3b3417c

#### Manual

- [x] 3.3 Game starts with no shader compile error — 3b3417c
- [x] 3.4 Bubble absorbs 3 Ettin hits without HP loss or stagger; the 4th hurts — 3b3417c
- [x] 3.5 Missiles and Lich spells absorbed — 3b3417c
- [x] 3.6 Own black-hole collapse and necrolight splash go through the ward — 3b3417c
- [x] 3.7 Ward charges carry across a floor transition — 3b3417c
- [x] 3.8 Bubble reads well around the hero; walls in front cover it acceptably — 3b3417c
- [x] 3.9 Pressing E again refills to 3 — 3b3417c

### Phase 4: Invisibility elixir: gameplay and ghost look

#### Automated

- [x] 4.1 `tools/check_shop.py` passes — 6612003
- [x] 4.2 Touched modules compile — 6612003

#### Manual

- [x] 4.3 Chasers stop attacking and keep wandering; no attacks for 15 s — 6612003
- [x] 4.4 Idle monsters in plain sight don't wake while cloaked — 6612003
- [x] 4.5 After the cloak, wanderers re-aggro only on seeing the hero — 6612003
- [x] 4.6 Searching monsters keep wandering after knockback, bumps or re-entering range — 6612003
- [x] 4.7 Monsters that were out of range when drinking don't chase on contact range while cloaked — 6612003
- [x] 4.8 Every chosen trigger breaks the cloak (attack, dash, charge start, pickup, body-vase, bump either way, thunder stone) — 6612003
- [x] 4.9 Non-triggers don't break it (pre-fired bolt vase, flask, ward) — 6612003
- [x] 4.10 Cloak ends at the floor exit — 6612003
- [x] 4.11 Iron Lich and summons lose track too — 6612003
- [x] 4.12 Ghost look: faint, shimmering, shadow faded, lantern dimmed — 6612003
- [x] 4.13 Items and projectiles behind the cloaked hero aren't cut out — 6612003
- [x] 4.14 Dash trail still renders correctly — 6612003

### Phase 5: Predator distortion

#### Automated

- [x] 5.1 Touched modules compile — 39646f4
- [x] 5.2 `tools/check_shop.py` passes — 39646f4

#### Manual

- [x] 5.3 Cloaked hero shows as a rippling distortion with a faint edge — 39646f4
- [x] 5.4 Walls in front still hide the cloaked hero — 39646f4
- [x] 5.5 Screen shake doesn't misalign the distortion — 39646f4
- [x] 5.6 No texture or colour glitches elsewhere (unit 0 restored) — 39646f4
- [x] 5.7 Frame rate playable while cloaked — 39646f4
- [x] 5.8 `CLOAK_DISTORTION = False` restores the ghost look — 39646f4
