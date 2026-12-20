#Headless check of the off-screen chase rules (utilities/far_rules.py), without opening the game window, on generated
#floors of every depth: the distance field against A*, a hero on a blocked cell, the chaser pick at the cap, simulated
#groups walking in (never sharing a cell or entering a blocked one, also past an idle monster in their way), and the
#two near/far limits. Prints the field and step times.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_far_monsters.py [floors per depth, default 4]
#Exits 1 on the first failure.
import os
import sys
import time
import types
import random
from collections import deque

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it

from pathfinding.core.grid import Grid
from pathfinding.finder.a_star import AStarFinder
from entities.level.pieces import SOLID_DECOR
from utilities import far_rules as fr
from utilities import floor_generator as fg
from utilities import floors
from utilities import arenas
from utilities import run_state
from utilities.constants import IMPASSABLE_TILES, WALL_LIKE

ASTAR_SAMPLES = 12      #cells per matrix, gate state and floor compared with A*
GROUP_SIZE = 10         #monsters in a simulated group (more than MAX_FAR_CHASERS: they all have to get in)
SPEEDS = {"Ettin": 2.4, "Dark Bishop": 1.5, "Iron Lich": 1.8}  #px per frame (monster.py)

def fail(message):
    print(f"FAIL {message}")
    sys.exit(1)

def make_matrix(layout, impassable, solid):
    """As level_painter.generate_pathfinding_matrix, with the solid decor of entity_manager.generate_item."""
    return [[0 if cell in impassable or (row, col) in solid else 1 for col, cell in enumerate(line)] for row, line in enumerate(layout)]

def open_cells(matrix):
    return [(row, col) for row in range(len(matrix)) for col in range(len(matrix[0])) if matrix[row][col] > 0]

def astar_steps(matrix, start, goal):
    """Steps of the A* path the monsters use (no diagonals), None without a path."""
    if start == goal:
        return 0
    grid = Grid(matrix=matrix)
    path = AStarFinder().find_path(grid.node(start[1], start[0]), grid.node(goal[1], goal[0]), grid)[0]
    return len(path) - 1 if path else None

def expected_steps(matrix, start, hero_cell):
    """To the hero's cell, or to the nearest of its open neighbours when it is blocked."""
    results = [steps for steps in (astar_steps(matrix, start, goal) for goal in fr.field_starts(matrix, hero_cell)) if steps is not None]
    return min(results) if results else None

def set_gates(matrices, gates, closed):
    for matrix in matrices:
        for row, col in gates:
            matrix[row][col] = 0 if closed else matrix.originals[(row, col)]

class Matrix(list):
    """A pathfinding matrix that remembers its gate cells' open values."""
    pass

def check_astar(where, matrices, gates, rng):
    for closed in (False, True):
        set_gates(matrices, gates, closed)
        for name, matrix in zip(("walkers", "flyers"), matrices):
            cells = open_cells(matrix)
            for sample in range(ASTAR_SAMPLES):
                hero_cell = rng.choice(cells)
                field = fr.distance_field(matrix, hero_cell)
                start = rng.choice(cells)
                expected = expected_steps(matrix, start, hero_cell)
                if field.get(start) != expected:
                    fail(f"{where} {name}, gates {'closed' if closed else 'open'}: from {start} to the hero at {hero_cell} "
                         f"the field says {field.get(start)}, A* {expected}")
    set_gates(matrices, gates, False)

def check_blocked_hero(where, matrix):
    """A hero on a blocked cell next to an open one still gives a field (its open neighbours at 0); a blocked cell with
    no open neighbour gives an empty one."""
    tested_open = tested_closed = False
    for row in range(1, len(matrix) - 1):
        for col in range(1, len(matrix[0]) - 1):
            if matrix[row][col] > 0:
                continue
            starts = fr.field_starts(matrix, (row, col))
            field = fr.distance_field(matrix, (row, col))
            if starts and not tested_open:
                if not field or any(field.get(start) != 0 for start in starts) or (row, col) in field:
                    fail(f"{where}: a hero on the blocked cell {(row, col)} gives no usable field")
                tested_open = True
            if not starts and not tested_closed:
                if field:
                    fail(f"{where}: a hero walled in at {(row, col)} still gives a field")
                tested_closed = True
            if tested_open and tested_closed:
                return
    if not tested_open:
        fail(f"{where}: no blocked cell next to an open one to test")

