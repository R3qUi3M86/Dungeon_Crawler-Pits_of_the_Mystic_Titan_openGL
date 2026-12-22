# AGENTS.md — Gorefall (formerly Pits of the Mystic Titan, OpenGL port)

## What this is

A hobby/learning project: a top-down (2.5D, isometric-ish) dungeon crawler / action game written
in Python by a then-beginner. It began as a pure **pygame software-rendered** game (the history starts
with "copy of software render version") and was being **ported to OpenGL** (PyOpenGL + instanced
rendering through custom GLSL shaders), while pygame stays in place for the window, input, audio and
image loading. Work stopped in Feb 2023, partway into a **lights & shadows** rework.

Expect beginner-style code: module-level globals, very long functions, magic numbers, `global`
everywhere, no tests, no type checking. Treat it as an old personal project, not production code.
Keep changes small and match the existing style unless asked to refactor.

Gameplay: WSAD to move, the mouse to aim, LMB to attack, RMB for the weapon's alternative attack (sword: dash;
crossbow: hold to charge a piercing shot; necrolight: black hole), 1/2/3 to switch weapon, SPACE to use the
selected consumable (mouse wheel cycles the owned types; H / Q / E / R select and use flask / thunder stone / ward stone /
invisibility elixir), F to use a puzzle object (e.g. a ruby pedestal), ESC for the menu. Arena rooms (on generated floors
2-5, always the Necrolight's room on floor 4; also the old level 2 exit room and old level 3 shrine) seal behind the hero until every
wave inside is dead, then drop loot. Debug keys: TAB toggles
the wall-hiding mode, P resurrects the player, L toggles lighting, J toggles shadows, I prints render stats, K toggles the run-stats test build (debug modifiers on hero/weapon/alt stats), U opens the floor upgrade screen mid-floor (stack cards for testing), O opens the gold shop mid-floor with 500 extra gold
to the console, G spawns an elite next to the hero (Ettin and Dark Bishop in turn), T cycles its tier T1-T9 and Shift+T
cycles a forced affix or preset (both print to the console), B kills everything in the sealed arena, Shift+B jumps to the nearest
arena not entered yet (both print to the console), N skips to the next floor through the normal exit (card, shop; the run is then
not saved), M toggles a live debug map of the floor (monsters coloured by state: idle, near, chasing, waiting, busy, searching).

A run is six floors: five generated ones (`run_state.GENERATED_FLOORS`, at least 4), then the handmade boss floor (Iron Lich, with an
entry cutscene). The crossbow lies on floor 2 and the Necrolight on floor 4 (`WEAPON_FLOORS`), in rooms that can't be bypassed. The
start menu also offers the boss floor, the old handmade levels 1-3 and the test map as unranked practice. Every floor prints a
`[floor] ... seed=...` line; set `spawn_planner.FORCED_SEED` to that seed to get the floor again at the same depth.

## Running it

- Python **3.10** (the bundled `venv/` was made with pyenv 3.10.9 and already has every dependency installed).
- Run it from the repo root (asset paths are relative): `./venv/Scripts/python.exe main.py`
- Checked 2026-12-02: it launches to the main menu with no errors.
- Dependencies (`requirements.txt`): pygame 2.1.3, PyOpenGL 3.1.6, numpy 1.24.2, pyrr 0.10.3,
  pathfinding 1.0.1, multipledispatch 0.6.0, six. Notes:
  - `requirements.txt` is **UTF-16 encoded** and **not tracked by git** (`.gitignore` has `*.txt`).
    To rebuild a venv: `py -3.10 -m venv venv` and then install those pins. On a newer Python you would
    have to bump the versions.
  - **Don't go back to pygame 2.1.2.** It reads a str file path after freeing it (`pygame.image.load('...')`,
    `pygame.mixer.Sound('...')`), so about 1 launch in 4 died silently at startup with an access violation.
    2.1.3 fixes it. Native crashes and uncaught exceptions are written to `crash.log` (faulthandler, top of
    `main.py`).
- Window: 1280x720, OpenGL context created in `settings.py` at import time (importing almost any module
  opens the window, because `settings` is imported everywhere).
- Packaging: `./build.ps1` (add `-Console` to keep a console window) builds a one-folder PyInstaller exe in
  `dist/Gorefall/`, copying only the runtime assets (no `.psd`). Not `--onefile`: it unpacks to a temp folder,
  so `scores.json` would be lost. When frozen, `main.py` switches the working directory to the exe's folder, so assets,
  `crash.log` and `scores.json` sit next to the exe. `dist/`, `build/` and `*.spec` are ignored by git.
