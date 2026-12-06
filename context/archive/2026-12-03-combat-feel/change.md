---
change_id: combat-feel
title: Reflex-based combat - dash, hit feedback, knockback physics and combos
status: archived
created: 2026-12-03
updated: 2026-12-03
archived_at: 2026-12-03T20:15:38Z
---

## Notes

### Problem (user's pain points)

- Only 3 attacks (sword, crossbow, Necrolight) and a single consumable (quartz flask).
- Enemies are fairly easy if you dodge a bit. Combat is strategic kiting, not reflexes.
- Want combos/chain attacks, and physics: pushing, pulling, tossing enemies into each other.

### Current state (quick check, 2026-12-03)

- There is no player dash or dodge, and no knockback, stun or invulnerability frames.
- The only reactive mechanic is the monsters' chance-based pain interrupt: `INTERRUPT_CHANCE_DICT`, `interrupt_attack()` in `entities/characters/monster.py`.
- Walking is the only defence, and walking is enough.
- `collision_manager` already resolves monsters against the level and against each other. Lava tiles are known per level (`level_painter`).
- The Iron Lich's eye light, which ramps up before an attack, already works as an attack telegraph.

### Proposed direction, in priority order

1. **Dash with i-frames plus hit feedback (cheapest, biggest change).**
   - A short dash on a cooldown, with a few invulnerability frames, so the player dodges *through* attacks at the right moment.
   - Juice on every landed hit:
     - hit-stop (game freeze ~50–80 ms);
     - small screen shake;
     - white hit flash (shader sprite tint);
     - short knockback.
   - No new art needed.
2. **Enemies you must react to.**
   - Readable wind-ups (telegraphs, e.g. light or glow ramp-ups, like the Lich eye), then fast, punishing attacks.
   - Recovery windows after big attacks, to reward dodge-then-punish.
   - Attacks that cover space: charges, sweeps, projectile spreads, ground zones.
3. **Knockback physics that matters.**
   - Wall slam: bonus damage and a brief stun.
   - Monster-into-monster collisions damage both (tossing).
   - Knockback into lava = burn or instant kill (environmental kills).
   - Pull, e.g. a Necrolight alternate fire that drags enemies in or groups them.
4. **Combos built from the mechanics, not input strings.**
   - A 3-hit sword chain with a heavy-knockback finisher.
   - A dash-attack.
   - Weapon-swap follow-ups, e.g. a crossbow shot on a stunned enemy deals bonus damage.
   - Example chain: pull, sword chain, finisher, wall slam, crossbow on the stunned enemy.
5. **Power-ups last.**
   - They should modify the verbs above, e.g.:
     - "knockback slams explode";
     - "dash leaves a fire trail";
     - "pull also slows";
     - "wall slams chain lightning".
   - They belong in the future roguelite pick-1-of-3 between floors. They only become interesting after 1–4.

### Suggested first slice

Item 1 plus the core of item 3: dash, hit feedback, and knockback with wall, monster and lava collisions. Make it Phase 1 of the plan; it alone shows whether the direction is right.

### Context

- Part of the broader idea to move the game towards a roguelite "descent" loop: procedural floors, elite monster affixes, pick-1-of-3 upgrades, permadeath. That is a separate change, not part of this one.
- Art constraint: keep this change free of new sprite art. The current sprites are placeholders until the art direction is decided (commercial release would require replacing the Hexen/Heretic-derived assets).
