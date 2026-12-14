import pygame
from copy import deepcopy
import math
from settings import *
from entities.level.level import *
from entities.level.tile import Tile
from images.level.cave_images import empty_tile_image
from utilities import entity_manager
from utilities import pathfinder
from utilities.constants import *

TILE_SIZE = 48,48
current_floor = None  #utilities/floors.py Floor being played; set it with set_floor
level_layout = None   #its layout
pathfinding_matrix = []
pathfinding_flying_matrix = []
level_surface = None
level_walls_primary_surface = None
level_walls_secondary_surface = None
player_starting_tile = None
cutscene_tile_indices = None
cutscene_place_index = None
level_x_size = None
level_y_size = None

def set_floor(floor):
    """Before entity_manager.initialize_game(), which builds the matrices from the layout."""
    global current_floor
    global level_layout

    current_floor = floor
    level_layout = floor.layout

def set_player_tile_index():
    global player_starting_tile
    
    for row_index,level_layout_row in enumerate(level_layout):
        for col_index,cell in enumerate(level_layout_row):
            if cell_is_starting_position(row_index,col_index,cell):
                player_starting_tile = row_index,col_index

def paint_level():
    global level_surface
    global level_walls_primary_surface
    global level_walls_secondary_surface

    # level_surface = get_level_surface()
    # level_walls_primary_surface = get_level_surface(PRIMARY_OVERLAY)
    #level_walls_secondary_surface = get_level_surface(SECONDARY_OVERLAY)

    create_all_level_tiles()
    generate_pathfinding_matrix(IMPASSABLE_TILES)
    generate_pathfinding_matrix(WALL_LIKE)
    # level_surface.fill([25, 23, 22])
    
    # for row in entity_manager.level_sprites_matrix:
    #     for tile in row:
    #         level_surface.blit(tile.image,(tile.rect))

    # for row in entity_manager.primary_wall_sprites_matrix:
    #     for tile in row:
    #         if tile != 0:
    #             level_surface.blit(tile.image,(tile.map_position))

    # for row in entity_manager.secondary_wall_sprites_matrix:
    #     for tile in row:
    #         if tile != 0:
    #             level_walls_secondary_surface.blit(tile.image,(tile.rect))

def create_all_level_tiles():
    global level_x_size
    global level_y_size

    set_player_tile_index()
    level_x_size = len(level_layout[0])
    level_y_size = len(level_layout)
    find_lava_surface_tiles()
    find_lava_underglow_tiles()

    for row_index, level_layout_row in enumerate(level_layout):
        for col_index, type in enumerate(level_layout_row):
            tile_index = row_index,col_index
            vicinity_matrix = get_proximity_matrix_for_tile_index(tile_index)

            new_tile_sprite = create_level_tile(type, tile_index, TILE_SIZE, vicinity_matrix)
            entity_manager.level_matrix[row_index][col_index] = new_tile_sprite
            
            new_primary_wall_sprite = create_level_tile(type, tile_index, TILE_SIZE, vicinity_matrix, PRIMARY_OVERLAY)
            if new_primary_wall_sprite.image_unscaled is not empty_tile_image:
                entity_manager.primary_wall_matrix[row_index][col_index] = new_primary_wall_sprite
            
            new_secondary_wall_sprite = create_level_tile(type, tile_index, TILE_SIZE, vicinity_matrix, SECONDARY_OVERLAY)
            if new_secondary_wall_sprite.image_unscaled is not empty_tile_image:
                entity_manager.secondary_wall_matrix[row_index][col_index] = new_secondary_wall_sprite

def create_level_tile(type,tile_index,size,vicinity_matrix, wall_mode=HIDDEN):
    new_tile_sprite = Tile(type,tile_index,size,vicinity_matrix, wall_mode)
    return new_tile_sprite

#Lava surface: tiles within LAVA_SURFACE_REACH tiles of a lava cell (so lava borders on floor and wall sprites are
#included) are flagged; the shader turns their lava-coloured pixels into animated, self-lit lava
LAVA_SURFACE_REACH = 2
lava_surface_tiles = set()

#Lava underglow, lit from beneath by the shader, strongest at the lava edge and fading with height:
# - wall tiles with lava below them (south, within LAVA_UNDERGLOW_ROWS rows): the whole wall face, slow fade;
# - lava tiles with floor above them (their sprite is a bank: floor strip, vertical rock face, lava at the bottom):
#   only the rock face, fast fade, so the floor strip stays mostly unlit.
#tile index -> (world y of the lava edge, strength, fade distance in px; negative = bank: only the dark rock pixels glow,
#so floor beside a bank corner stays unlit)
LAVA_UNDERGLOW_ROWS = 4
LAVA_UNDERGLOW_COLUMN_WEIGHTS = {-1: 0.25, 0: 0.5, 1: 0.25}  #lava under neighbouring columns spreads some glow sideways
WALL_UNDERGLOW_FALLOFF = 80
BANK_UNDERGLOW_FALLOFF = 16
BANK_LAVA_EDGE = 6     #px above the bank tile's bottom where its lava begins
lava_underglow_tiles = {}

