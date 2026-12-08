---
change_id: floor-upgrade-choice
title: Floor upgrade choice
status: archived
created: 2026-12-08
updated: 2026-12-08
archived_at: 2026-12-08T22:14:48Z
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

### Phase 3 implementation notes (2026-12-08)

- 19 cards in total (15 stat + 4 behaviour): the plan's 20 minus Quick draw (merged into Impaler).
- Card text without the missing glyphs: "Finisher arc 50 deg to 90 deg", "Finisher reach 1.15x to 1.35x", "Core bite each half s 0 dmg to 2 dmg".
- ~~Slam blast visual goes through a new `combat_manager.spawn_impact_visual`~~ (superseded by the slam rework below: the slam uses its own `SLAM_EFF` Effect, the helper was removed); radius `SLAM_BLAST_RADIUS = (100, 55)` in constants.py.
- Roadmap S-07 depth-scaling note lists only the still-uncapped cards (Impaler is capped at 3 since the card review).

### Behaviour card rework after the user's Phase 3 test (2026-12-08)

- Splitting bolt: kept as is (strong, best against big clusters).
- Black hole bites: bite = 1 / 1.5 / 2 dmg per ball the hole holds (its own + fed), every 0.5 s (was a flat 2/3/4). Each bite gives a soft flash on the monster (`feedback.monster_tick`: no hit-stop, shake or stagger) and a small pulse of the hole.
- Slam blast (fires on every heavy-launch slam: sword finisher / dash attack, every necro ball, piercing bolt, black hole collapse; the user accepted the necrolight frequency, no limit): damage kept at 4/6/8; the slammed monster takes it too; every other monster in the 100x55 ellipse takes it with normal hit feedback, is stunned, and is pushed lightly outward (a light push never slams, so no chain; a monster still in its own heavy launch is not pushed). Visual: the user's sprite sheet `images/effects/slam/ground-slam.png` as a new effect `SLAM_EFF` (re-cut into 222x126 cells in effects_images.py, ~0.65 s, warm light). Sound: IMPACT3.wav for the blast; MUMPUN5.wav now plays on every slam impact (heavy launch hitting a wall or monster, card or not). Own Sound objects for both.

### Black hole visual rework (added to Phase 3 by the user, 2026-12-08)

- Scope: done inside this change (user's choice), not a separate change.
- Layers: a top-down round gas disc sprite (spun and floor-squashed by the shader, under the existing procedural horizon / photon ring / sparks / energy glow), an 8-frame opening sheet and a 10-frame collapse sheet (256x256 cells, top-down, round). Art delivered in `images/projectiles/black_hole/` (disc.png 1254x1254, open.png 8 frames on a 271.5 px pitch, collapse.png 10 frames on a 198.3 px pitch).
- Implementation: `images/projectiles/black_hole_images.py` cuts the frames into 19 premultiplied 512x512 layers of a separate texture array (`texture_array_loader.get_black_hole_texture`, linear + mipmaps); open holes (shader effect 7) draw in their own pass in `instance_renderer.render_projectiles`. The shader `blackHole()` replaces the procedural gas with the spun disc art (rim speed 2.2 rad/s, +60% at the horizon), keeps the photon ring, sparks, black core and the fed-hole glow, and blends an opening/collapse frame over it (layer in texture_no[0], blend in color[1]). Timing in projectile.py: opening frames over 0.5 s (last one cross-fades into the disc); collapse frames over 0.8 s, started 0.24 s early so the flash frame (3) lands on the collapse damage; the impact light follows the frames after the flash.
- Depth (user test): an open hole drew over monsters north of it. While open it now draws at floor depth (`BLACK_HOLE_FLOOR_DEPTH = 20` in instance_renderer.py, just above the floor tiles), so monsters, walls and shadows draw over it; from the collapse flash on it returns to its own depth and the blast covers what's around it.

### Deviations recorded after the implementation review (2026-12-08)

- Volume sliders: instead of keeping the card buttons away from the slider rects, a click on a slider pip now starts a drag only in the settings menu (in every other menu, main and pause included, it does nothing), and LEFT/RIGHT cycle the cards on the upgrade screen.
- The merged Impaler card has weight 8 (capped-stat weight; the plan had Impaler 6 and Quick draw 6).
- The console line carries the screen title: `[upgrade] {title}: offer a, b, c -> picked id (Name N)` (the U debug screen prints "Debug upgrade").
- Open black hole floor depth 12 (was 20, which drew over the lower wall bases at primary-overlay depth 15).
- A killing black hole bite shows the kill flash (still no hit-stop or shake).
