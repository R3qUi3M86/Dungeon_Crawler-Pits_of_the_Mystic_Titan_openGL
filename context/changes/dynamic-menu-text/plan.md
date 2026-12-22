# Dynamic menu text, blood palette and the Gorefall title — Implementation Plan

## Overview

Every menu screen draws its text with `RunicText` / `RunicButton` (ComicRunes glyph maps lit by the gui shader's effect 3),
the way the shop, upgrade, results and map-select screens already do. The pre-rendered text images and the 10-frame button
animations are deleted. All menu text gets a blood palette: dark ruby letters that light up to deep crimson with a soft red
halo on hover/select. The game is renamed **Gorefall**: a big, slowly pulsing title on the main menu, the window caption,
the exe name and the docs.

## Current State Analysis

Two text systems live side by side in `utilities/menu.py`:

- **Old, image-based** (main, settings, pause, yes/no, the victory text, map-select's Back): `images/menu/menu_images.py`
  loads 7 text images (`title.png`, `game_paused.png`, `settings.png`, `sound_volume.png`, `leave_game_question.png`,
  `quit_question.png`, `scores.png`) and 10 buttons x 10 frames (`buttons/<name>/<name>_01..10.png`). They are wrapped in
  `GL_wraper`s in `GL_wrap_menu_objects()` (`menu.py:234`). Hover is a frame index animated by `animate_button`
  (`menu.py:718`), `BUTTON_ANIM_INDICES` and `descend_animation_on_not_selected_buttons` (`menu.py:735`). Hit tests use one
  rect per button in a long `if/elif` chain in `menu()` (`menu.py:1208-1342`). Keyboard selection is the string
  `selected_button` plus the bottom-to-top lists `MAIN_MENU_BUTTONS`, `SETTINGS_MENU_BUTTONS`, `PAUSE_MENU_BUTTONS` and
  `YES_NO_MENU_BUTTONS`.
- **New, dynamic** (`utilities/runic_text.py`, `utilities/runic_glyphs.py`, effect 3 in `utilities/shader.py:800`):
  `RunicText(text, size, center, palette)` and `RunicButton` (hover/selected highlight 0..1, `HIGHLIGHT_STEP` 0.05 per frame,
  plays the select sound when it leaves 0). Each screen has its own `select_*` / `clear_*` helpers, and mouse hover clears
  the keyboard selection.
- **Colours**: the shader hard-codes slate (button, palette 0) and teal-steel (title, palette 1) idle colours, glowing to
  cyan `(134,208,214)`. The glyph texture uses A = glyph, R = blurred height map, G = drop shadow; **B is unused (0)**.
  `PADDING = 10` px.
- **Name**: `settings.py:24` sets the caption "Pits of the Mystic Titan", `build.ps1:10` sets `$name = 'PitsOfTheMysticTitan'`,
  and `AGENTS.md`, `context/foundation/art-style.md` and `roadmap.md` use the old name in their headers.

## Desired End State

- No menu screen loads or draws a pre-rendered text image. `menu_images.py` loads only the background and the slider parts.
  The text PNG/PSD files and `images/menu/buttons/` are gone from the repo.
- Every menu button is a `RunicButton`. They all share one hover/keyboard model and the same select sound, and keep the
  positions of the images they replace.
- Idle buttons are dark ruby, idle labels and titles a darker old-blood red. Hover or keyboard selection ramps the letters to
  bright crimson with a red halo around the glyphs. The shop, upgrade, results and map screens get this too, with no code
  change of their own.
- The main menu shows "Gorefall" large (~110 px), always half-lit in crimson, pulsing slowly like a heartbeat.
- The window caption says "Gorefall". `./build.ps1` builds `dist/Gorefall/Gorefall.exe`. `AGENTS.md` and the foundation docs
  use the new name.
- `tools/check_menu_text.py` renders every menu string headlessly and passes.

### Key Discoveries:

- The only code that uses the old sprites is `utilities/menu.py`. `main.py:822` only calls `menu.GL_wrap_menu_objects()`.
- `build.ps1` copies every `.png` under `images/`, so deleting the files also takes them out of the exe. No build change is
  needed for that.
- `runic_glyphs.py` is pure (pygame + numpy, no GL), so a headless check can render glyph maps like the other `tools/check_*.py`.
- RunicText `center` is in menu coordinates (x relative to the screen centre, y from the top), the same as the old rects, so
  the old `rect.center` values carry over 1:1.
- The sliders derive their positions from `effects_rect.center` / `music_rect.center` (`menu.py:161,174`) and from the hard-coded
  665 px bar math. Those centres must stay the same numbers (`(-400,380)`, `(-400,470)`).
- `CURRENT_MAP_GLOW` (0.65, map-select) and the highlighted best-runs row (`highlight=1.0` on title-palette text) both go
  through effect 3, so they turn crimson automatically.

## What We're NOT Doing

- No HUD recolour: `fonts/fonts.py` (ammo, pickup labels) stays pale white/orange.
- No re-layout: every text sits where its image sat.
- No new menu background (`images/menu/main.png` has your uncommitted art; it is not touched) and no slider restyle.
- No migration of `dist/PitsOfTheMysticTitan/scores.json` to `dist/Gorefall/`: a freshly built copy starts with an empty score
  table. `scores.json` in the repo root (dev runs) is unaffected.
- No repo folder rename, and no rename of the music track names or the in-game lore beyond the victory text.
- The agent does not launch the game. You do all visual testing.

## Implementation Approach

The palette goes first, because it can be seen at once on the four screens that already use `RunicText`. That also settles
the colours before the old screens adopt them. Then the old screens are converted to `RunicText` / `RunicButton` with one
shared selection model, which removes the frame-index machinery. Last, once nothing references them, the image files are
deleted and the name changes everywhere.

## Critical Implementation Details

- **Halo vs padding**: textures repeat, so edge texels must stay empty (the `PADDING` comment in `runic_glyphs.py`). The
  halo blur's reach (about 3 sigma) plus 2 px must fit inside `PADDING`. `tools/check_menu_text.py` enforces this by checking
  that the outer 1 px border of every rendered map is zero in all channels.
- **Buttons off the current screen**: the old code let every button not under the mouse fade down every frame, wherever it
  sat. A `RunicButton` only animates when `update()` is called, so a button left lit when its screen closes (Settings ->
  click) would still be lit when you come back, and its select sound would not play. Fade down every button that is not on
  the current screen each frame, and clear the keyboard selection on every screen change.

## Phase 1: Blood palette and halo

### Overview

Recolour effect 3 to the blood palette and add the crimson halo. This changes the shop, upgrade, results and map-select
screens right away.

### Changes Required:

#### 1. Halo map in the glyph texture

**File**: `utilities/runic_glyphs.py`

**Intent**: Fill the unused B channel with a wide, soft blur of the glyph mask, so the shader can draw a halo around the
letters. Raise `PADDING` so the halo is never clipped.

**Contract**: the channels become A = glyph, R = height, G = shadow, **B = halo** (the glyph mask blurred with a new
`HALO_SIGMA` of about 3.5, normalised so the blur is about 1.0 right at the stroke and falls off outward). `PADDING` rises to
cover `3*HALO_SIGMA + 2` (about 13-14 px). Update the module comment to list the channels.

#### 2. Blood palette in the shader

**File**: `utilities/shader.py` (`RunicText()` in `fragment_src2`, around line 796)

**Intent**: Replace the slate/teal idle colours and the cyan glow with the blood palette. Composite the halo under the
glyph, scaled by the glow. Add a third palette for the game title.

**Contract**: `palette` 0 = button, 1 = title/label, 2 = game title. Starting colours (tunable constants, from the
art-style palette):

| | Idle | Lit (glow = 1) |
| --- | --- | --- |
| 0 button | dark ruby ~`(110, 18, 26)` | crimson ~`(204, 26, 26)` (#CC1A1A Hit red) |
| 1 title/label | old blood ~`(88, 16, 16)`, darker than the buttons | crimson, as above |
| 2 game title | as 1 | crimson, as above |

Halo: colour ~ Fresh blood `(142, 15, 15)`, alpha = `maps.b * glow * HALO_STRENGTH` (about 0.8). It is composited after the
drop shadow and before the glyph fill (`Over(shadow) -> Over(halo) -> Over(fill)`). Palette 2 has a small base halo even at
glow 0, so the title always looks lit. For palette 2 the glow is uniform across the text (no spread from the middle), so
the pulse brightens the whole word evenly. Update the shader comment (no longer "glows cyan").

#### 3. Palette constants

**File**: `utilities/runic_text.py`

**Intent**: Name the new palette and update the comments that describe the colours.

**Contract**: `BUTTON_PALETTE = 0` (dark ruby, crimson on hover), `TITLE_PALETTE = 1` (old blood), new
`GAME_TITLE_PALETTE = 2`. The module comment no longer says "styled like the pre-made menu text images" (those are going away).

Hit box: `RunicText` keeps a separate `hit_rect` = `self.rect` deflated by `runic_glyphs.PADDING` on each side (the glyph
box). `set_text` refreshes it, and `RunicButton.is_hovered` tests it instead of `self.rect`. The draw quad keeps the full
padded rect. Without this, buttons 90 px apart (measured: a 62 px button's texture is 96 px tall, ~104 with the bigger
padding) and the 58 px shop rows have overlapping hover areas, with two buttons lit and two select sounds.

New `RunicButton.fade()`: `highlight -= HIGHLIGHT_STEP`, clamped at 0, with no hit test and no sound. Phase 2 calls it for
the buttons that are not on the current screen.

#### 4. Headless text check

**File**: `tools/check_menu_text.py` (new)

**Intent**: Catch halo clipping and broken strings without a window, like the other check scripts.

**Contract**: render `render_glyph_maps` for every string the menus use (a list in the script: the button labels, titles,
yes/no questions, victory lines, "Gorefall" at the title size, and the longest dynamic texts such as a shop detail line),
at their sizes. Check that the outer 1 px border is 0 in all four channels, that B is non-zero somewhere, and that the
surface size is even. Also check that the glyph hit boxes (the rendered size minus `PADDING` on each side) of vertical
neighbours at the menu's positions don't overlap: the main/pause columns at y 310/400/490 (size 62), Effects/Music at y
380/470, and two shop rows 58 px apart (size 44). Print `OK` or name the string that failed. It needs a pygame font init but no display (follow how
other tools import pure modules headlessly).

### Success Criteria:

#### Automated Verification:

- The headless text check passes: `./venv/Scripts/python.exe tools/check_menu_text.py`
- The changed modules compile: `./venv/Scripts/python.exe -m py_compile utilities/runic_glyphs.py utilities/runic_text.py utilities/shader.py`

#### Manual Verification:

- Shop, upgrade, results and map-select text is dark ruby/old-blood red when idle, and readable on the menu background
- Hovering or keyboard-selecting a button ramps it to crimson with a soft red halo; the halo is not cut off at the text edges
- The remembered start map (map-select) and your row in the best-runs table glow crimson
- Faded (unaffordable) shop entries still read as faded

**Implementation Note**: After this phase, pause for your confirmation (you tune the colours by eye) before Phase 2.

---

## Phase 2: Dynamic text on the old screens

### Overview

Convert the main, settings, pause and yes/no screens, the map-select Back button and the victory text to
`RunicText` / `RunicButton`, with one shared selection model. Remove the frame-index machinery.

### Changes Required:

#### 1. Texts and buttons

**File**: `utilities/menu.py`

**Intent**: Build every old-style text as a `RunicText` / `RunicButton` once, at the old image's centre, inside
`GL_wrap_menu_objects()` (GL must exist; it runs once from `main.py:822`).

**Contract**:

- Buttons (`RunicButton`, size 62, centre = the old rect centre): New game `(0,310)`, Settings `(0,400)`, Quit `(0,490)`,
  Resume `(0,310)`, Leave game `(0,490)`, Effects `(-400,380)`, Music `(-400,470)`, Back `(screen_width//2-120,
  screen_height-80)`, Yes `(-120,440)`, No `(150,440)`. One object per button name; Settings is shared by main and pause,
  Back by settings and map-select (same positions as today).
- Keep the button name constants (`NEW_GAME_BUTTON` ...) but move them from `menu_images.py` into `menu.py`. Keep a dict of
  name -> `RunicButton`.
- Titles (`RunicText`, title palette, ~64): "Settings" `(0,134)`, "Game paused" `(0,134)`; "Sound volume" ~56 at `(100,280)`.
- Questions: two `RunicText` lines each, ~52, centred around the old y (leave `(0,300)`, quit `(0,280)`):
  "Do you want to leave" / "the current game?" and "Are you sure you want" / "to quit the game?".
- Game title: `RunicText("Gorefall", ~110, (0,134), GAME_TITLE_PALETTE)`.
- `effects_rect` / `music_rect` / `back_rect` and the other `*_rect` globals that are used only for hit tests go away (use
  `button.is_hovered`). Keep the slider centres numerically unchanged (`(-400+500, 380+2)` etc.) as constants, not derived
  from removed rects.

#### 2. Shared selection model

**File**: `utilities/menu.py`

**Intent**: The old screens behave like the new ones. The mouse hover lights a button and clears the keyboard selection;
Up/Down cycle a top-to-bottom list (wrapping); Enter uses the selected button; the sound comes from `RunicButton.update`.

**Contract**:

- Per screen, an ordered top-to-bottom list of button names: main `[New game, Settings, Quit]`, settings
  `[Effects, Music, Back]`, pause `[Resume, Settings, Leave game]`, yes/no `[Yes, No]`. Up = previous, Down = next. The first
  press with nothing selected picks the screen's default, as today: New game, Effects, Resume, No.
- `selected_button` stays the name string, so `enter_selected_option(name)`, `increment_option` / `decrement_option`
  (Effects/Music: selected, or hovered via `is_hovered`) and `go_back_or_quit_prompt` keep their logic. Mirror the selection
  into each `RunicButton.selected`.
- Each frame: `update(m_x, m_y)` the current screen's buttons (a click on the hovered one -> `enter_selected_option`;
  settings keeps LMB = louder and RMB = quieter on Effects/Music). Every button not on the current screen gets `fade()`
  (Phase 1 §3, never `update()`: Settings and Back share rects across screens), and the
  selection is cleared when the screen changes (see Critical Implementation Details).
- Delete `animate_button`, `descend_animation_on_not_selected_buttons`, `BUTTON_ANIM_INDICES`, `BUTTON_GL_W`, the per-button
  `*_index` globals, `ASCENDING`/`DESCENDING`, the commented-out `BUTTON_IMAGES`, and the old per-button `if/elif` hover chain.
- The map-select screen uses the Back `RunicButton` in place of `back_button_w`.

#### 3. Pulsing title

**File**: `utilities/menu.py`

**Intent**: The Gorefall title breathes slowly.

**Contract**: on the main menu, draw the title with `highlight = TITLE_PULSE_BASE + TITLE_PULSE_DEPTH * sin(2π t /
TITLE_PULSE_PERIOD)`, with `t` from `pygame.time.get_ticks()` (starting values 0.55, 0.2, 2.4 s, module constants). The
pulse keeps running during fades.

#### 4. Victory text

**File**: `utilities/menu.py` (`build_results_texts`, `draw_results_screen`)

**Intent**: Replace `scores.png` with runic lines in the results screen's left column.

**Contract**: a `"victory"` list of title-palette `RunicText`s, ~44 px, centred at `RESULTS_LEFT_X`, stacked from about
y 180 so they end above the buttons at y 620:

    You have defeated
    the Iron Lich and placed
    his eye back in its place.
    (blank gap)
    The gate to the underworld
    is now closed for good.

Drop `victory_text_w`, `VICTORY_SCALE` and `victory_rect`.

#### 5. Drawing

**File**: `utilities/menu.py` (`draw_menu_elements` and the `draw_*` helpers)

**Intent**: Draw the new texts and buttons instead of the image wrappers. The slider draw code stays.

**Contract**: the same screen flags and branch order as today; only the drawn objects change.

### Success Criteria:

#### Automated Verification:

- The headless text check passes (it now covers the new strings): `./venv/Scripts/python.exe tools/check_menu_text.py`
- `menu.py` compiles: `./venv/Scripts/python.exe -m py_compile utilities/menu.py`
- No old button machinery is left: `grep -nE "animate_button|BUTTON_ANIM_INDICES|_button_texels|_text_texel|victory_text_w" utilities/menu.py` prints nothing

#### Manual Verification:

- Main menu: the pulsing "Gorefall" title, New game / Settings / Quit in ruby, hover and Up/Down + Enter work, one select sound per button lit
- Settings: the title, "Sound volume", Effects/Music (LMB louder, RMB quieter, Left/Right when selected), sliders still drag and line up with their labels, Back and ESC return to the right screen (main or pause)
- Pause (ESC in a run): Resume, Settings, Leave game; Leave -> the two-line question; Yes/No (No is the default selection)
- Quit from the main menu shows the quit question; No returns, Yes exits
- Map-select: Back works and glows like the other buttons
- Coming back to a screen shows no button still lit from before
- Beating the Iron Lich shows the six victory lines in the left column, clear of the buttons

**Implementation Note**: After this phase, pause for your confirmation before Phase 3.

---

## Phase 3: Retire the assets and rename to Gorefall

### Overview

Delete the image text, trim the loader, and change the name everywhere it shows.

### Changes Required:

#### 1. Image loader

**File**: `images/menu/menu_images.py`

**Intent**: Load only the background and the slider parts.

**Contract**: remove the `#Texts` and `#Buttons` sections, the button name constants (now in `menu.py`), the menu button
lists and `MENU_BUTTON_IMAGE_SETS`.

#### 2. Delete the retired files

**Files**: `images/menu/title.png`, `title.psd`, `game_paused.png`, `settings.png`, `settings.psd`, `sound_volume.png`,
`leave_game_question.png`, `quit_question.png`, `scores.png`, and all of `images/menu/buttons/` (`git rm`).

**Intent**: Remove the pre-rendered text; git history keeps it.

**Contract**: do not touch `main.png`, `main_concept_*.psd`, `images/menu/old/` or `slider/`.

#### 3. Rename

**Files**: `settings.py:24` (caption "Gorefall"), `build.ps1` (`$name = 'Gorefall'` and the header comment),
`AGENTS.md` (title line, the `dist/` path, and the menu-text notes if any), `context/foundation/art-style.md` (frontmatter
`project`, and the "Title and buttons" row: now dynamic runic text in the blood palette), `context/foundation/roadmap.md`
(frontmatter `project` and the `# Roadmap:` heading).

**Intent**: One name wherever the player or a future agent looks.

**Contract**: the prose in `roadmap.md` that describes history may keep the old name where it means the old game. Change only
the headers and the current-name references.

### Success Criteria:

#### Automated Verification:

- No code loads a removed file: `grep -rnE "title\.png|game_paused|sound_volume\.png|question\.png|scores\.png|menu/buttons" --include=*.py --exclude-dir=venv --exclude-dir=context .` prints nothing
- The removed files are gone: `git status --short images/menu` lists them as deleted, and `images/menu/buttons/` does not exist
- The old name is gone from code and build: `grep -rn "Mystic Titan\|PitsOfTheMysticTitan" settings.py build.ps1 main.py utilities` prints nothing
- Everything compiles: `./venv/Scripts/python.exe -m py_compile images/menu/menu_images.py utilities/menu.py settings.py`
- The text check still passes: `./venv/Scripts/python.exe tools/check_menu_text.py`

#### Manual Verification:

- The game launches; the window caption reads "Gorefall"; every menu screen looks as it did after Phase 2
- `./build.ps1` builds `dist/Gorefall/Gorefall.exe`, which starts and shows the menus (no missing-file crash)

---

## Testing Strategy

### Unit Tests:

- None (no test suite). `tools/check_menu_text.py` covers the pure part: every menu string renders, the halo stays inside
  the padding, the sizes are even.

### Manual Testing Steps:

1. Main menu: watch the title pulse; hover each button, then use Up/Down/Enter only.
2. Settings from the main menu and from pause; change both volumes by click, right-click, Left/Right and drag; Back and ESC.
3. Pause -> Leave game -> No, then Yes; main menu -> Quit -> No.
4. Map-select -> Back; start a run; finish a floor (upgrade + shop in red); die (results); beat the boss (victory lines).
5. Build the exe and run it once.

## Performance Considerations

The halo blur adds one more Gaussian pass per `set_text`, on the CPU, only when text changes (the shop refreshes after a
purchase). The textures get about 8 px bigger on each side. Negligible. The title pulse only changes a float per frame.

## References

- Newer pattern: `utilities/runic_text.py`, the shop screen `utilities/menu.py:642-716`
- Shader effect 3: `utilities/shader.py:796-826`
- Palette source: `context/foundation/art-style.md` section 3 (Old blood, Fresh blood, Hit red)
- Prior changes that introduced the runic text: `context/archive/2026-12-08-floor-upgrade-choice`, `context/archive/2026-12-08-gold-shop`

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Blood palette and halo

#### Automated

- [x] 1.1 The headless text check passes — 489e140
- [x] 1.2 The changed modules compile — 489e140

#### Manual

- [x] 1.3 Runic text on shop/upgrade/results/map-select is ruby/old-blood when idle and readable — 489e140
- [x] 1.4 Hover/selection ramps to crimson with an unclipped red halo — 489e140
- [x] 1.5 The remembered start map and your best-runs row glow crimson — 489e140
- [x] 1.6 Faded shop entries still read as faded — 489e140

### Phase 2: Dynamic text on the old screens

#### Automated

- [x] 2.1 The headless text check passes with the new strings — ca16761
- [x] 2.2 menu.py compiles — ca16761
- [x] 2.3 No old button machinery is left in menu.py — ca16761

#### Manual

- [x] 2.4 Main menu: pulsing Gorefall title, buttons work by mouse and keyboard — ca16761
- [x] 2.5 Settings: labels, volume controls, sliders aligned, Back/ESC — ca16761
- [x] 2.6 Pause and the leave question work, No is the default — ca16761
- [x] 2.7 The quit question works from the main menu — ca16761
- [x] 2.8 Map-select Back works and glows — ca16761
- [x] 2.9 No button is still lit when you come back to a screen — ca16761
- [x] 2.10 The victory lines show in the left column, clear of the buttons — ca16761

### Phase 3: Retire the assets and rename to Gorefall

#### Automated

- [x] 3.1 No code loads a removed file — 1c8800e
- [x] 3.2 The removed files are gone — 1c8800e
- [x] 3.3 The old name is gone from code and build — 1c8800e
- [x] 3.4 Everything compiles — 1c8800e
- [x] 3.5 The text check still passes — 1c8800e

#### Manual

- [x] 3.6 The game launches with the caption "Gorefall" and the menus are unchanged — 1c8800e
- [x] 3.7 build.ps1 builds dist/Gorefall/Gorefall.exe and it runs — 1c8800e
