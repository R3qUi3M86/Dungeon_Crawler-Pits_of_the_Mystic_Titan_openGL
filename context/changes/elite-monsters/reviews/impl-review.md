<!-- IMPL-REVIEW-REPORT -->
# Implementation Review: Elite Monsters

- **Plan**: context/changes/elite-monsters/plan.md
- **Scope**: Full plan (Phases 1–7 of 7)
- **Date**: 2026-12-11
- **Verdict**: NEEDS ATTENTION
- **Findings**: 0 critical, 4 warnings, 6 observations

## Verdicts

| Dimension | Verdict |
|-----------|---------|
| Plan Adherence | WARNING |
| Scope Discipline | WARNING |
| Safety & Quality | WARNING |
| Architecture | PASS |
| Pattern Consistency | WARNING |
| Success Criteria | PASS |

## Success criteria

- `tools/check_elites.py`: OK. Presets come up 42% of the time, within ±5% of the 40% target.
- `tools/check_spawns.py`: OK.
- py_compile of all 22 touched modules: OK.
- Every monster `take_damage` call passes `kind=`. The 6 calls that don't are `hero.take_damage`, which has a different signature.
- All 7 phases' manual rows were confirmed by the user in this session.

## Agreed deviations

These were approved during implementation, so they are not findings:

- `rotate_to_ready_weapon` lets Lich's apprentice switch weapons.
- Volley fans only the Bishop's magic missile.
- The Lich in phase 3 also blinks when hit in melee.
- The auto-kill clears blink and phase state.
- The summon cap of 3 applies to every summoner.
- The ward pass draws one bubble per warded character.

## Findings

### F1 — Win auto-kill skips a fallen Undying, which then rises

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: utilities/cutscene_manager.py:125
- **Detail**:
  - `overkill_kill_all_monsters` only hits monsters with `not monster.is_dead`.
  - A fallen Undying has `is_dead = True` once its death animation ends: about 1 s into its 2 s fall for an Ettin.
  - If the boss dies in that window, the `DMG_AUTO_KILL` branch for fallen monsters in `take_damage` is never reached. The monster rises at half HP during the ~1.7 s win delay and is never counted.
  - It is possible on the boss floor, because Lich summons can roll Undying at T3–T5.
- **Fix**: `if not monster.is_dead or monster.is_fallen:`. Every monster in the list is a `Monster`, so `is_fallen` always exists.
- **Decision**: FIXED (cutscene_manager: the auto-kill also hits monsters with is_fallen)

### F2 — A fallen Undying still blocks movement

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Plan Adherence
- **Location**: entities/characters/monster.py:1456 (`fall()`)
- **Detail**:
  - Plan Phase 5 says a fallen Undying "is not living, not collidable".
  - `fall()` leaves `can_collide` and `can_collide_with_player` set.
  - The body checks in `collision_manager.py:29` and `:112` skip only corpses and overkilled monsters.
  - So for 2 s the body blocks the hero and other monsters. Shots and swings do pass through it.
- **Fix**: in `fall()`, clear both collision flags, and restore them in `rise()`.
- **Decision**: FIXED (fall() turns collision off; activate() keeps it off while fallen; rise() turns it back on)

### F3 — A dying Thorns or Warded elite still reacts to hits

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py:983 (the `elite_blocks_hit` gate in `take_damage`)
- **Detail**:
  - The melee filter (`combat_manager.py:17`) excludes only `is_dead`, so a body still in its death animation can be hit.
  - `elite_blocks_hit` has no `is_living` check, so:
    - a dying Thorns elite still damages the hero on every swing;
    - a dying Warded elite still uses up charges and flashes. That can block what would have been an overkill, while its bubble is already hidden.
- **Fix**: add `self.is_living and` to the `elite_blocks_hit` condition.
- **Decision**: SKIPPED

### F4 — Pending Volatile blasts go off after the win

- **Severity**: ⚠️ WARNING
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: main.py:633
- **Detail**:
  - The win clears projectiles but not `entity_manager.pending_blasts`.
  - A Volatile elite that died just before the boss can still explode during the win delay and hurt the hero.
  - The run is still recorded as a win, so the effect is visual only.