- `main.py:enter_floor` loads the run's current floor (`floors.build_floor`, see "Generated floors"). Only the smoke run
  (`PITS_SMOKE=<frames>`) starts on the test map.

## Layout

```
main.py                 Entry point: input handling, main loop, draw order, level transitions
settings.py             Creates the pygame OPENGL window (side effect on import), screen size, player screen pos

entities/               Game objects (all subclass pygame.sprite.Sprite, carry GL instance data)
  characters/player.py    Hero (also a light source)
  characters/monster.py   Monsters (Ettin, Dark Bishop, Iron Lich boss)
  characters/ability.py   Monster abilities/spells
  items/item.py           Pickables + decor (torches, vases, pedestals, corpses...)
  projectiles/            Projectiles (bolts, necro balls, magic missiles, spike balls, whirlwind, red orb)
  effect.py               Visual effects (blood, explosions...)
  level/level.py          ASCII level maps + per-level item/monster spawn lists (test_map, level_01..04), and the spawn table and
                          weapon floors of the generated floors
  level/pieces.py         ASCII room pieces the generated floors are built from
  level/tile.py           Tile logic: picks a wall/floor/lava sprite from neighbours (large, rule-heavy)
  colliders/collider.py   Mask-based colliders (pygame masks)
  cursor.py               Custom mouse cursor

utilities/              "Managers" (modules used as singletons via module globals)
  entity_manager.py       Core world state: all_monsters / all_items / all_projectiles (in the game) and all_entity_matrix
                          (which cell holds what) are the truth; near_characters / near_items / near_projectiles (within
                          NEAR_RANGE of the hero, drawn) are rebuilt from them every frame. Spawning, per-frame update ->
                          instance buffers
  far_rules.py, far_manager.py   Monsters away from the hero: near/far with two limits (NEAR_ENTER, NEAR_LEAVE), the
                          distance field to the hero, up to MAX_FAR_CHASERS awake far monsters stepping towards the hero a
                          cell at a time, off-screen timers (Monster.recover_far). far_rules is pure logic, checked
                          headlessly by tools/check_far_monsters.py; far_manager runs before the monsters update
  run_state.py            The current run: its sequence of floors, depth, kills, gold, time; is it ranked
  floors.py               The Floor object (layout, items, spawn table, arenas, music, seed) and build_floor for the current one;
                          level_painter.current_floor is the floor being played
  floor_generator.py      Builds a floor from room pieces (pure logic, checked headlessly by tools/check_floors.py)
  level_painter.py        Builds the level from the ASCII map, pathfinding matrices
  collision_manager.py    All collision resolution (player/monster/projectile/item vs level and each other)
  combat_manager.py       Damage
  elites.py               Elite monsters: tiers T1-T9, affixes, presets, the seeded roll and the depth curve (pure logic,
                          checked headlessly by tools/check_elites.py; spawn_planner rolls one per pack)
  arenas.py               Arena rooms (LEVEL_ARENAS in level.py): room flood fill, data checks, seal trigger, wave plans and
                          arrival cells, the clear reward (ARENA_GOLD_*, ARENA_AMMO); wave counts and sizes are in LEVEL_ARENAS
                          (pure logic, checked headlessly by tools/check_arenas.py)
  arena_manager.py        Arena rooms at runtime: idle -> sealed (waves) -> cleared, and the field on the gates that blocks
                          characters, projectiles, sight, blinks and pathfinding without touching a tile
  run_stats.py            Run stats: base values + source-tagged modifiers for hero/weapon/alt numbers (hero.stats);
                          pure logic, importable headlessly
  monster_ai.py, pathfinder.py   Monster behaviour + A* (pathfinding lib); all monsters share two grids per floor, walkers and
                          flyers (checked by tools/check_pathfinder.py)
  cutscene_manager.py     Boss entry cutscene
  menu.py                 Main/pause/settings/score menus; all text is runic text (runic_text.py, runic_glyphs.py,
                          gui shader effect 3: blood palette, crimson hover glow), checked headlessly by tools/check_menu_text.py.
                          The background is a two-layer texture (images/menu/main.png + its blood mask main_blood.png, R wet /
                          G firelight) drawn with gui shader effect 4: firelit blood and the sword drip (MenuBlood, SwordDrip).
                          The mask was built by tools/make_menu_blood_mask.py, then cleaned up by hand (the tool refuses to
                          overwrite it without --force). The upgrade screen draws the altar (images/menu/between_levels.png, zoomed 1.3x (menu_images UPGRADE_BG_*),
                          still) instead; its three cards sit above the altar's bowls (UPGRADE_COLUMNS_X), each value line in two
                          rows, and tools/check_upgrades.py checks that names and rows fit between the columns
  opengl_menu_wraper.py   Wraps a pygame surface into a GL quad/texture (menu, cursor, fade)
  fade_overlay.py         Fade in/out between levels
  gui_manager.py, gui_renderer.py   In-game HUD (health, boss bar, weapon/ammo, consumables, dmg overlay)
  shader.py               GLSL sources (as Python strings) + program compile + uniform locations + camera
  instance_renderer.py    VAOs/VBOs, per-type instance buffers, draw calls, light collection
  texture_array_loader.py Slices sprite sheets into GL_TEXTURE_2D_ARRAY layers (one array per object type)
  texture_loader.py, constants.py, util.py, t_ctrl.py (delta-time), profile.py (cProfile decorator)

gui/                    HUD element classes (consumed by gui_manager / gui_renderer)
  gui_debug_minimap.py    The M debug map: the floor drawn once, the moving parts redrawn about 5 times a second
primitives/quad.py      The unit quad vertices/indices used for every instanced sprite
images/                 PNG sprite sheets (+ .psd sources) and *_images.py modules that load/slice them
sounds/                 WAV/OGG assets + sound_player.py (pygame.mixer: music, SFX, ambient)
fonts/                  OTF fonts + fonts.py
```

