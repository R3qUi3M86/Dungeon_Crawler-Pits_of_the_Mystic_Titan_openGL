---
change_id: hit-flash-variants
title: Hit flash variants - softer, longer, red for the hero, scaled by hit strength
status: archived
created: 2026-12-03
updated: 2026-12-06
archived_at: 2026-12-06T23:46:38Z
---

## Notes

### Context

The hit flash came in with combat-feel Phase 1 (`utilities/feedback.py`, the characters-only `v_flash` value in `utilities/shader.py`):
- Any damaged monster, and the hero when hurt, mixes fully to white (`sprite.color[0]` = 1).
- It fades over `FLASH_MS` = 120 ms, in real time.

In play it is easy to miss. It overlaps the hit-stop and shake, and full white reads arcade-like for a dark-fantasy game.

### Proposed variants (the user liked all four)

1. **Longer flash:** raise `FLASH_MS` so it reads more clearly.
2. **Softer flash:** fade towards white only partway (e.g. 60% peak), so the sprite's detail stays visible.
3. **Tint by who is hit:** monsters flash white, the hero flashes red, so it's instantly clear whether you hit or got hit. Needs a flash colour per sprite; today the shader always mixes to white via `v_flash`.
4. **Strength by hit type:** light hits flash softly, heavy hits and kills flash stronger and/or longer. `feedback.monster_hit` already knows `killed` and `heavy`.

### Constraints

- Tiles carry colour (1,1,1,1) and must never flash: keep the characters-only `v_flash` gate.
- Silhouettes and ovals return before the flash mix and must stay unaffected.
- Projectiles share object type 1 but carry `color.r` = 0. A colour channel used for the tint must stay 0 for them too.
- Character colour channels already taken (combat-changes): `a_color.r` = hit flash, `a_color.g` = crossbow charge glow (`v_charge`, hero only). Put the hero tint in `.b` or an effect param, not `.g`.
- No new art. Testing is manual (the user plays; Claude doesn't run the game).
