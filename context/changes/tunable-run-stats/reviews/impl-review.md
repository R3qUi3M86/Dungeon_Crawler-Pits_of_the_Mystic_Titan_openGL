<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Tunable Run Stats

- **Plan**: context/changes/tunable-run-stats/plan.md
- **Scope**: All phases (3 of 3)
- **Date**: 2026-12-07
- **Verdict**: APPROVED
- **Findings**: 0 critical, 0 warnings, 3 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | PASS |
| Scope Discipline | PASS |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

## Findings

### F1 — Recovery bonus now also leaves fractions on monster-sourced damage

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:773
- **Detail**: The plan assumed the recovery bonus only ever multiplies hero damage. `Monster.take_damage` also receives monster red-orb area damage (`projectile.py` deal_aoe_damage hits other characters), so a recovering monster caught in a red orb blast now takes e.g. 4 × 1.5 = 6.0 (unchanged) but 1 × 1.5 = 1.5 instead of 2 for small hits. Effect is tiny and rare; it contradicts the plan's "monster damage unchanged" wording.
- **Fix**: Accept as is (cosmetic), or pass a `from_hero` flag and keep `int(round(...))` for non-hero damage.
- **Decision**: SKIPPED

### F2 — Negative damage bonuses have no floor

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: utilities/run_stats.py:14-15
- **Detail**: `melee_damage_bonus` / `ranged_damage_bonus` have no minimum (per the plan's table). A future curse with a large negative bonus could push weapon damage + bonus below 0, and a negative hit would heal the monster. Not reachable today (only the K test build exists).
- **Fix**: Clamp the total hit damage at 0 where it is summed (`combat_manager.py` melee/ranged/alt launch), so S-03/S-04 curses can't produce healing hits.
- **Decision**: FIXED (clamp at 0 in combat_manager melee, alt launch and launch_projectile)

### F3 — K debug key not documented in AGENTS.md

- **Severity**: 💡 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: AGENTS.md:17
- **Detail**: AGENTS.md lists every debug key (TAB, P, L, H, I) but not the new K test-build toggle, and doesn't mention `utilities/run_stats.py` / `hero.stats` in the layout.
- **Fix**: Add "K toggles the run-stats test build" to the debug keys and a `run_stats.py` line under utilities/.
- **Decision**: FIXED (AGENTS.md debug keys + run_stats.py layout line)
