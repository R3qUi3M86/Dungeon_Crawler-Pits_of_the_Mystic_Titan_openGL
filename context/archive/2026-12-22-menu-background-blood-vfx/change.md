---
change_id: menu-background-blood-vfx
title: Menu background VFX: blood dripping from the hero's sword and firelit, shimmering blood
status: archived
created: 2026-12-22
updated: 2026-12-22
archived_at: 2026-12-22T02:22:15Z
---

## Notes

Can you also make the blood drop from the sword of the hero on the background image? Also other blood on the image perhaps could also be somewhat animated as if light changes in the scene.

Agreed direction (proposal in the session, 2026-12-22): do it all in the menu background's own shader pass, in image space, so it follows the slow pan for free.
- A blood mask image (`images/menu/main_blood.png`): auto-generated from red-dominant pixels by a tool script, then cleaned up by hand in Photoshop (the auto pass also catches the hero's tanned skin and misses the dark floor pools). One channel = how wet the blood is, one = how much the fire on the right lights it. It goes into a second layer of the background's texture array.
- A new gui-shader effect for the background: flickering firelight and a slowly drifting wet sheen on the masked blood, plus a very slow brightness swing. The time rides in effect_params.
- A drip from the sword drawn by formula in the same effect: a bead forms at the tip (~845, 462 in the 1480x854 image), stretches, breaks off, falls ~30-60 px and splashes on the pile, every 3-5 s.
