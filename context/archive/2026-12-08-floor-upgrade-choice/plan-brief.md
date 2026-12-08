# Floor Upgrade Choice — Plan Brief

> Full plan: `context/changes/floor-upgrade-choice/plan.md`
> Research: `context/changes/floor-upgrade-choice/research.md`

## What & Why

After each floor the player picks 1 of 3 upgrades that change their hero and weapons for the rest of the run. This is the roadmap's north star (S-03): if build choices don't make runs feel different, randomized maps alone won't carry the game. The upgrades must be balanced so that none is "the best, broken, or trash", and must keep working when the future endless mode (S-07) stacks them without limit.

## Starting Point

F-01 put every hero and weapon number into `run_stats`, as base values plus removable modifiers tagged by source. Research showed that offering those stats as plain ±% upgrades would produce exactly the problems to avoid:
- 3 stats break when stacked: dash cooldown (permanent invulnerability), charge time + pierce cost (spammable stun shot), reach (hits through walls).
- Max HP is the best pick, because each raise fully heals.
- About 7 stat changes do almost nothing.

## Desired End State

Leaving a floor alive opens a screen with 3 cards: name and stack numeral, effect, before → after numbers. You pick one with the mouse or keyboard, it applies at once, and the next floor loads. Cards come from a 20-card list (16 stat cards + 4 behaviour cards), each with a fixed step per stack and a cap. Hard minimums keep any source of modifiers (cards, K build, future shop) out of degenerate states.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
| --- | --- | --- | --- |
| Card size | Flat steps of about +25-33% per stack, in concrete units | Small bases make percentages round away or read oddly | Research |
| Stacking | Every card is capped, or linear (damage/HP only) | Timers, costs and mobility hit degenerate states when stacked | Research |
| Card list | 16 stat cards + 4 behaviour cards (bites, split bolt, slam blast, wide finisher) | Behaviour cards that reuse existing code; fire dash, scavenger and shatter wait | Plan |
| Short pool | Empty slots become a gold purse (50 + 100 × floor cleared) | Always 3 choices; "generous" so it's worth taking | Plan (user) |
| Max HP | Heal by the gain only | Removes the "best pick when low" problem | Plan |
| Sword dash | No invulnerability; base cooldown 0.6 → 1.0 s (minimum 0.5); Fleet dash −0.15 s ×2 | The dash is for moving, not for dodging through hits; removes the uptime exploit and the Fleet/Long dash conflict | Plan review (user) |
| Bites stagger | Bites deal damage without pain or pain sound | A bite every 0.5 s would otherwise keep monsters stuck | Plan review |
| Necro self-damage | Stays at base values | Damage cards stay pure buffs, not hidden curses | Plan |
| Reach | Cap at 3 stacks (1.45), no line-of-sight change | Through-wall hits stay rare without touching tuned combat | Plan |
| Weapon gating | Only cards for owned weapons | Every pick is felt right away | Plan |
| Offer mix | Weighted draw, no repeats, at most 1 behaviour card | Behaviour cards stay special without crowding out stats | Plan |
| Monster scaling | Deferred to S-07 (roadmap note) | 4 fixed floors give at most 3 picks; S-02's curve stays as play-tested | Plan |
| Card text | Name + effect + before → after | No card feels like trash by mistake | Plan |
| Splitting bolt | Splits on every pierced monster; side bolts deal half a bolt | Spectacular on lines, kept from being "the best" by the half damage | Plan (user) |
| Behaviour mechanics | New hero stats with neutral base in `run_stats` | One mechanism for stacking, caps, text and removal | Plan |

## Scope

**In scope:**
- Stat minimums and preview in `run_stats`
- Max HP heal rule, dash without invulnerability and with a 1.0 s cooldown, necro self-damage at base
- Pure card module `utilities/upgrades.py` and the headless check `tools/check_upgrades.py`
- The upgrade screen in `menu.py`, hooked into the floor transition in `main.py`
- The 4 behaviour mechanics and their cards
- A roadmap note for S-07

**Out of scope:**
- Fire dash, scavenger, shatter
- Monster depth scaling
- Melee line-of-sight
- Rerolls and shop (S-04)
- Owned-upgrade list in the UI
- Stat caching
- Saving upgrades between runs

## Architecture / Approach

Each card is a set of `run_stats` modifiers (source `upgrade:<id>#<n>`), defined in a pure table. `roll_offer` draws eligible cards by weight. `describe` uses `RunStats.preview` for before → after text. `apply_card` adds the modifiers, and `apply_stats` writes them onto the hero. `main.check_next_level_travel` calls `offer_upgrade()` on the black fade before `start_next_level()`. That shows a blocking menu state built like the results screen. Behaviour cards are hero stats that start at 0 (off); the combat code reads them at four hooks: black hole update, pierce hit, `Monster.slam`, and the finisher swing.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Safe stats and card rules | Minimums, heal/self-damage rules, card module, headless balance check | The check's base snapshot drifting from the real values |
| 2. Upgrade screen between floors | Playable 1-of-3 pick with the stat cards and the gold purse | Menu loop state and input leaking into gameplay (a stray shot) |
| 3. Behaviour cards | Bites, split bolt, slam blast, wide finisher; S-07 note | Hit-stop stutter from many small hits; split bolts too strong in packs |

**Prerequisites:** F-01 tunable-run-stats (done), S-01 run loop (done).
**Estimated effort:** ~3 sessions, one per phase, each followed by the user's play-test.

## Open Risks & Assumptions

- The card numbers come from reading the code, not from play. Expect a tuning pass after play-testing; the check's table and the `[upgrade]` console lines are there for that.
- The K test build now runs into the new minimums (dash cooldown clamped to 0.5 s). This is intended.
- Removing dash invulnerability makes the hero easier to hit everywhere, including the Lich's spells. Expect it to show up in the play-test; Vitality may get picked more.
- The long card names must fit three columns in the runic font. Font size is tuned in Phase 2.
- Split bolt damage in black-hole clumps is the most likely card to need a nerf.

## Success Criteria (Summary)

- Every floor exit offers 3 sensible, different cards; the pick is felt on the next floor.
- No combination of cards (or the K build) reaches a spammable dash or stun shot, or a pointless pick.
- A full run with a mix of cards plays through to the Lich with no card feeling must-pick or useless.
