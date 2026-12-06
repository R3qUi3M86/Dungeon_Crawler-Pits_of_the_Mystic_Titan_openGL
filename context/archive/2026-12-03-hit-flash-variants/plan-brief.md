# Hit Flash Variants — Plan Brief

> Full plan: `context/changes/hit-flash-variants/plan.md`

## What & Why

Today every hit makes the target flash solid white for 120 ms. It's easy to miss because it overlaps the hit-stop and shake, and full white looks arcade-like for a dark-fantasy game. This change makes the flash softer and longer, ties its strength to the kind of hit, and turns the hero's flash red, so it's always clear whether you hit something or got hit.

## Starting Point

`utilities/feedback.py` sets `color[0] = 1` and fades it linearly over `FLASH_MS = 120` ms of real time. The shader mixes characters towards white by that amount (`shader.py:441`). `monster_hit` already knows whether a hit was heavy or a kill. Characters' `color[2]` channel is unused.

## Desired End State

- Monsters flash white:
  - Light hits: soft (0.35 peak, 150 ms).
  - Heavy hits: stronger (0.85, 320 ms).
  - Kills: strongest (0.95, 380 ms).
  - Each tier holds at its peak for as long as its hit-stop (50 / 90 / 110 ms); see the plan's post-playtest addendum.
- The hero flashes blood red. A hit worth 25% or more of max health gives the strongest flash (0.9, 320 ms); smaller hits scale down to 0.4 and 220 ms.
- The hero's flash holds at its peak for 40 ms; every flash then eases out.
- A weaker hit never cuts a stronger flash short.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Monster tiers | Peak and length both scale (light / heavy / kill) | Brightness and duration together make heavy hits read clearly |
| Overlapping hits | The stronger flash wins; a tie restarts | The flash never visibly drops; same rule as the hit-stop and shake |
| Hero flash | Blood red `(0.8, 0.1, 0.1)`, scaled by damage | Shows how bad a hit was without arcade pure red |
| Hero scale | Damage as a share of max health (full at 25%) | Still makes sense if run stats change max health |
| Fade shape | 40 ms hold, then quadratic ease-out | The peak lasts long enough to register through the hit-stop and shake |
| Tint storage | `color[2]` as a 0/1 flag, behind the existing type-1 gate | Unused channel, already uploaded; no buffer layout change |
| Phasing | A single phase | Two small files plus one call site |

## Scope

**In scope:**
- Flash profiles and the fade in `feedback.py`.
- `hero_hit(hero, damage)` and its call site in `player.py`.
- The red tint in the shader.

**Out of scope:**
- Per-monster colours.
- Flashes that add up.
- Changes to the hit-stop, shake or HUD.
- Instance buffer layout changes.

## Architecture / Approach

`feedback.flash(sprite, peak, length, tint)` stores each flash. One helper computes its hold-then-ease-out value, and both `update()` and the "keep the stronger" check use it. It writes the strength to `color[0]` and the tint flag to `color[2]`. The vertex shader passes `a_color.b` (characters only) as `v_flash_tint`. The fragment shader mixes towards `mix(white, HERO_FLASH_COLOR, v_flash_tint)` by `v_flash`, in the same place as today.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Flash profiles, fade and red hero flash | Every flash variant | The tuning numbers may need a pass after playtesting |

**Prerequisites:** none. This doesn't overlap with `tunable-run-stats`, apart from reading `hero.maxhealth`.
**Estimated effort:** one short session, plus a playtest.

## Open Risks & Assumptions

- The peaks and lengths are starting values. Expect one round of tuning after the playtest.
- The hero's red flash may clash with the red HUD damage overlay. If it feels like too much, lower `HERO_FLASH_PEAK_MAX`.

## Success Criteria (Summary)

- A light hit, a heavy hit and a kill on a monster each look clearly different, and the sprite detail stays readable.
- Getting hit shows a red flash on the hero, and bigger hits are visibly stronger.
- Nothing else (tiles, projectiles, shadows, charge glow, cutscene kills) changes.
