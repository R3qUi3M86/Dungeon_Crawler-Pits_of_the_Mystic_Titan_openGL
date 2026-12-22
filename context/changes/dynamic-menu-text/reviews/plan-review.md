<!-- PLAN-REVIEW-REPORT -->
# Plan Review: Dynamic menu text, blood palette and the Gorefall title

- **Plan**: context/changes/dynamic-menu-text/plan.md
- **Mode**: Deep (code verified inline: shader `Over`, the import chain, glyph-map sizes measured headlessly)
- **Date**: 2026-12-22
- **Verdict**: SOUND
- **Findings**: 0 critical, 1 warning, 2 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| End-State Alignment | PASS |
| Lean Execution | PASS |
| Architectural Fitness | PASS |
| Blind Spots | WARNING |
| Plan Completeness | WARNING |

## Grounding
6/6 paths ✓ (menu.py, runic_text.py, runic_glyphs.py, shader.py, menu_images.py, build.ps1), symbols ✓ (`Over`,
`GL_wrap_menu_objects`, `RunicText`, `PADDING`, `effects_rect`), brief↔plan ✓, Progress↔Phase ✓ (2+4, 3+7, 5+2 items).
`runic_glyphs.py` imports no `settings`, so a headless check is feasible.

## Findings

### F1 — Runic button hit boxes overlap at the old 90 px spacing

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Blind Spots
- **Location**: Phase 1 §3 / Phase 2 §1–2
- **Detail**: `is_hovered` tests the padded texture rect. Measured: a 62 px button is 96 px tall (~104 px with the bigger
  padding), while the old images were 64 px tall at a 90 px step. The new rects overlap, so two buttons light up and play
  two select sounds. The shop rows (74 px at a 58 px step) already overlap.
- **Fix**: a separate glyph `hit_rect` (the rect deflated by PADDING) used by `is_hovered`; an overlap check in `check_menu_text.py`.
- **Decision**: FIXED

### F2 — Phase 3 grep commands scan venv/

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 3 Automated Verification 3.1
- **Detail**: The command said "outside venv/" but didn't exclude it.
- **Fix**: `--exclude-dir=venv --exclude-dir=context`.
- **Decision**: FIXED

### F3 — No API named for fading off-screen buttons

- **Severity**: 🔍 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Completeness
- **Location**: Phase 2 §2 + Critical Implementation Details
- **Detail**: `update()` hit-tests and plays the sound; calling it for buttons on other screens would light shared-rect
  buttons (Settings, Back) under the mouse.
- **Fix**: `RunicButton.fade()` added to Phase 1 §3, used in Phase 2.
- **Decision**: FIXED
