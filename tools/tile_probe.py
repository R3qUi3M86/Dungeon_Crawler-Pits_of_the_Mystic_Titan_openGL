#Runs the real sprite picker (entities/level/tile.py) on a layout without opening the game window, to find shapes it has no
#sprite for. Used by tools/check_floors.py; import it only after the settings stub is in place, or let it make its own.
import os
import sys
import types
import random

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules.setdefault("settings", types.ModuleType("settings"))  #the real one opens the window

import pygame

pygame.display.init()
pygame.display.set_mode((1, 1))  #convert() needs a display mode

#tile.py imports the renderer and the managers, which need OpenGL and sound; the sprite picker only reads these fields
def stub(name, **fields):
    module = types.ModuleType(f"utilities.{name}")
    for field, value in fields.items():
        setattr(module, field, value)
    sys.modules[module.__name__] = module
    return module

TILE_SIZE = 48, 48
stub("instance_renderer")
entity_manager = stub("entity_manager", level_matrix=[], primary_wall_matrix=[])
level_painter = stub("level_painter", level_layout=None, level_x_size=0, level_y_size=0, TILE_SIZE=TILE_SIZE)
stub("util")
stub("t_ctrl")

from entities.level.tile import Tile
from images.level.cave_images import blank
from utilities.constants import HIDDEN, PRIMARY_OVERLAY, SECONDARY_OVERLAY, LIQUIDS, WALL

class ProbeTile(Tile):
    """A Tile that only picks its sprite: no scaled image, no collider."""
    def __init__(self, type, tile_index, vicinity_matrix, wall_mode):
        self.TYPE = type
        self.tile_index = tile_index
        self.map_position = (tile_index[1] * TILE_SIZE[0] + TILE_SIZE[0]//2,
                             (level_painter.level_y_size - 1 - tile_index[0]) * TILE_SIZE[1] + TILE_SIZE[1]//2)
        self.vicinity_matrix = vicinity_matrix
        self.wall_mode = wall_mode
        self.texture_index = [4,17]
        self.image_unscaled = self.get_tile_image()

def vicinity(layout, row, col):
    """The 3 x 3 cells around a tile, wall outside the map (as level_painter.get_proximity_matrix_for_tile_index)."""
    return [[layout[r][c] if 0 <= r < len(layout) and 0 <= c < len(layout[0]) else WALL for c in range(col - 1, col + 2)]
            for r in range(row - 1, row + 2)]

def probe(layout):
    """[((row, col), layer, problem)] for every cell with no sprite, or with liquid drawn blank. The picker's random sprite
    choices are seeded, and the caller's random state is left alone."""
    level_painter.level_layout = layout
    level_painter.level_x_size, level_painter.level_y_size = len(layout[0]), len(layout)
    entity_manager.level_matrix = [[0] * len(layout[0]) for _ in layout]
    entity_manager.primary_wall_matrix = [[0] * len(layout[0]) for _ in layout]
    problems = []
    state = random.getstate()
    random.seed(0)
    for row, line in enumerate(layout):
        for col, cell in enumerate(line):
            around = vicinity(layout, row, col)
            for layer in (HIDDEN, PRIMARY_OVERLAY, SECONDARY_OVERLAY):
                try:
                    tile = ProbeTile(cell, (row, col), around, layer)
                except IndexError as error:
                    problems.append(((row, col), layer, f"the picker fails: {error}"))
                    continue
                if layer == HIDDEN:  #the picker looks at tiles and layers picked before
                    entity_manager.level_matrix[row][col] = tile
                elif layer == PRIMARY_OVERLAY:
                    entity_manager.primary_wall_matrix[row][col] = tile
                if tile.image_unscaled is None:
                    problems.append(((row, col), layer, f"no sprite for '{cell}'"))
                elif layer == HIDDEN and cell in LIQUIDS and tile.image_unscaled is blank:
                    problems.append(((row, col), layer, f"blank liquid '{cell}'"))
    random.setstate(state)
    return problems
