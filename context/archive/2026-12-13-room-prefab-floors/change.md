---
change_id: room-prefab-floors
title: Generated floors from room pieces replace handmade levels 1-3
status: archived
created: 2026-12-13
updated: 2026-12-14
archived_at: 2026-12-14T22:48:55Z
---

## Notes

Agreed with the user on 2026-12-13:

- A run is six floors: five generated, then the handmade boss floor (level 4). The number of floors is one setting, easy to change
  after play-testing.
- The boss floor stays handmade.
- Handmade levels 1-3 are retired: first kept as unranked legacy maps in the start-map menu, deleted once the generated floors
  have proven themselves.

Proposed along with it, to confirm in the plan:

- The crossbow on floor 2 and the Necrolight on floor 3 or 4, guarded by an arena. Today they lie on levels 2 and 3 only.
- Arenas become room pieces carrying LEVEL_ARENAS-shaped data (utilities/arenas.py, utilities/arena_manager.py).
- The best handmade rooms, such as the Necrolight shrine, can be cut out and reused as pieces.