def find_lava_underglow_tiles():
    global lava_underglow_tiles

    lava_underglow_tiles = {}
    for row_index, level_layout_row in enumerate(level_layout):
        for col_index, type in enumerate(level_layout_row):
            if type == LAVA:
                if row_index > 0 and level_layout[row_index - 1][col_index] not in (LAVA, WALL):
                    bank_bottom = ((level_y_size - 1) - row_index) * TILE_SIZE[Y]
                    lava_underglow_tiles[(row_index, col_index)] = (bank_bottom + BANK_LAVA_EDGE, 1.0, -BANK_UNDERGLOW_FALLOFF)
                continue
            if type != WALL:
                continue
            strength = 0
            edge_row = None
            for column_offset, weight in LAVA_UNDERGLOW_COLUMN_WEIGHTS.items():
                column = col_index + column_offset
                if not 0 <= column < level_x_size:
                    continue
                for lava_row in range(row_index + 1, min(row_index + 1 + LAVA_UNDERGLOW_ROWS, level_y_size)):
                    if level_layout[lava_row][column] == LAVA:
                        strength += weight
                        if edge_row is None or (column_offset == 0 and lava_row < edge_row):
                            edge_row = lava_row
                        break
            if strength > 0:
                edge_y = ((level_y_size - 1) - edge_row) * TILE_SIZE[Y] + TILE_SIZE[Y]  #top edge of that lava tile
                lava_underglow_tiles[(row_index, col_index)] = (edge_y, strength, WALL_UNDERGLOW_FALLOFF)

def find_lava_surface_tiles():
    global lava_surface_tiles

    lava_surface_tiles = set()
    for row_index, level_layout_row in enumerate(level_layout):
        for col_index, type in enumerate(level_layout_row):
            if type == LAVA:
                for i in range(row_index - LAVA_SURFACE_REACH, row_index + LAVA_SURFACE_REACH + 1):
                    for j in range(col_index - LAVA_SURFACE_REACH, col_index + LAVA_SURFACE_REACH + 1):
                        lava_surface_tiles.add((i, j))

#Lava glow on its surroundings (no shadows: lighting treats these as glow-only lights): lava tiles are grouped into LAVA_LIGHT_BLOCK x LAVA_LIGHT_BLOCK tile blocks, one light per block at the
#centre of its lava tiles (one light per tile would quickly fill the shader's 100 lights)
LAVA_LIGHT_BLOCK = 3
LAVA_LIGHT_RADIUS = 160
LAVA_LIGHT_INTENSITY = 0.65   #for a block full of lava; partly filled blocks are dimmer
LAVA_LIGHT_COLOR = (1.0, 0.42, 0.12)
LAVA_LIGHT_HEIGHT = 12

def get_lava_light_rows():
    blocks = {}
    for row_index, level_layout_row in enumerate(level_layout):
        for col_index, type in enumerate(level_layout_row):
            if type == LAVA:
                x = col_index * TILE_SIZE[X] + TILE_SIZE[X]//2
                y = ((level_y_size - 1) - row_index) * TILE_SIZE[Y] + TILE_SIZE[Y]//2
                blocks.setdefault((row_index // LAVA_LIGHT_BLOCK, col_index // LAVA_LIGHT_BLOCK), []).append((x, y))

    rows = []
    for tiles in blocks.values():
        x = sum(tile[0] for tile in tiles) / len(tiles)
        y = sum(tile[1] for tile in tiles) / len(tiles)
        fill = len(tiles) / (LAVA_LIGHT_BLOCK * LAVA_LIGHT_BLOCK)
        rows.append(((x, y, LAVA_LIGHT_RADIUS, LAVA_LIGHT_HEIGHT), (*LAVA_LIGHT_COLOR, LAVA_LIGHT_INTENSITY * math.sqrt(fill))))
    return rows

def generate_pathfinding_matrix(impassable_tiles_type):
    global pathfinding_matrix
    global pathfinding_flying_matrix

    pathfinder.drop_grids()  #they belong to the old matrices
    if impassable_tiles_type == IMPASSABLE_TILES:
        pathfinding_matrix = []
    elif impassable_tiles_type == WALL_LIKE:
        pathfinding_flying_matrix = []
    
    for level_layout_row in level_layout:
        matrix_row = []
        for cell in level_layout_row:
            if cell in impassable_tiles_type:
                matrix_row.append(0)
            else:
                matrix_row.append(1)

        if impassable_tiles_type == IMPASSABLE_TILES:
            pathfinding_matrix.append(matrix_row)
        elif impassable_tiles_type == WALL_LIKE:
            pathfinding_flying_matrix.append(matrix_row)

#Getters
def get_tile_sprite_by_index(tile_index):
    return entity_manager.level_sprites_matrix[tile_index[0]][tile_index[1]]

def get_proximity_matrix_for_tile_index(index_x_y):
    vicinity_matrix = []
    for i in range(3):
        vicinity_matrix_row = []
        
        for j in range(3):
            if 0 <= index_x_y[0]+i-1 < len(level_layout) and 0 <= index_x_y[1]+j-1 < len(level_layout[0]):
                cell = level_layout[index_x_y[0]+i-1][index_x_y[1]+j-1]
            else:
                cell = WALL
            vicinity_matrix_row.append(cell)
        
        vicinity_matrix.append(vicinity_matrix_row)

    return vicinity_matrix

#Conditions
def cell_is_starting_position(row_index,col_index,cell):
    if level_layout[row_index-1][col_index-1] == ENTRANCE and level_layout[row_index-1][col_index] == ENTRANCE and level_layout[row_index-1][col_index+1] == ENTRANCE and cell == FLOOR:
        return True
    return False