- **Fix**: clear `entity_manager.pending_blasts` next to `destroy_all_projectiles()`.
- **Decision**: FIXED (main.py clears entity_manager.pending_blasts at the win)

### F5 — Affix slots by tier aren't in the plan

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Scope Discipline
- **Location**: utilities/elites.py:226
- **Detail**:
  - Rolls allow 1, 2 or 3 affixes at T1–3, T4–6 and T7–9; the plan only says "at most 3".
  - As a result, T1–T3 rolls always get a single affix.
  - A cheap affix that hits its rank cap (e.g. Berserker at T3) leaves points unspent.
- **Fix**: record the rule in the plan's End State as an addendum. Or, if unwanted, drop the per-tier cap.
- **Decision**: FIXED differently: if every rank is maxed and points are left, roll_elite buys one more affix past the tier's slots (up to 3), through the new affix_options. Presets are unchanged.

### F6 — Blinking during the Bishop's teleport blur leaves an invisible blocker

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py `try_blink`; entities/characters/ability.py:149
- **Detail**:
  - `try_blink` doesn't end an ability that is already running.
  - When the teleport blur finishes, it sets `can_collide_with_player = True` and resets `shader_effect` while the Bishop is still vanished.
  - For the rest of the 0.4 s it blocks the hero while invisible. This has not been seen in play.
- **Fix**: in `try_blink`, end any ability in use: clear `is_being_used` and `monster_ai.is_using_ability`, and reset `shader_effect`.
- **Decision**: FIXED (try_blink calls the new end_abilities_in_use)

### F7 — Visual states that stay on

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py `start_lava_sink`, `fall()`
- **Detail**:
  - A Phasing elite that turns intangible while being knocked into lava sinks at 0.35 alpha, because `start_lava_sink` doesn't unphase it.
  - A fallen Swift elite keeps its dash trail for 2 s, because `fall()` doesn't clear effect 6.
- **Fix**: call `set_phased(False)` in `start_lava_sink`, and clear a dash-trail `shader_effect` in `fall()`.
- **Decision**: FIXED (start_lava_sink unphases; fall() clears the dash trail)

### F8 — Untargetable monsters can still be stunned or pulled

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/monster.py `stun`, `apply_black_hole_pull`
- **Detail**:
  - A slam calls `stun()` even after `take_damage` has returned early for a vanished or phased monster.
  - `apply_black_hole_pull` has no `is_untargetable()` guard, while `apply_knockback` does.
- **Fix**: add the `is_untargetable()` guard to `stun` and `apply_black_hole_pull`.
- **Decision**: FIXED (stun and apply_black_hole_pull return while is_untargetable)

### F9 — Unused code: SUMMONER_CAP and is_ghost

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Pattern Consistency
- **Location**: entities/characters/monster.py:144, :177
- **Detail**:
  - `SUMMONER_CAP = 3` is never read; the cap actually enforced is `ability.py:12`, so changing the one in `monster.py` does nothing.
  - `Monster.is_ghost` is stored but never read.
- **Fix**: delete both.
- **Decision**: FIXED (SUMMONER_CAP and the ghost parameter / is_ghost removed)

### F10 — A summoner at its cap still spends the summon

- **Severity**: 💬 OBSERVATION
- **Impact**: 🏃 LOW — quick decision; fix is obvious and narrowly scoped
- **Dimension**: Safety & Quality
- **Location**: entities/characters/ability.py `summon_one` / `use_ability_if_able`
- **Detail**:
  - At the cap the ability still runs: about 0.4 s locked into the summon animation, then the 9 s cooldown.
  - A capped Summoner Bishop also keeps picking it over its teleport, because the first ready ability wins.
  - The docstring says the cooldown runs either way, so this may be intended.
- **Fix**: skip SUMMON_MONSTER in `use_ability_if_able` while at the cap.
- **Decision**: FIXED (Ability.can_start; monster_ai.use_ability_if_able skips a capped summon)

## Triage summary

- **Fixed (8):** F1, F2, F4, F6, F7, F8, F9, F10
- **Fixed differently (1):** F5
- **Skipped (1):** F3

After the fixes, `check_elites`, `check_spawns` and py_compile all pass. The fixes are not committed and haven't been play-tested.