## Generated floors

`floor_generator.generate` walks a main path over a 3 x 4 grid from an entrance to an exit, adds side rooms and sometimes a loop, gives
every grid cell a piece from `pieces.py` (no piece twice, half of them mirrored) and joins facing doorways with 3-wide corridors. The
room counts, side rooms, loop and arena chances are constants at its top. The layout uses its own random stream
(`layout_rng(seed)`), the spawn planner uses `random.Random(seed)`.

To add a room: draw it in `entities/level/pieces.py` (the markers and drawing rules are at the top of the file), then run

    ./venv/Scripts/python.exe tools/check_floors.py                  # every piece, 1000 floors per depth (a few minutes)
    ./venv/Scripts/python.exe tools/check_floors.py 50 --probe 20    # quick run
    ./venv/Scripts/python.exe tools/check_floors.py --show 3 7       # print depth 3, seed 7 as ASCII

It names the broken rule and the cell. It also runs the real sprite picker without a window (`tools/tile_probe.py`), because
`tile.py` has no sprite for some liquid shapes next to walls. In the game such a tile is drawn blank and prints a `[tile] warning`.
A piece with `"arena"` data is only used as the floor's arena; the generator places its gates. Changing the pieces or the generator
changes what a printed seed gives.

## What updates each frame

- **Near** monsters (within `far_rules.NEAR_ENTER` of the hero, until they pass `NEAR_LEAVE`): the full `Monster.update`.
- **Far and busy** (`Monster.is_busy`: a summon fade, lava sink, knockback, black hole hold, blink, stun, pain, a death
  animation, a fallen Undying, or a member of the sealed arena): the full update, but a far one starts no new attack or
  ability (arena members do).
- **Far and not busy**: `far_manager` only. On going far it is deactivated once (`leave_near`); its cooldowns and wards run
  on (`recover_far`); the chosen chasers step one cell at a time; on coming near it collides again and chases at once
  (`arrive_near`). Nobody steps while an arena is sealed or the hero is cloaked.
- Projectiles fly wherever the hero is and fade at `SHOT_RANGE`; black holes and area damage reach every monster by
  distance from the effect. Only things within `entity_manager.NEAR_RANGE` are drawn.

## Rendering pipeline (the OpenGL part)

- Two shader programs in `utilities/shader.py`:
  - `entity_shader` (`vertex_src1` / `fragment_src1`): world sprites. Each instance carries color, offset
    (z = depth, computed from `10000 - map_y` so lower objects draw on top), a model matrix or
    (translation, rotation, scale) vectors, texture-array layer + alpha-map layer, object type, an alpha
    threshold (wall hiding / dissolve) and effect params (e.g. a directional blur). A `switcher` uniform
    selects the fragment path (0 = lit world sprite, 1-4 = unlit variants used by the menu, cursor and fade).
  - `gui_shader` (`vertex_src2` / `fragment_src2`): HUD and menus. `effect_params.x` picks the effect: 1 texture overlay,
    2 HP-bar mask, 3 runic text, 4 menu background (time in `.y`; the gui shader has no time uniform).
- Orthographic projection with the screen size, look-at camera following the hero (`shader.update_camera`).
- `instance_renderer.py` keeps one VAO + instance VBO per object type (`TYPE_TILE=0, CHARACTER=1, ITEM=2,
  EFFECT=3, PROJECTILE=4` in `constants.py`). The tiles are one static buffer per floor, uploaded once
  (`build_floor_tiles`: base, primary and secondary walls; TAB draws only the base ones). Its attribute pointers are set
  right after that upload, then a streaming buffer is bound again: pointers remember the buffer bound when they were set,
  and the draw functions write into whichever buffer was bound last. Characters/items/effects/projectiles are regenerated
  every frame in `entity_manager.update_all_objects()`.
