#Headless check of the shared pathfinding grids (utilities/pathfinder.py), without opening the game window: every path must
#be the one a fresh grid gives, also right after arena gates close and open again.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_pathfinder.py [searches per map, default 100]
#Exits 1 on the first difference.
import os
import sys
import types
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it
entity_manager = types.ModuleType("utilities.entity_manager")  #the pathfinder only reads the hero's tile from it
entity_manager.hero = types.SimpleNamespace(tile_index=(0, 0))
sys.modules["utilities.entity_manager"] = entity_manager

from pathfinding.core.grid import Grid
from pathfinding.finder.a_star import AStarFinder
from entities.level.level import LEVEL_LAYOUT_DICT, LEVEL_ITEMS_DICT, LEVEL_ARENAS
from entities.level.pieces import SOLID_DECOR
from utilities import arenas
from utilities import pathfinder
from utilities.constants import IMPASSABLE_TILES, WALL_LIKE

def fail(message):
    print(f"FAIL {message}")
    sys.exit(1)

def make_matrix(layout, impassable, solid):
    """As level_painter.generate_pathfinding_matrix, with the solid decor of entity_manager.generate_item."""
    return [[0 if cell in impassable or (row, col) in solid else 1 for col, cell in enumerate(line)] for row, line in enumerate(layout)]

def fresh_path(matrix, start, hero_tile):
    """The old way: a new grid for this search only."""
    if matrix[hero_tile[0]][hero_tile[1]] == 0:
        row, col = hero_tile
        options = [tile for tile in ((row, col - 1), (row, col + 1), (row - 1, col), (row + 1, col)) if matrix[tile[0]][tile[1]] == 1]
        if not options:
            return []
        hero_tile = random.choice(options)
    grid = Grid(matrix=matrix)
    return AStarFinder().find_path(grid.node(start[1], start[0]), grid.node(hero_tile[1], hero_tile[0]), grid)[0]

def check_clean(key):
    for _, grid in pathfinder.shared_grids:
        for line in grid.nodes:
            for node in line:
                if node.opened or node.closed or node.parent or node.g or node.h or node.f:
                    fail(f"{key}: cell {(node.y, node.x)} isn't reset after a search")

def set_gates(matrices, gates, values=None):
    """Close the gates (values None) or put their old values back, as arena_manager.seal and clear do."""
    old = [{(row, col): matrix[row][col] for row, col in gates} for matrix in matrices]
    for index, matrix in enumerate(matrices):
        for row, col in gates:
            matrix[row][col] = values[index][(row, col)] if values else 0
    pathfinder.update_grids(gates)
    return old

def check_map(key, searches, rng):
    layout = LEVEL_LAYOUT_DICT[key]
    solid = {tuple(tile) for tile, name in LEVEL_ITEMS_DICT[key] if name in SOLID_DECOR}
    matrices = [make_matrix(layout, IMPASSABLE_TILES, solid), make_matrix(layout, WALL_LIKE, solid)]
    pathfinder.drop_grids()
    monsters = [pathfinder.Pathfinder(matrices[index % 2], (0, 0)) for index in range(10)]
    if pathfinder.shared_grids:
        fail(f"{key}: a grid was built before the first search")

    inner = [(row, col) for row in range(1, len(layout) - 1) for col in range(1, len(layout[0]) - 1)]
    gates = sorted({tile for arena in LEVEL_ARENAS.get(key, []) for tile in arenas.gate_cells(arena)})
    if not gates:  #no arena here: close some random cells instead
        gates = rng.sample([tile for tile in inner if matrices[0][tile[0]][tile[1]]], 20)
    found = missing = 0
    values = set_gates(matrices, gates)  #closed before any grid exists
    closed = True
    for number in range(searches):
        if number and number % 7 == 0:
            if closed:
                set_gates(matrices, gates, values)
            else:
                values = set_gates(matrices, gates)
            closed = not closed
        monster = monsters[number % len(monsters)]
        walkable = [tile for tile in inner if monster.matrix[tile[0]][tile[1]]]
        monster.monster_tile_index = rng.choice(walkable)
        #mostly a tile the monster can walk on; sometimes any tile (liquid or a wall corner under the hero is blocked for it)
        entity_manager.hero.tile_index = rng.choice(inner if number % 5 == 0 else walkable)
        random.seed(number)  #get_alternative_tile picks at random: the same pick for both
        monster.create_path()
        random.seed(number)
        expected = fresh_path(monster.matrix, monster.monster_tile_index, entity_manager.hero.tile_index)
        if monster.path != expected:
            fail(f"{key}: search {number} from {monster.monster_tile_index} to {entity_manager.hero.tile_index}, gates "
                 f"{'closed' if closed else 'open'}: {len(monster.path)} steps instead of {len(expected)}")
        if number % 10 == 0:
            check_clean(key)
        found += bool(expected)
        missing += not expected
    if len(pathfinder.shared_grids) != 2:
        fail(f"{key}: {len(pathfinder.shared_grids)} grids for {len(monsters)} monsters")

    #a search that raises half way must leave the grid clean too
    monster = monsters[0]
    walkable = [tile for tile in inner if monster.matrix[tile[0]][tile[1]]]
    monster.monster_tile_index, entity_manager.hero.tile_index = walkable[0], walkable[-1]
    monster.finder = AStarFinder(max_runs=5)
    try:
        monster.create_path()
    except Exception:
        check_clean(key)
    else:
        fail(f"{key}: the aborted search didn't raise")
    print(f"OK   {key}: {searches} searches ({found} paths, {missing} without one) match a fresh grid", flush=True)

def main():
    searches = int(sys.argv[1]) if len(sys.argv) > 1 else 100
    rng = random.Random(0)
    for key in LEVEL_LAYOUT_DICT:
        check_map(key, searches, rng)

if __name__ == "__main__":
    main()
