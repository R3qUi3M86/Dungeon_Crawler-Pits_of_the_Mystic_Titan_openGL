---
change_id: update-window-rework
title: Rework the update window so the world stays alive outside it
status: archived
created: 2026-12-14
updated: 2026-12-20
archived_at: 2026-12-20T13:30:56Z
---

## Notes

This project was made by me when I was a junior developer. I used perhaps wrong update optimalization methods like the moving update window that follow the player - inside far proximity index matrix, direct_proximity_index_matrix, lists withing matrix fields, etc. More problematic is the fact that we completely loose updates outside of that window and monsters just freeze there... maybe we should allow them to still roam but a whole cell-at a time without animation updates etc. Also projectiles seem to do 0 damage like blackhole outside of update window and maybe arrows to - not tested. Monsters should keep the agro. Propose update window/engine rework if needed.

Decided 2026-12-15: the far proximity matrices and lists cleanup is part of this rework (see the follow-up section in research.md).

Added 2026-12-15 (user request): a small fix for chasing monsters that wander far from a nearby hero: re-aim often while chasing, drop a held direction pointing away from the hero, drop a path whose end the hero has left (utilities/monster_ai.py). Committed separately from the phases.

Phase 5, beyond the plan's contract (found by tools/check_far_monsters.py's group simulation): `next_cell` prefers a nearer cell that leads on (one-step look-ahead), and the distance fields leave out the cells of far monsters that won't move (idle, searching, fleeing, busy, waking), rebuilt when that set changes. Without them a group circled forever in the dead end behind an idle monster standing in a corridor. Chasers are re-picked every frame (stable: ties keep the current chasers), so a slot freed by an arrival fills at once.

Accepted deviation (impl review F8): `leave_near` runs again each time a far monster's busy spell ends (far_settled is reset while it is busy), not only once. The busy update re-activates the monster, so it has to settle again.

Out-of-plan work on this branch (each requested by the user and committed on its own; not part of the update window rework):
- 529c385: the chasing wander fix above, and the Bulwark turns slowly.
- 33601d7: the hero sprite faces the walking direction (WSAD).
- 7a1ecd5: two upgrade picks per floor (sword, then the other weapons).
- 7b31fa9: spike ball shards deal 20% of the ball's damage (noted in monster-balancing).
- 7e9cade, 2437832: Keen edge +2 then +3, Necrolight ball 8, Heavy bolts +2.
- 369e0ef: weapon card balance (weak cards merged, slower Necrolight).
