# Combat Feel — Plan Brief

> Full plan: `context/changes/combat-feel/plan.md`
> Research: `context/changes/combat-feel/research.md`

## What & Why

The user's pain points:
- Combat has only 3 attacks.
- Enemies are easy if you kite.
- There are no combos or physics.

The goal is reflex play: dodge through a telegraphed attack, punish the recovery, launch enemies into walls, each other or lava, and chain hits into combos. All of it is built from the existing art and sounds.

## Starting Point

- **Player:** has no dash, i-frames, knockback or stun.
- **Monster wind-ups:** 0.23–0.42 s of invisible standing still.
- **Monster recovery:** none; the Ettin can swing again immediately.
- **Pain:** doesn't stop monsters.
- **Lava:** impassable and harmless.
- **What's already in place:**
  - one global dt;
  - a single camera call;
  - an unused sprite colour channel on the lit path;
  - sub-stepped collision, so fast motion can't tunnel;
  - two `take_damage` entry points for all damage.

## Desired End State

- SHIFT dashes with i-frames and a blur trail, through monsters and projectiles.
- Every hit gives hit-stop, shake and a white flash.
- **Every hit pushes; heavy hits launch.**
  - Wall and monster slams deal damage and stun.
  - Launched walkers sink into lava and die.
  - Right mouse pulls monsters in a cone.
- **Monsters telegraph, then strike fast, then stay open:**
  - the Ettin holds its raised club;
  - the Bishop's hands glow green;
  - the Lich keeps its eye light.
- LMB presses chain a 3-hit sword combo (mirrored hit 2, heavy finisher).
- Dash-attack lunges, and swapping weapons mid-combo fires immediately with a bonus against stunned monsters.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
| --- | --- | --- | --- |
| Dash input | SHIFT, WSAD direction (mouse when idle) | Dodge sideways while aiming; SPACE stays the consumable | Plan |
| Projectiles vs dash | Pass through | Rewards timing; dashing through a volley feels great | Plan |
| Knockback rule | All hits push; only heavy hits slam or stun | Every hit feels physical without stun-locking wall-pinned enemies | Plan |
| Lava | Launched walkers sink below a glowing cut line (procedural shader effect 5) and die | The most satisfying environmental kill; works for any sprite without art | Plan + review F3 |
| Boss | Lich resists knockback, is never stunned, floats over lava | Keeps the final fight threatening | Plan |
| Combo visuals | Reuse 2 frames; hit 2 mirrored, finisher blurred | No new art; the user accepted the sword-hand swap on hit 2 | Plan |
| Telegraphs | Per monster: Ettin pose hold, Bishop green glow, Lich eye light; no new sounds | Each tell fits the creature; the Ettin isn't magical | Plan |
| Pull | Right-mouse cone yank, weapon-independent, ~3 s cooldown | Cheaper than a new projectile; frees the Necrolight | Plan |
| Hit-stop | Scales `t_ctrl.dt`, timed in real ms | One global dt, so one hook | Research |
| Knockback | Own vector and timer, applied in the sub-step loop, AI suppressed | AI and collision overwrite `speed_vector` every frame | Research |
| Robustness | Fix empty-path crashes and mutate-while-iterating | Knockback and lava kills make both likely | Plan |
| Test content | Gauntlet and lava pool on `test_map` | Only level 4 has lava | Plan |

## Scope

**In scope:**
- dash and i-frames;
- hit-stop, shake and flash;
- knockback, slams and stun;
- lava sink;
- pull;
- per-monster resistance;
- wind-up tells, recovery and pain stagger;
- combo chain, dash-attack and swap follow-ups;
- test map content;
- the crash and iteration fixes.

**Out of scope:**
- power-ups and the roguelite loop;
- new sprites and sounds;
- hit-spark sprites;
- sweeps, charges, spreads and ground zones;
- ranged-AI spacing;
- cooldown HUD;
- level spawn rebalancing.

## Architecture / Approach

**New behaviours** are flags and timers on sprites, checked in the existing state chains (`update_decisions`, `update_animation`). Tunables live in per-name dicts.

**Non-AI motion** (dash, knockback, pull, sink) has its own vector, applied inside the existing sub-stepped movement loop, and suppresses AI and collision side effects while active.

**A new GL-free `utilities/feedback.py`** owns hit-stop, shake and flash timing. It is fed from the two `take_damage` entry points and read by `t_ctrl`, the camera call and the shader. The shader mixes towards white by `v_color.r`.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Feel | Dash and i-frames, hit-stop, shake, flash, test-map gauntlet and lava pool | Hit-stop timer must use real time; no feedback during the cutscene kill |
| 2. Physics | Knockback, slams, stun, lava sink, pull, resistance, crash and iteration fixes | Collision responses overwriting knockback; far-proximity list integrity |
| 3. Enemies | Per-monster tells, faster strikes, recovery windows, pain stagger | Balance: the Lich fight must stay fair |
| 4. Combos | LMB press chain (mirrored hit 2, heavy finisher), dash-attack, swap follow-ups | Attack state edge cases (switch, damage, death mid-combo) |

**Prerequisites:** none beyond the current `main`. The `PITS_SMOKE` run already uses `test_map`.
**Estimated effort:** about 4 sessions, one per phase, each ending with a manual play test.

## Open Risks & Assumptions

- The lava sink's cut line is horizontal in sprite space. It may look slightly off on dying-pose frames (accepted).
- The smoke run doesn't press keys, so dash, combo and pull are verified by manual play only.
- Hit-stop doesn't pause the lava animation, chainfire counters or sounds. That's acceptable at ≤ 120 ms.
- Mirrored hit 2 briefly breaks the "east side casts east" shadow invariant (accepted).

## Success Criteria (Summary)

- Fights on the test map feel like dodge-then-punish: reading tells, dashing through attacks, punishing recovery.
- Launching enemies into walls, each other and lava works reliably, with no freezes, crashes or stun-locks.
- The 3-hit chain, dash-attack and swap follow-ups combine into readable combos.
