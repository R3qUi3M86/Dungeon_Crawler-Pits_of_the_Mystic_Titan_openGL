# Combat Changes — Plan Brief

> Full plan: `context/changes/combat-changes/plan.md`

## What & Why

The dash (SHIFT) and the Pull (RMB) work with every weapon, so the weapons barely differ beyond their damage. The crossbow fires so slowly (about 1.5 s per shot) that it isn't worth using.

This change makes RMB a per-weapon alternative attack:
- **Sword:** the dash.
- **Crossbow:** a charged piercing shot, plus a base fire rate about 4x faster.
- **Necrolight:** a black hole that pulls monsters in, then collapses in a burst.

The alts are designed to chain into each other's combos.

## Starting Point

- **Pull and dash:** from the combat-feel change. Pull is a cone yank on RMB with a 3 s cooldown. The dash is on SHIFT with i-frames and a lunge when you attack out of it.
- **Projectiles:** each stops on its first hit and has no travel cap.
- **Monsters:** have a knockback, slam and stun system with per-monster resistance (the Lich takes 0.15).
- **Shader:** effects 1–6 are in use.
- **HUD:** shows no cooldowns.

## Desired End State

- **Sword:** RMB dashes, and the dash-attack lunge still works. SHIFT and Pull are gone.
- **Crossbow:**
  - Holding LMB fires about 3 bolts per second.
  - Holding RMB (needs ≥3 bolts) charges with a green glow on the hero. After about 0.6 s, release fires a big heavy bolt for 3 bolts that passes through every monster in its line, with slams and stuns.
- **Necrolight:**
  - RMB (3 ammo, one hole at a time) fires a ball that opens on impact or at about 300 px.
  - For 4 s it pulls every monster within about 550 px into its core. Walls stop them, and normal monsters can't attack while held.
  - It then collapses in a heavy burst that flings them into walls or lava.
  - The Lich only drifts, and the hero is never affected.

## Key Decisions Made

| Decision | Choice | Why (1 sentence) |
| --- | --- | --- |
| Pull | Removed | The black hole is now the "gather enemies" tool; one button per weapon |
| SHIFT / ranged dodge | Unbound, no dodge for ranged | The sword becomes the mobile melee; range costs mobility |
| Crossbow rate | About 0.35 s per shot (speed 3→6, cooldown 1.2→0.2), same damage | "Greatly faster" without overtaking the Necrolight's burst |
| Bolt ammo | Pickups unchanged (burst weapon) | User's choice; scarce ammo is accepted |
| Crossbow alt | Hold-to-charge piercing heavy bolt, 3 bolts | Combos with the black-hole clump and with stun follow-ups |
| Black-hole reach | About 550 px, walls stop pulled monsters | Physics-consistent, no monsters inside walls |
| Black-hole effect | 4 s pull with attacks suppressed, then collapse AoE with heavy knockback | Clear payoff that sets up combos |
| Black-hole cost | 3 ammo, one active at a time | A meaningful decision per use, no stacking |
| Boss | Pull × 0.15, keeps fighting; the burst damages it | Consistent with the combat-feel boss rules |
| Hero | Unaffected | You can dive into the clump with the sword |
| Visuals | Necro ball plus a new shader swirl (effect 7) and a pulsing light | No new art, same approach as the dash trail and lava sink |
| Feedback | Silent fail; hero-only green charge glow (shader mixes by `a_color.g`; the lantern is untouched); no HUD | Keeps the "no cooldown HUD" decision from combat-feel; the lantern lights the whole scene |

## Scope

**In scope:**
- RMB dispatcher;
- SHIFT and Pull removal;
- crossbow fire rate;
- charged pierce shot (charge state, pierce collision);
- black-hole projectile (travel cap, hold state, collapse);
- monster held state;
- shader effect 7;
- AGENTS.md controls line.

**Out of scope:**
- new sprites and sounds;
- HUD indicators;
- ammo rebalance;
- ranged dodge;
- line-of-sight for the pull;
- black hole affecting the hero or projectiles;
- boss rebalance.

## Architecture / Approach

1. `main.alt_attack()` routes RMB by `selected_weapon`. The release event and polling handle the crossbow charge.
2. Alt state (`charge_timer`, the `black_hole` reference) lives on `Hero`.
3. The new projectiles (`PIERCING_BOLT`, `BLACK_HOLE_BALL`) are new names in the existing per-name dicts, with texture aliases and behaviour flags.
4. Pierce uses a per-projectile hit set, because collision runs from three call sites.
5. The black-hole hold mirrors knockback: a vector applied through the monster's collision sub-step, in a new `Monster.update` branch. Knockback takes priority, so the collapse launches.

## Phases at a Glance

| Phase | What it delivers | Key risk |
| --- | --- | --- |
| 1. Remap + crossbow speed | Sword-RMB dash, SHIFT and Pull removed, about 3 shots/s crossbow | Leftover Pull references; dash state on resurrect |
| 2. Charged pierce | Hold-RMB charge glow, 3-bolt piercing heavy bolt | Pierce hitting the same monster from several collision call sites |
| 3. Black hole | Travel-capped ball → 4 s pull → collapse burst, swirl shader | Monsters jittering at the core; held state vs knockback, AI and Lich |

**Prerequisites:** current `main`; the `hit-flash-variants` change (not started) doesn't overlap, apart from `shader.py` edits.
**Estimated effort:** about 3 sessions, one per phase, each ending with your play test.

## Open Risks & Assumptions

- Faster crossbow plus unchanged pickups means the crossbow runs dry fast. Accepted as a burst weapon; revisit if it still feels poor.
- With no HUD, players must learn the 3-ammo alt costs by feel.
- A black hole left behind by a hero running far away despawns early (projectile tile window). This is unlikely with a 300 px cap.
- `a_color.g` on characters is now the charge glow; `hit-flash-variants` must use another channel.
- Ammo alts refuse during an in-flight LMB shot, and the ranged decrement is clamped, so ammo can never reach -1 (infinite).
- Tunables (radius, pull speed, charge time, damage) are first guesses and will be tuned during play tests.

## Success Criteria (Summary)

- Each weapon feels distinct: a mobile sword, a rapid-fire crossbow with a powerful line shot, a crowd-controlling Necrolight.
- Black hole → pierce, and black hole → dash-attack, read as satisfying combos with no stuck or jittering monsters.
- No crashes, shader errors or stuck states from weapon switches, death or level changes mid-alt.
