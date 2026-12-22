# Dynamic menu text, blood palette and the Gorefall title — Plan Brief

> Full plan: `context/changes/dynamic-menu-text/plan.md`

## What & Why

The menus use two text systems: old pre-rendered images (title, screen titles, 10 buttons x 10 animation frames) and the
newer dynamic runic text that the shop, upgrade, results and map screens use. This change puts every screen on the dynamic
text, gives all menu text a blood palette (dark ruby letters that light up to deep crimson with a red halo), and renames the
game **Gorefall**.

## Starting Point

`utilities/menu.py` draws the main, settings, pause, yes/no and victory screens from `images/menu/*.png` and
`images/menu/buttons/`, with a frame-index hover animation and a long per-button hit-test chain. `RunicText` / `RunicButton`
(`utilities/runic_text.py`) and the gui shader's effect 3 already render text dynamically, but in slate/teal with a cyan glow.

## Desired End State

Every menu text is a `RunicText` / `RunicButton` in the old positions, with one shared hover/keyboard model. Idle text is
ruby or old blood; hovered or selected buttons glow crimson with a halo. The main menu shows a big, slowly pulsing
"Gorefall". The image files are deleted, and the window caption, the exe (`dist/Gorefall/`) and the docs carry the new name.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Non-button text colour | Darker old-blood red; buttons a brighter ruby | One blood palette, and you can still tell what's clickable |
| Glow | Recolour ramp + a soft halo from a new B-channel blur map | A real "glowing blood" look; the B channel was free |
| Game title | ~110 px, always half-lit crimson, slow heartbeat pulse | It's the brand mark and should look alive |
| Layout | Keep every old position | The sliders and the art-brief coordinates stay valid; low risk |
| Old files | Delete (git keeps history) | Smaller build, nothing loads them by accident |
| Rename scope | Caption, title, exe name, AGENTS.md, foundation docs | One name everywhere; the repo folder stays |
| HUD | Unchanged | Red HUD text would fight the blood and hit flash |
| Victory text | The same story, typos fixed, no "TITAN"/"demo" lines | Keeps the lore, fits the new name |

## Scope

**In scope:**
- The blood palette + halo in the shader and glyph maps (all menu screens)
- Converting main, settings, pause, yes/no, victory and map-select Back to dynamic text, with a shared selection model
- The pulsing Gorefall title
- Deleting the retired PNG/PSD files, trimming `menu_images.py`
- The rename in `settings.py`, `build.ps1`, `AGENTS.md`, `art-style.md`, `roadmap.md`
- The headless check `tools/check_menu_text.py`

**Out of scope:**
- The HUD fonts, a new menu background, slider art, re-layout
- Migrating `scores.json` from an old `dist/PitsOfTheMysticTitan/` build
- Renaming the repo folder

## Architecture / Approach

`runic_glyphs.py` adds a halo map (a wide glyph blur) in the unused B channel, with more padding. Shader effect 3 composites
shadow -> halo -> fill, with three palettes (button, title, game title). `menu.py` builds one `RunicButton` per button name in
`GL_wrap_menu_objects()`, keeps `selected_button` as the name string for the existing action logic, and replaces the
frame-index animation with `RunicButton.update` plus a fade-down for buttons off the current screen. The title's highlight is
a sine of time.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Blood palette + halo | Red text and halo on the 4 screens already on runic text; the headless check | Dark red readability on the dark background (tuned by eye) |
| 2. Dynamic text on the old screens | Main/settings/pause/yes-no/victory/Back in runic text; the pulsing title; the old machinery removed | Selection/hover regressions (stale lit buttons, slider alignment) |
| 3. Retire + rename | Files deleted, loader trimmed, Gorefall everywhere | A missed reference -> a missing-file crash at startup |

**Prerequisites:** none. The uncommitted `main.png` / music changes in the working tree are left alone.
**Estimated effort:** ~2 sessions across 3 phases.

## Open Risks & Assumptions

- The starting RGB values are guesses from the art-style palette; expect a tuning pass by eye in Phase 1.
- A packaged build's high scores don't carry over to the renamed `dist/Gorefall/` folder.
- The ComicRunes glyph widths differ a little from the old images, so hit boxes change size slightly (they follow the text).

## Success Criteria (Summary)

- No menu shows a pre-rendered text image; every button glows ruby -> crimson the same way, by mouse or keyboard
- The main menu says "Gorefall" with a slow pulse; the window and the exe are named Gorefall
- `tools/check_menu_text.py` passes and nothing references the deleted files
