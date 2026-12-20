#Off-screen chase rules (update-window-rework): near/far with two limits, the distance field to the hero, which monsters
#chase, and the next cell of a step. Pure logic, no game imports, so tools/check_far_monsters.py checks it headlessly;
#utilities/far_manager.py runs it in the game.
from collections import deque

NEAR_ENTER = (9, 15)          #rows, cols each way from the hero's tile: a far monster becomes near within this (off-screen:
                              #the screen shows about 7.5 x 13.3)
NEAR_LEAVE = (11, 17)         #a near monster becomes far beyond this; in between it keeps its state (no flicker)
MAX_FAR_CHASERS = 8           #far monsters stepping towards the hero at once, the ones with the shortest walk
FIELD_REBUILD_SECONDS = 0.25  #the distance fields follow the hero's cell at most this often (arena gates: at once)
CHASER_WAIT_SECONDS = 3.0     #a chaser with no free way on for this long gives its slot up (a blocker the field doesn't
CHASER_REST_SECONDS = 3.0     #go around, e.g. in a 1-wide passage) and is not picked for this long: it stands meanwhile
VERTICAL_SPEED = 0.55         #monsters walk north and south at this share of their speed (Monster.set_speed_vector)
TILE_PX = 48                  #map px per cell (level_painter.TILE_SIZE)
FRAMES_PER_SECOND = 60        #monster speeds are px per frame at 60 fps

NEIGHBOURS = ((-1, 0), (1, 0), (0, -1), (0, 1))  #4-connected, as the pathfinding (A* without diagonals)

def is_open(matrix, row, col):
    return 0 <= row < len(matrix) and 0 <= col < len(matrix[0]) and matrix[row][col] > 0

def is_near(cell, hero_cell, was_near):
    """Near or far, with the two limits: a near monster stays near up to NEAR_LEAVE, a far one comes near within
    NEAR_ENTER."""
    rows, cols = NEAR_LEAVE if was_near else NEAR_ENTER
    return abs(cell[0] - hero_cell[0]) <= rows and abs(cell[1] - hero_cell[1]) <= cols

def field_starts(matrix, hero_cell, standing=frozenset()):
    """Where the walk ends: the hero's cell, or when it is blocked for this matrix (liquid, a wall corner) its open
    orthogonal neighbours, as Pathfinder.get_alternative_tile."""
    row, col = hero_cell
    if is_open(matrix, row, col):
        return [(row, col)]
    return [(row + dr, col + dc) for dr, dc in NEIGHBOURS if is_open(matrix, row + dr, col + dc) and (row + dr, col + dc) not in standing]

def distance_field(matrix, hero_cell, standing=frozenset()):
    """{cell: steps to the hero} for every cell that can reach it (empty when nothing can). standing: cells of monsters
    that won't move (far and not chasing: idle, searching, busy...); the walk goes around them, so a group doesn't
    head into the dead end behind one standing in a corridor."""
    field = {}
    queue = deque()
    for start in field_starts(matrix, hero_cell, standing):
        field[start] = 0
        queue.append(start)
    while queue:
        row, col = queue.popleft()
        steps = field[(row, col)] + 1
        for dr, dc in NEIGHBOURS:
            cell = (row + dr, col + dc)
            if cell not in field and cell not in standing and is_open(matrix, cell[0], cell[1]):
                field[cell] = steps
                queue.append(cell)
    return field

def pick_chasers(candidates, cap=MAX_FAR_CHASERS):
    """candidates: (key, distance, is_chasing, id). The keys of the `cap` shortest walks; on equal distance one already
    chasing wins, then the lower id, so the group doesn't flicker."""
    ranked = sorted(candidates, key=lambda entry: (entry[1], not entry[2], entry[3]))
    return [entry[0] for entry in ranked[:cap]]

def neighbours_of(cell):
    return [(cell[0] + dr, cell[1] + dc) for dr, dc in NEIGHBOURS]

def next_cell(field, cell, previous_cell, is_free):
    """The cell of the next step: a free neighbour one step nearer; when all of those are taken, a free neighbour one
    step further that isn't previous_cell (around a blocked cell); else None (wait). is_free(cell) -> bool.
    Of several free nearer cells, one that leads on (its own nearer cell is free too) comes first: otherwise a group
    keeps filling the dead end right behind a monster standing in the way, and circles there."""
    distance = field.get(tuple(cell))
    if distance is None:
        return None
    neighbours = neighbours_of(cell)
    nearer = [neighbour for neighbour in neighbours if field.get(neighbour) == distance - 1 and is_free(neighbour)]
    for neighbour in nearer:
        if distance - 1 == 0 or any(field.get(onward) == distance - 2 and is_free(onward) for onward in neighbours_of(neighbour)):
            return neighbour
    if nearer:
        return nearer[0]
    for neighbour in neighbours:
        if field.get(neighbour) == distance + 1 and neighbour != previous_cell and is_free(neighbour):
            return neighbour
    return None

def step_seconds(speed, from_cell, to_cell):
    """Seconds for one cell at the monster's speed (px per frame at 60 fps); a step along a column is slower."""
    vertical = from_cell[1] == to_cell[1]
    px_per_second = speed * FRAMES_PER_SECOND * (VERTICAL_SPEED if vertical else 1)
    return TILE_PX / px_per_second if px_per_second > 0 else float("inf")
