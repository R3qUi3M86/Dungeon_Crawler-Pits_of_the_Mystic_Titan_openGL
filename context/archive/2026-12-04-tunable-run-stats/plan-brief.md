# Tunable Run Stats — Plan Brief

> Full plan: `context/changes/tunable-run-stats/plan.md`

## What & Why

Move the hero's and the hero weapons' gameplay numbers into one hero-owned stats object that in-run modifiers can change. This is roadmap foundation F-01: the upgrade choice (S-03, the slice that proves the roguelite idea works) and the gold shop (S-04) can't be built on numbers scattered across module constants, item dicts and hard-coded attributes.

## Starting Point

Stats live in four places: constants at the top of `player.py`, attributes in `Hero.__init__`, per-weapon dicts in `item.py` (copied onto each weapon item and shared with monster weapons), and black-hole constants in `projectile.py`. The hero object survives between floors and is rebuilt only on a new game, so anything stored on it is per-run state.

## Desired End State

The hero carries a stats object: base values (today's numbers) plus a list of modifiers, each tagged with where it came from. About 23 stats (hero, sword/crossbow/necrolight, dash/charge/black hole) are read through it. With no modifiers the game plays as before. Pressing K toggles a hard-coded "test build" that visibly changes every group, so the system is proven in play before any upgrade screen exists.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Scope | Core hero + weapons + alt-attack knobs (~23) | Covers any likely first upgrade list without touching fragile combo/knockback tuning. |
| Where weapon stats live | On the hero, keyed by weapon name | An upgrade for a weapon you don't own yet applies when you pick it up, and everything resets with the hero on a new run. |
| Stacking | Percentages add up; flats add before them | Predictable and easy to show on screen; slower power creep than compounding. |
| Rounding | Hero damage keeps fractions | Every small upgrade counts; accepted side effect: a stunned or recovering monster takes 4.5 from a bolt instead of 4. |
| Max HP change | Rise = full heal, fall = clamp | Your call: max-HP picks feel generous and immediate. |
| Modifier storage | List with sources, recalculated | Removable (curses, timed buffs, the debug toggle) and listable for S-03. |
| Verification before S-03 | K debug key toggles a test build | Exercises every path in-game; S-03 has a working example to copy. |
| Monster stats | Untouched | S-05 (elites) owns monster tuning; monster weapons share the item dicts and must not change. |

## Scope

**In scope:**
- New pure-logic stats module (base + source-tagged modifiers, add/remove, clamps, whole-number costs, change callback)
- Hero builds and owns it; hero-level stats, flask heal, weapon damage/speed/cooldown, dash/charge/pierce/black-hole knobs routed through it
- Fraction-safe hero damage in the stun, recovery and area-damage paths
- K debug toggle

**Out of scope:**
- Upgrade screen, upgrade list, shop
- Monster stats, elites
- Combo tables, lunge, knockback, chainfire, ammo per pickup, ammo cap
- Saving stats, HUD display of stats

## Architecture / Approach

`utilities/run_stats.py` holds the rules and imports nothing from the game, so it can be checked headlessly. `Hero.__init__` builds it from the existing constants, so base values match today's by construction. Values already read as attributes in many places (`maxhealth`, `speed`, `melee_range`, damage bonuses, owned weapons' `damage`/`attack_speed`/`use_cooldown_limit`) are kept in sync by a hero re-apply that runs on every modifier change and on weapon pickup. Values read as module constants inside functions (dash, charge, black hole, flask) are read from the stats object directly.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Stats core + hero stats + K toggle | Stats object, max HP / speed / damage bonuses / reach / flask routed; K test build | Max-HP heal/clamp edge cases (dead hero, toggle off) |
| 2. Hero weapon stats | Sword/crossbow/necrolight damage, speed, cooldown from stats; fractional hero damage | Accidentally changing monster weapons that share the dicts |
| 3. Alt-attack stats | Dash, charged shot, black hole knobs from stats | Missing one read of a moved constant, so a modifier half-applies |

**Prerequisites:** none (roadmap F-01 is `ready`). The open `hit-flash-variants` change touches different code.
**Estimated effort:** ~1-2 sessions across 3 phases, each ending in a short play-test.

## Open Risks & Assumptions

- Synced attributes are only correct if every change path re-applies (modifier add/remove and hero weapon pickup); a missed path shows up as an upgrade that "does nothing".
- "Plays exactly as before" is judged by feel; the only intended difference is the 4 → 4.5 stun/recovery bolt damage.
- The debug test build is a stand-in for real upgrades; whether those upgrades are fun is S-03's question.

## Success Criteria (Summary)

- A new game without K feels identical to today across HP, movement, all three weapons and all three alt attacks.
- K visibly changes every stat group and K again undoes it; modifiers survive floor changes and vanish on a new game.
- A modifier for a weapon you don't own yet applies the moment you pick it up.
