---
change_id: monster-balancing
title: Monster difficulty balancing pass
status: new
created: 2026-12-11
updated: 2026-12-16
archived_at: null
---

## Notes

Need a pass over the monsters difficulty to make sure the balance is hit right. Needs room-prefab-floors and arena-encounters finished before this change can be applied.

Already changed (2026-12-16, user request): spike ball burst shards deal `SPIKE_SHARD_SHARE` = 20% of the ball's damage (`entities/projectiles/projectile.py`), instead of ball - 4, which grew fast with elite multipliers (T9 Warlord shards 8.25 each). The Lich is unchanged (5 -> 1).

Off-screen chasing exists (update-window-rework, `utilities/far_rules.py`): awake monsters never lose aggro to distance, and up to `MAX_FAR_CHASERS` (8) of them, the ones with the shortest walk, step towards the hero from anywhere on the floor and arrive chasing. It is the main knob for how much a fight snowballs when the hero runs; `NEAR_ENTER` / `NEAR_LEAVE` set where they hand over to the normal AI. Far monsters also recover cooldowns and Warded / Lich wards while out of sight.
