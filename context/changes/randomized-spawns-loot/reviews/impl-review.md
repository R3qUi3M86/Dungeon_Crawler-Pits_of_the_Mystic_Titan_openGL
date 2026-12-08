<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Randomized Spawns and Loot

- **Plan**: context/changes/randomized-spawns-loot/plan.md
- **Scope**: Full plan (Phases 1–2 of 2)
- **Date**: 2026-12-08
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 1 warning, 1 observation

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | PASS |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

Automated criteria re-run: all touched files compile; `tools/check_spawns.py 300` exits 0 on F1–F3; `spawn_planner.py` imports only `random`; `fill_map_with_monsters` is gone. All manual rows were confirmed by the user's play-test.

## Findings

### F1 — Vases can seal passages (the corridor rule only looks at the vase's own neighbours)

- **Severity**: ⚠️ WARNING
- **Impact**: 🔎 MEDIUM — real tradeoff; pause to reason through it
- **Dimension**: Safety & Quality
- **Location**: utilities/spawn_planner.py:78 (`is_wall_item_tile`), :170 (`can_place_wall_item`); tools/check_spawns.py:45
- **Detail**: The placement rule rejects a vase only when its own N+S or E+W neighbours are both blocked. Passages whose narrow point is next to the vase, or two vases placed diagonally, slip through. In a probe that flood-filled with vases as solid over 200 rolls per floor, 176/200 (F1), 200/200 (F2) and 183/200 (F3) rolls cut some floor off. In about 70% of rolls the exit could only be reached by breaking a vase: for example F1 seed 1, where the vase at (18,22) sits at the mouth of a passage that is one tile tall because of water at (17,21). The hero always has the sword, so this is never a soft-lock. But the plan's intent ("never closing a passage") is not met, and monster pathfinding ignores vases (destructibles don't block `pathfinding_matrix`), so monsters can get stuck behind them. The check script reuses `sp.is_wall_item_tile`, so it confirmed the same flawed rule rather than checking reachability independently.
- **Fix A ⭐ Recommended**: Replace the local corridor test with a connectivity check. A vase may only be placed if every tile reachable before is still reachable, treating vases as solid. Add the same flood-fill assertion, written independently, to the check script.
  - Strength: Covers every passage shape (diagonal pairs, water/lava mouths, clusters), and the check script would catch any regression on its own.
  - Tradeoff: One flood fill per vase candidate (~1.5k tiles × ~30 vases plus rejected tries); the check's 1000-seed run gets slower (minutes, not seconds).
  - Confidence: HIGH — the probe already shows the flood-fill measure finds exactly these cases.
  - Blind spot: Vases may end up in fewer, deeper wall-side spots; counts stay within range per the existing warnings check, but that's unverified until the check runs.
- **Fix B**: Accept the behaviour, since vases are breakable, as authored levels already had vase clusters.
  - Strength: No code change; the play-test passed.
  - Tradeoff: Players often have to break a vase to progress, and monsters can get stuck pathing into vases.
  - Confidence: MED — the play-test didn't flag it, but it wasn't looked for.
  - Blind spot: How often monsters actually get stuck on a vase in play.
- **Decision**: ACCEPTED (placement left as is: vases are breakable, and the hero breaks them just by walking into them) + FIXED DIFFERENTLY: vases now break and get knocked back by every attack. New `Item.smash(direction, distance)` (entities/items/item.py), used by hero melee incl. dash attack (`combat_manager.is_in_melee_arc`), projectile direct and piercing hits, AoE explosions, the fed black-hole collapse, and monsters knocked back into a vase (collision_manager). Walking monsters still pass through vases (user choice). Slide = knockback px × `VASE_KNOCKBACK_MULT` (1.5).

### F2 — Plan contract not updated for the table shape and small extras

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: entities/level/level.py (`LEVEL_SPAWN_TABLE`); utilities/entity_manager.py:6
- **Detail**: The plan's contract specified `"bishop_share"` and vases inside `"items"`. The code uses `"monster_types": {name: weight}` (extensible for S-05) and a separate `"wall_items"` key. These are good changes, told to the user during Phase 1 but not recorded in the plan. A duplicate `from utilities import level_painter` import was also removed (benign extra).
- **Fix**: Add a short "Implementation notes" addendum to plan.md recording both deviations.
- **Decision**: FIXED: "Implementation Notes" addendum added to plan.md.
