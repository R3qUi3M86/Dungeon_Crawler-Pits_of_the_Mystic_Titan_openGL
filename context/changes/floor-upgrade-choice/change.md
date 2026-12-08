---
change_id: floor-upgrade-choice
title: Floor upgrade choice
status: implementing
created: 2026-12-08
updated: 2026-12-08
archived_at: null
---

## Notes

Need to determine correct balance of params so that none of them comes out as "the best, or broken, or trash".

- Research scope: stat modifiers + behaviour upgrades, sized against the same baseline.
- Picks per run: as low as 1 upgrade per floor; room-prefab-floors (S-07) will later make runs endless, so upgrades must survive unlimited stacking.

### Card tuning after the user's card review (2026-12-08, Phase 2)

Changes from the plan's card table, decided by the user:
- Vitality: +8 max HP per stack (was +5).
- Deep flask: +20% flask heal per stack, max 2 (was +10%, max 3): 6 -> 11 -> 16 HP at 25 max HP.
- Impaler and Quick draw merged into Impaler: pierce multiplier +1 and charge time -0.1 s per stack, max 3 (Impaler was linear; Heavy bolts already raised the piercing shot, so Impaler alone was always worse).
- Cheap void replaced by Deep void: the black hole opens pre-fed with +1 ball per stack, max 2 (new run stat `black_hole_prefed`, read in `Projectile.open_black_hole`).
- Grave power kept at +4 (user: necrolight is found late, a strong card there is fine).
- Long dash kept; to be tested at max stacks with the new debug key U (opens the upgrade screen mid-floor).
- Card text uses words and multipliers ("4 to 5", "1.15x"): the runic menu font has no - > % + : / ( ) glyphs.