- Frame order (`main.draw_sprites`): `set_lights()` -> render tiles, characters, items, effects,
  projectiles, shadows -> the late one-instance passes: the cloaked hero (`render_cloaked_hero`), the ward bubble
  (`render_ward`: N bubbles, the hero's plus every Warded elite's, colour per instance in `v_color.rgb`), the arena fields (`render_arena_fields`: one curtain per sealed gate, its buffer is built in the main loop after `arena_manager.update`), then the thunder waves (`render_thunder_waves`, last: they refract everything); then `draw_gui()`.
  The late passes keep the depth test on (walls in front still cover them) and turn depth writes off.
- Effect numbers (`effect_params.w`) in use: 1 blur, 2 silhouette shadow, 3 shadow oval, 4 lava surface,
  5 lava sink, 6 dash trail, 7 black hole, 8 ward bubble, 9 thunder wave, 10 arena field. The invisibility cloak is not an effect
  number: its strength rides in the hero instance's unused `model[3].z` (`v_cloak`), so it coexists with the dash trail.
- Elite monster tint (`character_instance`): the family tint rgb rides in instance floats 10, 14 and 18 (the unused `.w`
  of the translation, rotation and scale rows, `model[0..2].w`) and its strength in float 22 (`model[3].w`); all 0 for
  non-elites. The shader ignores them on silhouettes (effect 2 uses `model[3].zw`). Elite labels are world-anchored
  GUI elements (`gui/gui_elite_label.py`, synced by `GuiManager.sync_elite_labels`).
- Screen texture: `screenTex` in `fragment_src1` is a 1280x720 copy of the back buffer on **texture unit 1**
  (`instance_renderer.capture_screen`), copied only while a thunder wave plays or the hero is cloaked. All other code
  binds on unit 0 and assumes it, so `capture_screen` restores the active unit.
- `shader.CLOAK_DISTORTION`: True = the "predator" cloak (the hero's silhouette bends the screen copy behind it),
  False = the faint shimmering ghost look.

## Lights & shadows: unfinished work in progress

Added in the last commit (`c2ebb02 preliminary implementation of light sources`):

- Entities have `is_light_source`, `light_shape` ([rx, ry] of an ellipse, ry ≈ 0.55·rx to match the
  perspective) and `light_intensity`. While the instance buffers are built, the renderer collects the light
  positions and sizes into lists that are uploaded as uniform arrays (`lightPos[100]`, `lightShape[100]`,
  `lightIntensity[100]`, `lightSourceCount`).
- `calcPointLight` in `fragment_src1` computes elliptical falloff; the summed result is clamped below by
  `ambientLight` (0.3) and multiplies the texel. There is no light color (`lightColor` is declared but unused).
- Known issues and loose ends:
  - `Item.__init__` sets `is_light_source = True` **unconditionally**, so *every* item (coins, corpses,
    vases, banners...) glows, not just torches/flame pedestals. This is probably why things that should
    look like shadows show up as light blobs.
  - Python does not cap the light count at the shader's array size of 100.
  - Shadows are not implemented: there are empty `### Shadows ###` placeholders in player/monster/item, and
    sizes are defined but unused (`MONSTER_SHADOW_SIZE`, `PROJECTILE_SHADOW_SIZE_DICT`, `Item.get_shadow_size`).
    In the pygame version shadows were separate sprites; that has not been ported.
  - Lights are only collected from characters and items (not projectiles, effects or tiles such as lava).

## Working-tree state (uncommitted at the time of writing)

`main.py` (recreates the GuiManager on the next level, but as a *local* `gui_manager`, since the `global`
statement is missing), `sounds/sound_player.py` (mixer 44100 -> 48000 Hz), `utilities/entity_manager.py`
(re-enabled `fill_map_with_monsters(20)`).

## Conventions for agents

- No test suite or linter, but the pure logic has headless checks: run the `tools/check_*.py` scripts that cover what you changed.
  To verify anything visible, launch the game (from the repo root) and check by eye; a
  short `timeout 15 ./venv/Scripts/python.exe main.py` at least catches import and shader-compile errors.
- Shader code lives in Python triple-quoted strings in `shader.py`. Attribute locations must match
  `instance_renderer.bind_atrib_pointers()` and the instance layout built in the `generate_*` functions.
- Asset paths are relative to the repo root; don't change the working directory.
- `venv/` and `__pycache__/` are ignored, as is anything `*.txt`.
