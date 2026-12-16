---
change_id: update-window-rework
title: Rework the update window so the world stays alive outside it
status: implementing
created: 2026-12-14
updated: 2026-12-16
archived_at: null
---

## Notes

This project was made by me when I was a junior developer. I used perhaps wrong update optimalization methods like the moving update window that follow the player - inside far proximity index matrix, direct_proximity_index_matrix, lists withing matrix fields, etc. More problematic is the fact that we completely loose updates outside of that window and monsters just freeze there... maybe we should allow them to still roam but a whole cell-at a time without animation updates etc. Also projectiles seem to do 0 damage like blackhole outside of update window and maybe arrows to - not tested. Monsters should keep the agro. Propose update window/engine rework if needed.

Decided 2026-12-15: the far proximity matrices and lists cleanup is part of this rework (see the follow-up section in research.md).

Added 2026-12-15 (user request): a small fix for chasing monsters that wander far from a nearby hero: re-aim often while chasing, drop a held direction pointing away from the hero, drop a path whose end the hero has left (utilities/monster_ai.py). Committed separately from the phases.

Phase 5, beyond the plan's contract (found by tools/check_far_monsters.py's group simulation): `next_cell` prefers a nearer cell that leads on (one-step look-ahead), and the distance fields leave out the cells of far monsters that won't move (idle, searching, fleeing, busy, waking), rebuilt when that set changes. Without them a group circled forever in the dead end behind an idle monster standing in a corridor. Chasers are re-picked every frame (stable: ties keep the current chasers), so a slot freed by an arrival fills at once.
