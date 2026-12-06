# Hit Flash Variants Implementation Plan

## Overview

Make the hit flash readable and fit the dark-fantasy look. Monsters flash white with a strength and length that depend on the hit (light, heavy or kill). The hero flashes blood red, scaled by the damage taken. Every flash holds at its peak briefly and then eases out, and a weaker hit never cuts a stronger flash short. No new art.

## Current State Analysis

- `utilities/feedback.py` owns the flash:
  - `flash(sprite)` stores `[sprite, start_ms]` in `flashes` and sets `sprite.color[0] = 1.0`.
  - `update()` fades it linearly to 0 over `FLASH_MS = 120` of real time (pygame ticks, never `t_ctrl.dt`, because of the hit-stop).
  - `reset()` clears it. `main.py:376,391` call `reset()` on a new game and level, and `main.py:416` calls `update()` every frame.
- Every flash is full white, and every new hit restarts it at 1.0.
- `monster_hit(sprite, killed, heavy)` already knows the hit type. `hero_hit(hero)` takes no damage value: `player.py:731` calls it from `take_damage(self, damage)`.
- In the shader (`utilities/shader.py`):
  - The vertex stage sets `v_flash = (a_object_type == 1) ? a_color.r : 0.0` (line 92) and `v_charge` from `a_color.g` (line 93).
  - The fragment stage does `out_color.rgb = mix(out_color.rgb, vec3(1.0f), v_flash)` (line 441), after lighting, so darkness doesn't hide it, and before the additive charge glow.
- Character colour channels:
  - `.r` is the flash and `.g` is the crossbow charge (hero only).
  - `.b` (`color[2]`) is 0 on monsters, the hero and projectiles, and nothing reads it.
  - `instance_renderer.py:244` (characters) and `:344` (projectiles) already pass `color[2]` into `a_color.b`.
- Projectiles are drawn as type 1 with `color = [0,0,0,1]`, so they never flash. Tiles are type 0 with colour (1,1,1,1), so the type gate keeps them out.
- Ovals and silhouettes return before the flash mix (shader lines 360–380), so they are unaffected.
- Hero max health is `player.py:153` `self.maxhealth = 25`.

## Desired End State

- Monster flashes are white and depend on the hit:

  | Hit | Peak | Length |
  | --- | --- | --- |
  | Light | 0.5 | 180 ms |
  | Heavy | 0.75 | 260 ms |
  | Kill | 0.9 | 300 ms |

- Hero flashes mix towards blood red `(0.8, 0.1, 0.1)`:
  - Peak = `0.4 + 0.5·s` and length = `220 + 100·s` ms, where `s = min(1, damage / (0.25 · hero.maxhealth))`.
  - At 25 max health, a hit of 6 or more is full strength.
- Every flash holds at its peak for 40 ms, then fades to 0 with an ease-out curve over the rest of its length. Timing stays in real time.
- If a new hit's peak is lower than what's left of the current flash, the current flash continues unchanged. Otherwise the new flash replaces it (a tie restarts it, so repeated equal hits keep the flash alive).
- Tiles, projectiles, ovals, silhouettes and the crossbow charge glow look exactly as before.

### Key Discoveries:

- `utilities/feedback.py:39-41,69-76,95-96`: all flash state lives here, so most of the change happens here.
- `utilities/shader.py:92,441`: the only shader lines that read the flash.
- `utilities/instance_renderer.py:244`: `color[2]` already reaches `a_color.b`, so the instance layout doesn't change.
- `entities/characters/player.py:731`: `feedback.hero_hit(self)` sits inside `take_damage(self, damage)`, so `damage` is in scope.
- `utilities/cutscene_manager.py:126` passes `with_feedback=False` and must keep showing no flash.

## What We're NOT Doing

- No damage scaling for monster flashes beyond the three tiers.
- Flashes don't add up when hits overlap (we chose "keep the stronger").
- No flash colours other than white (monsters) and red (hero). No per-monster colours.
- The hit-stop, the shake, the HUD damage overlay and the low-health signals don't change.
- No light-source or bloom effect for the flash.
- The instance buffer layout and the `bind_atrib_pointers()` locations don't change.

## Implementation Approach

1. Replace the single `FLASH_MS` with per-hit flash profiles (peak and length) plus a shared hold time.
2. Store each flash's peak, length and tint in `flashes`. Compute the current value with a helper that `update()` and the "keep the stronger" check in `flash()` both use.
3. Use the unused `color[2]` channel as a 0/1 tint flag. The shader reads it through the same type-1 gate and picks the colour to mix towards.