def check_pick():
    """Shortest walk first; at the cap, equal distances keep the ones already chasing, then the lower id."""
    candidates = [(f"m{index}", 10, False, index) for index in range(6)]           #ids 0-5, not chasing
    candidates += [(f"c{index}", 10, True, 100 + index) for index in range(4)]     #ids 100-103, chasing
    candidates += [("near", 3, False, 500)]
    picked = fr.pick_chasers(candidates, 8)
    if picked[0] != "near":
        fail(f"pick: the shortest walk isn't first ({picked})")
    if not all(f"c{index}" in picked for index in range(4)):
        fail(f"pick: a chasing monster lost its place to one at the same distance ({picked})")
    if picked[5:] != ["m0", "m1", "m2"]:
        fail(f"pick: equal distances aren't settled by the lower id ({picked})")
    if len(fr.pick_chasers(candidates, 8)) != 8 or fr.pick_chasers(candidates, 8) != picked:
        fail("pick: not 8, or not the same twice")

def check_limits():
    """Between the two limits a monster keeps its state."""
    hero = (50, 50)
    for offset in range(fr.NEAR_ENTER[0] + 1, fr.NEAR_LEAVE[0] + 1):
        cell = (hero[0] + offset, hero[1])
        if not fr.is_near(cell, hero, True) or fr.is_near(cell, hero, False):
            fail(f"limits: {offset} rows away a monster changes state")
    for offset in range(fr.NEAR_ENTER[1] + 1, fr.NEAR_LEAVE[1] + 1):
        cell = (hero[0], hero[1] - offset)
        if not fr.is_near(cell, hero, True) or fr.is_near(cell, hero, False):
            fail(f"limits: {offset} cols away a monster changes state")
    if not fr.is_near((hero[0] + fr.NEAR_ENTER[0], hero[1] + fr.NEAR_ENTER[1]), hero, False):
        fail("limits: a far monster at the enter limit isn't near")
    if fr.is_near((hero[0] + fr.NEAR_LEAVE[0] + 1, hero[1]), hero, True):
        fail("limits: a near monster past the leave limit isn't far")

def pack_cells(field, hero_cell, around, count):
    """`count` far cells of the field nearest to `around` (a group standing together)."""
    seen, queue, cells = {around}, deque([around]), []
    while queue and len(cells) < count:
        cell = queue.popleft()
        if not fr.is_near(cell, hero_cell, False):
            cells.append(cell)
        for dr, dc in fr.NEIGHBOURS:
            neighbour = (cell[0] + dr, cell[1] + dc)
            if neighbour in field and neighbour not in seen:
                seen.add(neighbour)
                queue.append(neighbour)
    return cells

