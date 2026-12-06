<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Hit Flash Variants

- **Plan**: context/changes/hit-flash-variants/plan.md
- **Scope**: Full plan (Phase 1 of 1)
- **Date**: 2026-12-07
- **Verdict**: APPROVED
- **Findings**: 0 critical, 2 warnings, 1 observation

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | PASS |
| Architecture | PASS |
| Pattern Consistency | PASS |
| Success Criteria | PASS |

## Findings

### F1 — Tier tuning and per-tier hold differ from the plan text

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/feedback.py:23-36, 56-75
- **Detail**: The plan specifies light/heavy/kill = 0.5/180, 0.75/260, 0.9/300 with one shared 40 ms hold. After the playtest feedback ("not that clearly distinguishable"), the code uses 0.35/150, 0.85/320, 0.95/380, and each monster tier holds for as long as its hit-stop (50/90/110 ms) through a new `hold_ms` parameter on `flash()`. The hero keeps 40 ms. The change was asked for and playtested, but `plan.md` and `plan-brief.md` still describe the old values, so a later reader (or `/10x-archive`) sees a mismatch.
- **Fix**: Add a short "Post-playtest tuning" addendum to plan.md (and update the brief's End State values) recording the new numbers and the per-tier hold.
- **Decision**: FIXED — addendum "Post-Playtest Tuning" added to plan.md; plan-brief End State updated

### F2 — Phase commit bundles unrelated working-tree edits

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: commit 4372aa5
- **Detail**: By the user's choice ("Stage all"), 4372aa5 also contains AGENTS.md, README.md, entities/level/level.py, main.py, context/changes/tunable-run-stats/ and context/foundation/roadmap.md. The commit message lists only the hit-flash files. This is benign, but `git log` and blame for those files will point at a hit-flash commit.
- **Fix**: Accept as is (rewriting the pushed or shared history isn't worth it); optionally note it in this report as the record.
- **Decision**: FIXED — accepted as is (no history rewrite); this report records the extra files in 4372aa5

### F3 — Charged crossbow shots still flash as light hits

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/collision_manager.py:157
- **Detail**: Heavy projectiles (`projectile_sprite.is_heavy`, e.g. the charged piercing shot) launch monsters with heavy knockback, but `character.take_damage(damage)` doesn't pass `heavy`, so they get the light flash, hit-stop and shake. This is outside the plan's scope (the plan only tiered what `monster_hit` already received), and the user was told about it during tuning. Passing `heavy` needs a guard, because `Hero.take_damage` has no `heavy` argument.
- **Fix**: Follow-up change: pass `heavy=projectile_sprite.is_heavy` for monsters only (`character.TYPE == MONSTER`).
- **Decision**: FIXED — collision_manager passes heavy=projectile_sprite.is_heavy for player shots on monsters (user chose both heavy projectiles: NECRO_BALL and PIERCING_BOLT)