## Critical Implementation Details

- **Channel reset:** every path that ends a flash (fade finished in `update()`, and `reset()`) must zero `color[2]` as well as `color[0]`. A stale `.b = 1` with `.r = 0` is harmless today, but it would silently turn the hero's next white flash red if a white hero flash were ever added.
- **Hold inside the length:** the length includes the 40 ms hold, so the fade lasts `length − 40` ms. This keeps the table values the total time the flash is visible.

## Phase 1: Flash Profiles, Fade Curve and Red Hero Flash

### Overview

Everything ships in one phase. It's two small edits in `feedback.py` and the shader, plus one call site.

### Changes Required:

#### 1. Flash profiles and fade

**File**: `utilities/feedback.py`

**Intent**: Replace `FLASH_MS` with tunable constants for the three monster tiers, the hero's damage scaling and the hold time. Store each flash's peak, length and tint. Compute its value as hold-then-ease-out. Apply the "keep the stronger" rule in `flash()`.

**Contract**:
- Constants (names are a suggestion; keep them grouped like the existing `HITSTOP_*` and `SHAKE_*` blocks):
  - `FLASH_HOLD_MS = 40`
  - `FLASH_LIGHT_PEAK/MS = 0.5/180`, `FLASH_HEAVY_PEAK/MS = 0.75/260`, `FLASH_KILL_PEAK/MS = 0.9/300`
  - `HERO_FLASH_PEAK_MIN/MAX = 0.4/0.9`, `HERO_FLASH_MS_MIN/MAX = 220/320`, `HERO_FLASH_FULL_SHARE = 0.25`
- `flashes` entries become `[sprite, start_ms, peak, length_ms]`.
- A helper computes a flash's value at time `now`:
  - `peak` while `elapsed < FLASH_HOLD_MS`.
  - Then `peak · (1 − u)²`, with `u = (elapsed − hold) / (length − hold)`.
  - 0 once `u ≥ 1`.
- `flash(sprite, peak, length_ms, tint=0.0)`:
  - If the sprite already has a flash whose current value is greater than `peak`, return without changing anything.
  - Otherwise store the new entry and set `sprite.color[0] = peak` and `sprite.color[2] = tint`.
- `monster_hit(sprite, killed, heavy=False)` picks the kill, heavy or light profile. Kill wins over heavy. The hit-stop and shake logic stays unchanged.
- `hero_hit(hero, damage)`:
  - `s = min(1, max(0, damage) / (HERO_FLASH_FULL_SHARE · hero.maxhealth))`.
  - Peak and length interpolate between their MIN and MAX by `s`.
  - Calls `flash(hero, peak, length, tint=1.0)` and keeps `shake(SHAKE_HERO_HIT)`.
- `update()` writes the helper's value to `color[0]`. When a flash ends, it zeroes `color[0]` and `color[2]` and removes the entry.
- `reset()` zeroes both channels on every flashed sprite.
- Update the module docstring ("white hit flash" → "hit flash").

#### 2. Hero call site

**File**: `entities/characters/player.py`

**Intent**: Pass the damage so the hero flash can scale with it.

**Contract**: `take_damage` calls `feedback.hero_hit(self, damage)` (line 731).

#### 3. Shader tint

**File**: `utilities/shader.py`

**Intent**: Mix towards blood red instead of white when the character's tint flag is set.

**Contract**:
- Vertex: a new `out float v_flash_tint = (a_object_type == 1) ? a_color.b : 0.0;`. The fragment shader gets a matching `in`. Update the comments on `v_flash` (no longer "white") and on the new varying (characters only; `.b` = hero red tint).
- Fragment: a new `const vec3 HERO_FLASH_COLOR = vec3(0.8f, 0.1f, 0.1f);` next to `CHARGE_GLOW_COLOR`.
- Line 441 becomes a mix towards `mix(vec3(1.0f), HERO_FLASH_COLOR, v_flash_tint)` by `v_flash`. It stays in the same place: after lighting, before the charge glow.

### Success Criteria:

#### Automated Verification:

- `feedback.py` and `player.py` compile: `./venv/Scripts/python.exe -m py_compile utilities/feedback.py entities/characters/player.py`
- No stale `FLASH_MS` reference remains: `grep -rn "FLASH_MS\b" --include=*.py .` returns nothing outside venv
- Every `hero_hit` call passes the damage: `grep -rn "hero_hit(" --include=*.py .` shows only the two-argument form

