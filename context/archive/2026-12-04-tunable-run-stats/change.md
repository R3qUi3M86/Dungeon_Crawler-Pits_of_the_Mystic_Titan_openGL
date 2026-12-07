---
change_id: tunable-run-stats
title: Tunable run stats - hero and weapon numbers in one place that in-run upgrades can modify
status: archived
created: 2026-12-04
updated: 2026-12-07
archived_at: 2026-12-07T00:24:05Z
---

## Notes

Roadmap item F-01 (milestone M-1 Roguelite mode, `context/foundation/roadmap.md`). Unlocks S-03 (floor-upgrade-choice) and S-04 (gold-shop).

Decisions taken during planning (see `plan-brief.md`):
- Scope: core hero + hero weapons + alt-attack knobs (~23 stats); monster stats out.
- Stats live on the hero, weapon stats keyed by weapon name (upgrades for not-yet-owned weapons apply on pickup).
- Modifiers stored with a source tag; percentages add up, flats add before them.
- Hero damage keeps fractions.
- Raising max HP fully heals; lowering it clamps.
- Verification before S-03: K debug key toggles a test build.
