# Gold Shop — Plan Brief

> Full plan: `context/changes/gold-shop/plan.md`
> Research: `context/changes/gold-shop/research.md`

## What & Why

Gold is collected but never spent. Roadmap S-04 gives it a use: a shop between floors. It sells supplies (flasks, ammo) and three new tactical consumables:
- **Thunder stone:** crowd control.
- **Ward stone:** protection.
- **Invisibility elixir:** stealth.

Permanent buffs stay with the floor-upgrade cards, so the shop deals only in things the player uses up.

## Starting Point

- **Gold:** comes only from vases and the gold-purse card, and counts 1:1 toward the score from what's *held* at the end of the run.
- **Consumables:** there is one type (the flask), with one selected slot and only the flask icon.
- **Monster AI:** has no way to drop aggro.
- **Knockback:** heavy launches pass only a light push on to monsters they hit.
- **Renderer:** has no screen-copy or render-to-texture.

## Desired End State

- **Shop:** after each upgrade card on floors 1–3, the shop lists flasks, ammo and the three new consumables, with prices and per-visit limits. The player can make several purchases, then Leave.
- **Consumable keys:** the mouse wheel cycles types, SPACE uses the selected one. H, Q, E and R select and use the flask, thunder stone, ward and elixir.
- **Thunder stone:** throws crowds around in 2-link chains.
- **Ward:** a shader bubble that eats 3 monster hits.
- **Elixir:** cloaks the hero for 15 s as a "predator" distortion. Every monster on the floor loses track: chasers wander instead of attacking.
- **Score:** counts gold collected, so spending costs nothing.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
| --- | --- | --- | --- |
| What the shop sells | Consumables + ammo only; no reroll, extra upgrade, weapons, heal service | Builds come from floor cards; the shop is for tactics | Research / Plan (user) |
| Score | Gold collected, not held | Shopping must never lower the score | Research (user) |
| Flow | Upgrade card → shop → next floor; fixed stock | Purse gold is spendable at once; predictable for price tuning | Plan |
| Limits | Per-visit purchase limits, no carry caps | User's choice | Plan |
| Keys | Wheel cycles, SPACE uses; H flask, Q thunder, E ward, R elixir; shadow debug H → J | Hotkeys near WASD; H is "health" | Research / Plan (user) |
| Thunder stone | Heavy launch in a ring; thunder-launched monsters launch what they hit, 2 links | "Massive CC"; finite chain like slam blast | Research (user) / Plan |
| Ward | Activated, 3 monster hits, no timer, carries across floors; self-damage passes through | User's choice; self-damage shouldn't drain it | Plan (user) |
| Cloak scope | Whole floor incl. the Iron Lich; chasers keep wandering; re-aggro only on sight | User's choice | Plan (user) |
| Cloak breaks | Hero attacks / alt-attacks (incl. dash, charge start), pickups, own-body or melee vase break, contact either way, thunder stone, floor exit | Only the hero's own actions or being touched | Plan (user) |
| Cloak visual | Ghost look first (Phase 4), real screen-sampled distortion in its own phase (Phase 5) | Elixir playable early; risky rendering isolated | Plan (user) |
| New icons | Recoloured copies of the flask icon | No new art needed | Plan |

## Scope

**In scope:**
- gold-collected score;
- pure shop module + headless check;
- shop screen;
- multi-consumable selection and hotkeys;
- thunder stone, ward stone, invisibility elixir;
- searching AI state;
- ward bubble shader;
- ghost and distortion cloak rendering;
- AGENTS.md and roadmap updates.

**Out of scope:**
- reroll and extra upgrade;
- early weapons;
- heal service;
- rotating stock;
- carry caps;
- monster gold drops;
- HUD gold counter;
- world spawns of new consumables;
- new art.

## Architecture / Approach

- **Shop logic:** `utilities/shop.py` is pure, like `upgrades.py`. `menu.py` gets a `shop_menu` list screen that stays open until Leave, and `main.offer_shop()` glues them together on the same black fade as the upgrade screen.
- **Consumables:** each new consumable is an `Item` with no world sprite, so it goes through the existing `give_item_to_player` / `use_consumable_item` path. Its behaviour lives at its hooks:
  - thunder stone: `Monster.apply_knockback(chain=…)` + `collision_manager`;
  - ward: `Player.take_damage`;
  - cloak: `Ai.is_searching`, AI guards, break hooks.
- **Visuals:** both use new per-instance effect numbers (8 ward, 9/10 cloak) drawn in late one-instance passes on `charVAO`. The distortion adds a once-allocated screen texture on texture unit 1.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Shop core | Score from collected gold, shop screen selling flasks and ammo, debug O | Menu-loop flag handling (many touch points) |
| 2. Consumable system + thunder stone | Wheel and hotkeys, auto-select, recoloured icons, chained heavy launches | Chain/slam ordering in collision code |
| 3. Ward stone | 3-hit absorb + procedural bubble | Bubble depth vs walls and monsters |
| 4. Invisibility gameplay + ghost look | Whole-floor aggro drop, searching wander, all break hooks | AI paths that still aim at the hero (avoidance, abilities) |
| 5. Predator distortion | Screen copy + distortion pass | First render-to-texture; texture-unit state leaks |

**Prerequisites:** S-03 floor-upgrade-choice (done).
**Estimated effort:** ~5 sessions, one per phase. Phases 4–5 are the heaviest.

## Open Risks & Assumptions

- **Prices:** 40/60/45/60/70/60 are starting points to tune by play-testing against ~130/400/250 gold per floor.
- **Hero-relative AI:** some AI code may still point at the hero (ability targeting, teleport angles). Phase 4's guard list may need one or two extra spots found during play-testing.
- **Wall coverage:** a single-quad ward bubble may draw over monsters standing just south of the hero; a two-half wrap is the fallback.
- **Old high-score entries** counted gold held; new ones count gold collected. Accepted.

## Success Criteria (Summary)

- Gold gets spent every run on meaningful choices, and the score never drops because of it.
- Each new consumable changes how a fight goes: escape a crowd, tank a burst, or slip past a room.
- Cycling and hotkeys make several consumable types usable mid-fight without menus.