def blocker_cell(matrix, field, hero_cell, start, group):
    """A cell on the way down from `start` (about half way) that leaves every group cell a way to the hero."""
    path, cell = [], start
    while field[cell] > 0:
        cell = next(n for n in ((cell[0] + dr, cell[1] + dc) for dr, dc in fr.NEIGHBOURS) if field.get(n) == field[cell] - 1)
        path.append(cell)
    for cell in path[len(path) // 2:] + path[:len(path) // 2]:
        if cell in group or fr.is_near(cell, hero_cell, False):
            continue
        matrix[cell[0]][cell[1]] = 0
        reduced = fr.distance_field(matrix, hero_cell)
        matrix[cell[0]][cell[1]] = 1
        if all(member in reduced for member in group):
            return cell
    return None

def simulate(where, matrix, hero_cell, group, blocker):
    """Rounds of one step each (in order): no two on one cell, none on a blocked cell, all reach the near range. The
    idle blocker stands: the field goes around it, as far_manager builds it."""
    field = fr.distance_field(matrix, hero_cell, frozenset({blocker}) if blocker else frozenset())
    occupied = set(group) | ({blocker} if blocker else set())
    if len(occupied) != len(group) + bool(blocker):
        fail(f"{where}: the group doesn't start on separate cells")
    positions = {index: cell for index, cell in enumerate(group)}
    previous = {index: None for index in positions}
    limit = 4 * max(field[cell] for cell in group) + 100
    waits = 0
    for round_number in range(limit):
        for index in list(positions):
            cell = positions[index]
            target = fr.next_cell(field, cell, previous[index], lambda target: target not in occupied)
            if target is None:
                waits += 1
                continue
            if target in occupied or matrix[target[0]][target[1]] <= 0 or abs(target[0] - cell[0]) + abs(target[1] - cell[1]) != 1:
                fail(f"{where}: a monster at {cell} stepped to {target} (taken, blocked or not a neighbour)")
            occupied.remove(cell)
            occupied.add(target)
            previous[index], positions[index] = cell, target
            if fr.is_near(target, hero_cell, False):
                occupied.remove(target)  #near: the normal AI takes over
                del positions[index]
        if not positions:
            return round_number + 1, waits
    fail(f"{where}: {len(positions)} of {len(group)} monsters still out after {limit} rounds "
         f"(at {sorted(positions.values())}, blocker {blocker})")

def check_floor(depth, seed, timings):
    where = f"depth {depth} seed {seed}"
    floor = fg.generate(depth, floors.weapon_on_floor(depth), fg.layout_rng(seed), seed)
    solid = {tuple(tile) for tile, name in floor.items if name in SOLID_DECOR}
    matrices = [Matrix(make_matrix(floor.layout, IMPASSABLE_TILES, solid)), Matrix(make_matrix(floor.layout, WALL_LIKE, solid))]
    gates = sorted({tile for arena in floor.arenas for tile in arenas.gate_cells(arena)})
    for matrix in matrices:
        matrix.originals = {tile: matrix[tile[0]][tile[1]] for tile in gates}
    rng = random.Random(seed * 100 + depth)

    check_astar(where, matrices, gates, rng)
    check_blocked_hero(where, matrices[0])

    walkers = matrices[0]
    cells = open_cells(walkers)
    started = time.perf_counter()
    for _ in range(5):
        hero_cell = rng.choice(cells)
        field = fr.distance_field(walkers, hero_cell)
    timings.append((time.perf_counter() - started) / 5)

    for attempt in range(20):
        far = [cell for cell in field if field[cell] > 25 and not fr.is_near(cell, hero_cell, False)]
        if far:
            break
        hero_cell = rng.choice(cells)
        field = fr.distance_field(walkers, hero_cell)
    else:
        fail(f"{where}: no far group position found")
    group = pack_cells(field, hero_cell, rng.choice(far), GROUP_SIZE)
    leader = max(group, key=lambda cell: field[cell])
    blocker = blocker_cell(walkers, field, hero_cell, leader, group)
    if blocker is None:
        fail(f"{where}: no cell to put an idle monster in the group's way")
    rounds, waits = simulate(where, walkers, hero_cell, group, None)
    rounds_blocked, waits_blocked = simulate(where + " (idle monster in the way)", walkers, hero_cell, group, blocker)
    return f"{len(walkers)} x {len(walkers[0])}, group of {len(group)} in {rounds} rounds ({waits} waits), past an idle one in {rounds_blocked} ({waits_blocked} waits)"

def main():
    per_depth = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    check_pick()
    check_limits()
    print("OK   pick at the cap and the two near/far limits", flush=True)
    timings = []
    for depth in range(1, run_state.GENERATED_FLOORS + 1):
        for seed in range(1, per_depth + 1):
            text = check_floor(depth, seed, timings)
            print(f"OK   depth {depth} seed {seed}: {text}", flush=True)
    print(f"Field: {sum(timings) / len(timings) * 1000:.2f} ms on average, {max(timings) * 1000:.2f} ms at most (walkers, whole floor)")
    for name, speed in SPEEDS.items():
        print(f"Step: {name} {fr.step_seconds(speed, (0, 0), (0, 1)):.2f} s across, {fr.step_seconds(speed, (0, 0), (1, 0)):.2f} s up or down")
    print("OK: the chase rules hold")

if __name__ == "__main__":
    main()
