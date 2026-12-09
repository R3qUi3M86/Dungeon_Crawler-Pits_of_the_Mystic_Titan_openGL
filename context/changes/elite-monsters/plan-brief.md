# Elite Monsters — Plan Brief

> Full plan: `context/changes/elite-monsters/plan.md`
> Research: `context/changes/elite-monsters/research.md`

## What & Why

Elite versions of the Ettin and the Dark Bishop appear in randomized packs. They have tiers T1–T9 and up to three affixes: abilities that change how you fight them (shield from the front, explode on death, blink behind you, rise again), not just more HP. This is roadmap S-05. Elites stress-test the builds from S-03 and S-04, because many affixes counter one of the hero's tools.

## Starting Point

Everything about a monster is keyed by its NAME:
- several stats are looked up by name at the moment they are used;
- every monster shares one scale list;
- `take_damage` doesn't know where a hit came from.

The spawn planner already places packs with a seeded rng. The Iron Lich has unlimited summons and no phases.

## Desired End State

On floors 1–3, about 15/25/35% of packs have one elite, at tiers T1–T2 / T2–T4 / T4–T7, with at most one T7+ champion per floor. An elite is tinted in its affix family's colour, scaled by tier, and lit by an aura light. A label shows its tier numeral, plus its name when you get close.

Killing an elite pays a score bonus, 10×tier gold, and a consumable from T5. The Lich's summons are capped at 3 and can be elites, and the Lich gains two phases. G, T and Shift+T spawn any elite for testing.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) | Source |
| --- | --- | --- | --- |
| Tier model | Point budget (tier n = n points) plus named presets about 40% of the time | Random variety plus memorable hand-tuned encounters; scales to endless floors | Research + Plan |
| Tier curve | Compressed to 4 floors (F1 T1–T2, F2 T2–T4, F3 T4–T7), in one function | So the families and signatures are actually met during play-testing | Plan |
| Frequency | 15% of packs on floor 1, +10% per floor, at most 1 elite per pack | Special but seen every floor | Plan |
| Affix set | 17 affixes: 15 S/M-cost plus 2 cheap signatures; L-cost affixes skipped | Every family and tell colour, without new systems such as hero DoT or ground hazards | Plan |
| Rewards | Score × (1+tier), 10×tier gold, a consumable at T5+; nothing for summons | Elites worth engaging; reverses "no monster gold" for elites only | Plan |
| Readability | Tier numeral always, name within about 300 px | Teaches affixes without a tutorial | Plan |
| Iron Lich | Summons capped at 3 that roll elite; phases at 66% (ward fed by its summons) and 33% (blink) | Fixes farmable summons and gives the boss real phases | Plan |
| Undying | Rises once at 50% HP; an overkill or vaporise is final | Simple and predictable; a vaporised body can't get up | Plan + Review |
| Shop-consumable drops | Thunder stone, ward stone and elixir become world pickups using their HUD icons, with a yellow, cyan or white glow | They had no world sprite; reusing the icons needs no new art | Review |
| Elite tint data | Instance floats 10/14/18/22 (`model[i].w`) | Floats 11–13 are the sprite's rotation | Review |
| Debug | G spawns, T cycles the tier, Shift+T forces an affix or preset | Every affix testable on demand | Plan |

## Scope

**In scope:**
- the pure `utilities/elites.py` and `tools/check_elites.py`
- planner and spawn plumbing
- per-instance monster stats and scale
- shader tint, aura light and labels
- rewards, including world pickups for the three shop consumables
- 17 affixes
- presets
- Lich summon cap and phases
- debug keys

**Out of scope:**
- L-cost affixes (Mortar, Necromancer, Mirror images, Titan-touched, Frost)
- hero slow or DoT
- new art or NAMEs
- outline shader
- per-monster HP bars
- elites in fixed spawn lists
- S-06 arena tie-in
- normal-monster depth scaling

## Architecture / Approach

The pure roll logic (`elites.py`, standard library only, plain-string names) is used by `spawn_planner.plan_floor`, which now returns 4-tuples with an `Elite`. The plan flows through `generate_monster` and `summon_new_monster` into `Monster(elite=...)`.

Monster reads every affix-relevant stat from instance fields. Affix behaviour is small gated methods in the existing hooks:
- `take_damage` (now with `kind` and `direction`)
- `count_kill`
- `update_decisions`
- knockback, stun and pull
- `update_eye_lights`

Visuals use free model slots for the tint, one `extra_lights` row, a generalised N-instance ward bubble pass and a new `GuiEliteLabel`.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Core + plumbing + debug | Elites spawn bigger and tougher; rolls checked headlessly | Scale/feet anchoring; regressions from the F1 stat move |
| 2. Readability + rewards | Tint, aura, labels, score, gold and consumable drops (with world pickups for the shop consumables) | Label texture leaks; icon size on the floor |
| 3. Mobility + Assault | Swift, Anchored, Blinker, Phasing, Berserker, Volley, Repulsor | Blinker landing on illegal tiles |
| 4. Damage context + Defense | `take_damage(kind, direction)`; Bulwark, Warded, Thorns | Missing a call site; the ward pass refactor |
| 5. Pack + Death | Commander, Summoner, Volatile, Splinter, Undying | Undying's "fallen" state vs code that treats death as final |
| 6. Signatures + presets | Lich's apprentice, Time-eater, 12 presets at 40% | The Ettin firing a ranged spell |
| 7. Iron Lich | Summon cap, elite summons, two phases | Phase transitions vs the cutscene and win flow |

**Prerequisites:** none (S-05 is independent); the research is complete.
**Estimated effort:** about 7 sessions, one per phase, each play-tested by the user.

## Open Risks & Assumptions

- Gold from elites changes the shop economy; prices may need a re-check after Phase 2.
- The 35×35 HUD icons used as world pickups may look small next to other items; scale them in the texture cell if needed.
- Elite rolls happen after all placement, so S-02 seeds keep their layouts.
- Tanky elites with global hit-stop on every hit may feel stuttery (research F10); not addressed unless play-testing shows it.

## Success Criteria (Summary)

- Elites are recognisable at a glance and each affix makes you change tactics, not just hit longer.
- A full run meets several elites per floor, scaling with depth, and killing them feels rewarding.
- The Iron Lich fight has capped, sometimes elite summons and two distinct phases.