#### Manual Verification:

- Light sword hits on an Ettin give a soft white flash, and the sprite detail stays visible.
- Heavy hits (sword dash slam, black-hole collapse) flash brighter and longer than light hits.
- A killing blow flashes brightest and longest.
- Hitting a monster with a light hit right after a heavy one doesn't make its flash visibly dim or jump.
- The hero flashes red when hit. A bigger hit (e.g. an explosion or the boss) is visibly stronger than a small one.
- The crossbow charge glow, character shadows (ovals and silhouettes), projectiles and tiles look unchanged.
- The boss cutscene (level 4) still kills its monsters without a flash.
- The shader compiles (the game reaches the main menu without errors; the user checks).

**Implementation Note**: After the automated verification passes, pause for the user's manual playtest before closing the change.

---

## Testing Strategy

### Manual Testing Steps:

1. Start a game and land a few light sword hits on one monster. The flash is clearly visible but soft white.
2. Dash-slam a monster, then collapse a black hole on a group. Both flash stronger and longer.
3. Kill a monster. It gives the strongest flash.
4. Do a heavy hit and follow it at once with light hits. The flash doesn't drop.
5. Take hits from different monsters and projectiles. The hero flashes red, stronger for bigger damage.
6. Charge the crossbow while being hit. The red flash and the green glow both show.
7. Go through a level transition and a new game. No sprite stays tinted (`reset()` clears both channels).

## Performance Considerations

There's one extra varying and one extra `mix` per fragment, and nothing new per frame in Python beyond what `update()` already does. The cost is negligible.

## References

- Change notes: `context/changes/hit-flash-variants/change.md`
- Original flash: `context/archive/2026-12-03-combat-feel/plan.md`
- Colour channel conventions: `context/archive/2026-12-03-combat-changes/plan.md`
- `utilities/feedback.py:39-76`, `utilities/shader.py:92,441`, `entities/characters/player.py:731`

## Addendum: Post-Playtest Tuning (2026-12-07)

After the first playtest, heavy and light hits were too hard to tell apart, so the monster tiers were changed:

| Hit | Peak | Hold at peak | Total length |
| --- | --- | --- | --- |
| Light | 0.35 | 50 ms (`HITSTOP_HIT_MS`) | 150 ms |
| Heavy | 0.85 | 90 ms (`HITSTOP_HEAVY_MS`) | 320 ms |
| Kill | 0.95 | 110 ms (`HITSTOP_KILL_MS`) | 380 ms |

- `flash()` takes a `hold_ms` argument (default `FLASH_HOLD_MS = 40`, still used by the hero), and `flashes` entries carry it as a fifth field.
- Each monster tier holds at its peak for as long as its hit-stop, so a heavy flash stays fully lit through the whole freeze while a light one is already fading.
- From the implementation review (F3): player projectiles hitting a monster now pass `heavy=projectile_sprite.is_heavy` (`utilities/collision_manager.py`), so necro balls and charged piercing bolts get the heavy flash, hit-stop and shake, matching their heavy knockback.

## Progress

> Convention: `- [ ]` pending, `- [x]` done. Append ` — <commit sha>` when a step lands. Do not rename step titles. See `references/progress-format.md`.

### Phase 1: Flash Profiles, Fade Curve and Red Hero Flash

#### Automated

- [x] 1.1 feedback.py and player.py compile — 4372aa5
- [x] 1.2 No stale FLASH_MS reference remains — 4372aa5
- [x] 1.3 Every hero_hit call passes the damage — 4372aa5

#### Manual

- [x] 1.4 Light hits give a soft white flash with detail visible — 4372aa5
- [x] 1.5 Heavy hits flash brighter and longer than light hits — 4372aa5
- [x] 1.6 A killing blow flashes brightest and longest — 4372aa5
- [x] 1.7 A light hit after a heavy one doesn't dim the flash — 4372aa5
- [x] 1.8 Hero flashes red, scaled by damage — 4372aa5
- [x] 1.9 Charge glow, shadows, projectiles and tiles unchanged — 4372aa5
- [x] 1.10 Boss cutscene kills still show no flash — 4372aa5
- [x] 1.11 Shader compiles; the game reaches the main menu — 4372aa5
