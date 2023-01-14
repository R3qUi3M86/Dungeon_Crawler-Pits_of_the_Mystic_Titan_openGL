import math
import random
from sounds import sound_player
from utilities import util
from utilities.constants import *
from utilities import level_painter
from utilities import level_painter
from utilities.level_painter import TILE_SIZE
from utilities import menu
from utilities import instance_renderer
from entities.level.level import *
from entities.characters.monster import Monster
from entities.characters.player import Hero
from entities.items.item import Item
from utilities.profile import profile

entities_id = []
picked_up_item_names = []
usable_objects = []

##### Entities #####
### Whole level ###
hero = Hero(player_position)
all_monsters = []
boss = None

level_matrix = [[]]
primary_wall_matrix = [[]]
secondary_wall_matrix = [[]]
all_entity_matrix = [[[]]]

### Far proximity ###
#Matrices
far_proximity_index_matrix = [[]] #Only indices
far_proximity_level_matrix = [[]]
far_proximity_primary_wall_matrix = [[]]
far_proximity_secondary_wall_matrix = [[]]
far_proximity_entity_matrix = [[[]]]

#Lists
effect_list = []
far_proximity_entity_list = []
far_proximity_character_list = [] #For faster collision type handling
far_proximity_item_list = [] #For faster collision type handling
far_proximity_projectile_list = [] #For faster collision type handling

initial_far_proximity_level_list = [] #For initial OpenGL rendering during level start
initial_far_proximity_primary_wall_list = [] #For initial OpenGL rendering during level start
initial_far_proximity_secondary_wall_list = [] #For initial OpenGL rendering during level start

#Initialization
def clear_all_lists():
    global entities_id
    global picked_up_item_names
    global usable_objects
    global all_monsters
    global boss
    global effect_list
    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list
    global initial_far_proximity_level_list
    global initial_far_proximity_primary_wall_list
    global initial_far_proximity_secondary_wall_list

    entities_id = []
    picked_up_item_names = []
    usable_objects = []
    all_monsters = []
    effect_list = []
    far_proximity_entity_list = []
    far_proximity_character_list = []
    far_proximity_item_list = []
    far_proximity_projectile_list = []
    initial_far_proximity_level_list = []
    initial_far_proximity_primary_wall_list = []
    initial_far_proximity_secondary_wall_list = []

    boss = None

def create_new_player():
    global hero
    hero = Hero(player_position)

def initialize_game():
    initialize_level_matrices()
    level_painter.paint_level()
    initialize_player()
    initialize_all_entities_matrix()
    generate_items()
    #fill_map_with_monsters(20)
    generate_monsters()
    update_far_proximity_matrices_and_lists()
    finish_init()

def initialize_player():
    hero.tile_index = level_painter.player_starting_tile
    hero.prevous_tile_index = level_painter.player_starting_tile
    hero.map_position = int(hero.tile_index[1] * level_painter.TILE_SIZE[X]+TILE_SIZE[X]//2), int(((level_painter.level_y_size-1) - hero.tile_index[0]) * level_painter.TILE_SIZE[Y] + TILE_SIZE[Y]//2)
    if hero.weapons[SWORD] == None:
        give_item_to_player(Item((0,0),SWORD), notify=False)

def initialize_level_matrices():
    initialize_level_matrix(level_matrix)
    initialize_level_matrix(primary_wall_matrix)
    initialize_level_matrix(secondary_wall_matrix)

def initialize_level_matrix(matrix):
    global level_matrix
    global primary_wall_matrix
    global secondary_wall_matrix

    new_level_matrix = []
    x = len(level_painter.level_layout)
    y = len(level_painter.level_layout[0])
    for _ in range(x):
        row = []
        for _ in range (y):
            row.append(0)
        new_level_matrix.append(row)

    if matrix == level_matrix:
        level_matrix = new_level_matrix
    elif matrix == primary_wall_matrix:
        primary_wall_matrix = new_level_matrix
    elif matrix == secondary_wall_matrix:
        secondary_wall_matrix = new_level_matrix

def initialize_all_entities_matrix():
    global all_entity_matrix
    
    all_entity_matrix = []
    x = len(level_painter.level_layout)
    y = len(level_painter.level_layout[0])
    
    for _ in range(x):
        row = []

        for _ in range (y):
            row.append([])
        all_entity_matrix.append(row)

def initialize_far_proximity_matrix_and_lists(matrix_type):
    if matrix_type == far_proximity_level_matrix:
        initialize_far_proximity_level_matrix()
        initialize_far_proximity_primary_wall_matrix()
        initialize_far_proximity_secondary_wall_matrix()
        init_far_proximity_level_list()
        init_far_proximity_primary_wall_list()
        init_far_proximity_secondary_wall_list()
    
    elif matrix_type == far_proximity_entity_matrix:
        initialize_far_proximity_entity_matrix()
        initialize_far_proximity_all_entities_lists()

def initialize_far_proximity_level_matrix():
    global far_proximity_level_matrix
    
    matrix = []
    for row in far_proximity_index_matrix:
        new_tiles_row = []
        for cell in row:
            if 0 <= cell[0] < len(level_painter.level_layout) and 0 <= cell[1] < len(level_painter.level_layout[0]):
                tile = level_matrix[cell[0]][cell[1]]
                new_tiles_row.append(tile)
        if len(new_tiles_row) > 0:
            matrix.append(new_tiles_row)

    far_proximity_level_matrix = matrix 

def initialize_far_proximity_primary_wall_matrix():
    global far_proximity_primary_wall_matrix
    
    matrix = []
    for row in far_proximity_index_matrix:
        new_tiles_row = []
        for cell in row:
            if 0 <= cell[0] < len(level_painter.level_layout) and 0 <= cell[1] < len(level_painter.level_layout[0]):
                tile = primary_wall_matrix[cell[0]][cell[1]]
                new_tiles_row.append(tile)
        if len(new_tiles_row) > 0:
            matrix.append(new_tiles_row)

    far_proximity_primary_wall_matrix = matrix

def initialize_far_proximity_secondary_wall_matrix():
    global far_proximity_secondary_wall_matrix
    
    matrix = []
    for row in far_proximity_index_matrix:
        new_tiles_row = []
        for cell in row:
            if 0 <= cell[0] < len(level_painter.level_layout) and 0 <= cell[1] < len(level_painter.level_layout[0]):
                tile = secondary_wall_matrix[cell[0]][cell[1]]
                new_tiles_row.append(tile)
        if len(new_tiles_row) > 0:
            matrix.append(new_tiles_row)

    far_proximity_secondary_wall_matrix = matrix

def initialize_far_proximity_entity_matrix():
    global far_proximity_entity_matrix

    matrix = []
    for row in far_proximity_index_matrix:
        new_list = []
        for cell in row:
            if 0 <= cell[0] < len(level_painter.level_layout) and 0 <= cell[1] < len(level_painter.level_layout[0]):
                new_list.append(all_entity_matrix[cell[0]][cell[1]])

        if len(new_list) > 0:
            matrix.append(new_list)

    far_proximity_entity_matrix = matrix 

def init_far_proximity_level_list():
    global initial_far_proximity_level_list

    initial_far_proximity_level_list = []
    for row in far_proximity_level_matrix:
        for tile in row:
            initial_far_proximity_level_list.append(tile)

def init_far_proximity_primary_wall_list():
    global initial_far_proximity_primary_wall_list

    for row in far_proximity_primary_wall_matrix:
        for tile in row:
            if tile != 0:
                initial_far_proximity_primary_wall_list.append(tile)

def init_far_proximity_secondary_wall_list():
    global initial_far_proximity_secondary_wall_list

    for row in far_proximity_secondary_wall_matrix:
        for tile in row:
            if tile != 0:
                initial_far_proximity_secondary_wall_list.append(tile)

def initialize_far_proximity_all_entities_lists():
    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    for row in far_proximity_entity_matrix:
        for entity_list in row:
            for entity in entity_list:
                far_proximity_entity_list.append(entity)
                if entity.TYPE == MONSTER:
                    far_proximity_character_list.append(entity)
                
                elif entity.TYPE == ITEM:
                    far_proximity_item_list.append(entity)

                elif entity.TYPE == PROJECTILE:
                    far_proximity_projectile_list.append(entity)

def finish_init():
    hero.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(hero.tile_index)
    hero.direct_proximity_collision_tiles = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix)
    hero.direct_proximity_monsters = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, MONSTER)
    update_far_proximity_non_player_entities_position(far_proximity_character_list)
    update_far_proximity_non_player_entities_position(far_proximity_item_list)
    update_far_proximity_non_player_entities_position(far_proximity_projectile_list)
    init_static_GL_buffers()

def init_static_GL_buffers():
    instance_renderer.generate_tile_instance_buffer(initial_far_proximity_level_list, mode=instance_renderer.BASE_TILES)
    instance_renderer.generate_tile_instance_buffer(initial_far_proximity_primary_wall_list, mode=instance_renderer.PRIM_TILES)
    instance_renderer.generate_tile_instance_buffer(initial_far_proximity_secondary_wall_list, mode=instance_renderer.SEC_TILES)
    instance_renderer.merge_tile_buffers()

#Getters
def get_entity_by_id_from_matrix_cell(entity_id, tile_index, entity_type):
    if entity_type == MONSTER:
        for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
            if entity.TYPE is MONSTER and entity.id == entity_id:
                return entity
    
    elif entity_type == PLAYER:
        for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
            if entity.TYPE is PLAYER and entity.id == entity_id:
                return entity

    elif entity_type == ITEM:
        for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
            if entity.TYPE is ITEM and entity.id == entity_id:
                return entity

    elif entity_type == PROJECTILE:
        for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
            if entity.TYPE is PROJECTILE and entity.id == entity_id:
                return entity
    
def get_direct_proximity_objects_list(matrix, object_type = IMPASSABLE_TILES):
    if object_type == IMPASSABLE_TILES:
        direct_proximity_impassable_tiles = []
        for row in matrix:
            for tile_index in row:
                if level_matrix[tile_index[0]][tile_index[1]].passable == False:
                    direct_proximity_impassable_tiles.append(level_matrix[tile_index[0]][tile_index[1]])
        
        return direct_proximity_impassable_tiles

    elif object_type == WALL_LIKE:
        direct_proximity_wall_like_tiles = []
        for row in matrix:
            for tile_index in row:
                if level_matrix[tile_index[0]][tile_index[1]].TYPE in WALL_LIKE:
                    direct_proximity_wall_like_tiles.append(level_matrix[tile_index[0]][tile_index[1]])
                
        return direct_proximity_wall_like_tiles
    
    elif object_type == MONSTER:
        direct_proximity_monsters = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == MONSTER:
                        direct_proximity_monsters.append(entity)
        
        return direct_proximity_monsters

    elif object_type == ITEM:
        direct_proximity_items = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == ITEM:
                        direct_proximity_items.append(entity)
        
        return direct_proximity_items

    elif object_type == PROJECTILE:
        direct_proximity_projectiles = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == PROJECTILE:
                        direct_proximity_projectiles.append(entity)
        
        return direct_proximity_projectiles

def get_entity_by_id(entity_id):
    for monster in all_monsters:
        if monster.id == entity_id:
            return monster

def get_far_proximity_entity_matrix_index(tile_index):
    i = 0
    for row in far_proximity_index_matrix:
        if row[0][0] >= 0:
            j = 0
            for cell in row:
                if cell[1] >= 0:
                    if cell == tile_index:
                        return i,j
                    else:
                        j += 1
            i += 1

#Objects updates
def update_all_objects_in_far_proximity():
    hero.update()

    render_char_list = []
    for character in far_proximity_character_list:
        character.update()
        render_char_list.append(character)

    render_char_list.append(hero)

    for item in far_proximity_item_list:
        item.update()

    for effect in effect_list:
        effect.update()    

    render_projectile_list = []
    for projectile in far_proximity_projectile_list:
        projectile.update()
        if not projectile.is_destroyed:
            render_projectile_list.append(projectile)

    instance_renderer.generate_character_instance_buffer(render_char_list)
    instance_renderer.generate_item_instance_buffer(far_proximity_item_list)
    instance_renderer.generate_effect_instance_buffer(effect_list)
    instance_renderer.generate_projectile_instance_buffer(render_projectile_list)

def update_all_objects_position_in_far_proximity():
    hero.update_position(hero.speed_vector)
    update_far_proximity_non_player_entities_position(far_proximity_character_list)
    update_far_proximity_non_player_entities_position(far_proximity_projectile_list)

def update_far_proximity_non_player_entities_position(entities, vector=None):
    for entity in entities:
        if entity is not hero:
            entity.update_position(vector)

def update_all_nearby_monsters_and_self_direct_proximity_monsters_lists(direct_proximity_matrix):
    for row in direct_proximity_matrix:
        for tile_index in row:
            for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                if entity.TYPE == MONSTER:
                    monster = entity
                    monster.direct_proximity_monsters = get_direct_proximity_objects_list(monster.direct_proximity_index_matrix, MONSTER)

##### Matrix updates #####
def update_far_proximity_matrices_and_lists(offset = None):
    update_far_proximity_index_matrix(offset)
    update_far_proximity_matrix_and_lists(far_proximity_entity_matrix, offset)
    update_far_proximity_matrix_and_lists(far_proximity_level_matrix, offset)
    update_far_proximity_matrix_and_lists(far_proximity_primary_wall_matrix, offset)
    update_far_proximity_matrix_and_lists(far_proximity_secondary_wall_matrix, offset)

    if offset != None:
        instance_renderer.update_tile_instance_buffer(mode=instance_renderer.BASE_TILES)
        instance_renderer.update_tile_instance_buffer(mode=instance_renderer.PRIM_TILES)
        instance_renderer.update_tile_instance_buffer(mode=instance_renderer.SEC_TILES)
        instance_renderer.merge_tile_buffers()

def update_far_proximity_index_matrix(offset = None):
    global far_proximity_index_matrix

    size = screen_height // TILE_SIZE[Y] + far_matrix_offset_y, screen_width // TILE_SIZE[X] + far_matrix_offset_x

    if offset == None:
        far_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(hero.tile_index, size)
    else:
        new_entities_and_shadows_row = []
        if offset[0] == 1:
            del far_proximity_index_matrix[0]
            for index in far_proximity_index_matrix[-1]:
                new_tile_index = index[0]+1, index[1]
                new_entities_and_shadows_row.append(new_tile_index)
            far_proximity_index_matrix.append(new_entities_and_shadows_row)

        elif offset[0] == -1:
            del far_proximity_index_matrix[-1]
            for index in far_proximity_index_matrix[0]:
                new_tile_index = index[0]-1, index[1]
                new_entities_and_shadows_row.append(new_tile_index)
            far_proximity_index_matrix.insert(0, new_entities_and_shadows_row)

        if offset[1] == 1:
            for row in far_proximity_index_matrix:
                del row[0]
                new_tile_index = row[-1][0], row[-1][1]+1
                row.append(new_tile_index)

        elif offset[1] == -1:          
            for row in far_proximity_index_matrix:
                del row[-1]
                new_tile_index = row[0][0], row[0][1]-1
                row.insert(0, new_tile_index)

def update_far_proximity_matrix_and_lists(matrix_type, offset = None):
    if offset == None:
        initialize_far_proximity_matrix_and_lists(matrix_type)
    else:
        offset_far_proximity_matrix_and_update_lists(matrix_type, offset)

def offset_far_proximity_matrix_and_update_lists(matrix_type, offset):
    corrected_y_offset_matrix = None
    if offset[0] != 0 and offset[1] != 0:
        corrected_y_offset_matrix = get_diagonal_corrected_far_proximity_index_matrix(offset[1])
        if offset[0] == 1:
            remove_first_row_from_matrix_and_objects_from_lists(matrix_type)
            append_last_row_to_matrix_and_objects_to_lists(matrix_type, corrected_y_offset_matrix)

        elif offset[0] == -1:
            remove_last_row_from_matrix_and_objects_from_lists(matrix_type)
            insert_first_row_in_matrix_and_append_objects_to_lists(matrix_type, corrected_y_offset_matrix)
    else:
        if offset[0] == 1:
            remove_first_row_from_matrix_and_objects_from_lists(matrix_type)
            append_last_row_to_matrix_and_objects_to_lists(matrix_type, far_proximity_index_matrix)

        elif offset[0] == -1:
            remove_last_row_from_matrix_and_objects_from_lists(matrix_type)
            insert_first_row_in_matrix_and_append_objects_to_lists(matrix_type, far_proximity_index_matrix)

    if offset[1] == 1:
        remove_first_col_from_matrix_and_objects_from_lists(matrix_type)
        append_last_col_to_matrix_and_objects_to_lists(matrix_type)

    elif offset[1] == -1:
        remove_last_col_from_matrix_and_objects_from_lists(matrix_type)
        insert_first_col_in_matrix_and_append_objects_to_lists(matrix_type)
 
### X MATRIX OFFSET ### 
#X = +1
def remove_first_row_from_matrix_and_objects_from_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list
    
    #Entities and shadows (3D MATRIX)
    if far_proximity_index_matrix[0][0][0] > 0: 
        if matrix_type == far_proximity_entity_matrix: #3D MATRIX
            for cell in far_proximity_entity_matrix[0]:
                for object in cell:
                    far_proximity_entity_list.remove(object)
                    if object.TYPE == MONSTER:
                        far_proximity_character_list.remove(object)

                    elif object.TYPE == ITEM:
                        far_proximity_item_list.remove(object)

                    elif object.TYPE == PROJECTILE:
                        far_proximity_projectile_list.remove(object)

            del far_proximity_entity_matrix[0]

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            for tile in far_proximity_level_matrix[0]:
                instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, mode=instance_renderer.BASE_TILES)
            del far_proximity_level_matrix[0]

        elif matrix_type == far_proximity_primary_wall_matrix:
            for tile in far_proximity_primary_wall_matrix[0]:
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, mode=instance_renderer.PRIM_TILES)
            del far_proximity_primary_wall_matrix[0]

        elif matrix_type == far_proximity_secondary_wall_matrix:
            for tile in far_proximity_secondary_wall_matrix[0]:
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, mode=instance_renderer.SEC_TILES)
            del far_proximity_secondary_wall_matrix[0]

def append_last_row_to_matrix_and_objects_to_lists(matrix_type, tile_indices_matrix):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list
    
    if tile_indices_matrix[-1][0][0] < len(level_painter.level_layout):

        #Entities and shadows (3D MATRIX)
        if matrix_type == far_proximity_entity_matrix:
            new_entities_and_shadows_row = []
            new_entities_row = []
            
            for tile_index in tile_indices_matrix[-1]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    objects = all_entity_matrix[tile_index[0]][tile_index[1]]
                    new_entities_and_shadows_row.append(objects)
                    new_entities_cell = []
                    
                    for object in objects:
                        far_proximity_entity_list.append(object)
                        new_entities_cell.append(object)
                        if object.TYPE is MONSTER:
                            far_proximity_character_list.append(object)

                        elif object.TYPE is ITEM:
                            far_proximity_item_list.append(object)

                        elif object.TYPE is PROJECTILE:
                            far_proximity_projectile_list.append(object)                                

                    new_entities_row.append(new_entities_cell)

            far_proximity_entity_matrix.append(new_entities_row)

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[-1]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = level_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.BASE_TILES) 
            far_proximity_level_matrix.append(new_level_tiles_row)

        elif matrix_type == far_proximity_primary_wall_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[-1]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = primary_wall_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    if tile != 0:
                        instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.PRIM_TILES)
            far_proximity_primary_wall_matrix.append(new_level_tiles_row)

        elif matrix_type == far_proximity_secondary_wall_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[-1]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = secondary_wall_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    if tile != 0:
                        instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.SEC_TILES)
            far_proximity_secondary_wall_matrix.append(new_level_tiles_row)

#X = -1
def remove_last_row_from_matrix_and_objects_from_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list
    
    if far_proximity_index_matrix[-1][0][0] < len(level_painter.level_layout)-1: 
        
        #Entities and shadows (3D MATRIX)
        if matrix_type == far_proximity_entity_matrix:
            for cell in far_proximity_entity_matrix[-1]:
                for object in cell:
                    far_proximity_entity_list.remove(object)
                    if object.TYPE == MONSTER:
                        far_proximity_character_list.remove(object)

                    elif object.TYPE == ITEM:
                        far_proximity_item_list.remove(object)

                    elif object.TYPE == PROJECTILE:
                        far_proximity_projectile_list.remove(object)

            del far_proximity_entity_matrix[-1]

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            for tile in far_proximity_level_matrix[-1]:
                instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, instance_renderer.BASE_TILES)
            del far_proximity_level_matrix[-1]

        elif matrix_type == far_proximity_primary_wall_matrix:
            for tile in far_proximity_primary_wall_matrix[-1]:
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, instance_renderer.PRIM_TILES)
            del far_proximity_primary_wall_matrix[-1]

        elif matrix_type == far_proximity_secondary_wall_matrix:
            for tile in far_proximity_secondary_wall_matrix[-1]:
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.REMOVE, instance_renderer.SEC_TILES)
            del far_proximity_secondary_wall_matrix[-1]

def insert_first_row_in_matrix_and_append_objects_to_lists(matrix_type, tile_indices_matrix):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    if tile_indices_matrix[0][0][0] >= 0:

        #Entities and shadows (3D MATRIX)
        if matrix_type == far_proximity_entity_matrix:
            new_entities_and_shadows_row = []
            new_entities_row = []

            for tile_index in tile_indices_matrix[0]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    objects = all_entity_matrix[tile_index[0]][tile_index[1]]
                    new_entities_and_shadows_row.append(objects)
                    new_entities_cell = []

                    for object in objects:
                        new_entities_cell.append(object)
                        far_proximity_entity_list.append(object)
                        if object.TYPE is MONSTER:
                            far_proximity_character_list.append(object)

                        elif object.TYPE is ITEM:
                            far_proximity_item_list.append(object)

                        elif object.TYPE is PROJECTILE:
                            far_proximity_projectile_list.append(object)                                

                    new_entities_row.append(new_entities_cell)

            far_proximity_entity_matrix.insert(0, new_entities_row)

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[0]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = level_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.BASE_TILES)
            far_proximity_level_matrix.insert(0, new_level_tiles_row)

        elif matrix_type == far_proximity_primary_wall_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[0]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = primary_wall_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    if tile != 0:
                        instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.PRIM_TILES)
            far_proximity_primary_wall_matrix.insert(0, new_level_tiles_row)

        elif matrix_type == far_proximity_secondary_wall_matrix:
            new_level_tiles_row = []
            
            for tile_index in tile_indices_matrix[0]:
                if 0 <= tile_index[1] < len(level_painter.level_layout[0]):
                    tile = secondary_wall_matrix[tile_index[0]][tile_index[1]]
                    new_level_tiles_row.append(tile)
                    if tile != 0:
                        instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.SEC_TILES)
            far_proximity_secondary_wall_matrix.insert(0, new_level_tiles_row)

### Y MATRIX OFFSET ###
#Y = +1
def remove_first_col_from_matrix_and_objects_from_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list
    
    if far_proximity_index_matrix[0][0][1] > 0:

        #Entities and shadows (3D MATRIX)
        if matrix_type == far_proximity_entity_matrix:
            for i, objects_row in enumerate(far_proximity_entity_matrix):
                
                for object in objects_row[0]:
                    far_proximity_entity_list.remove(object)
                    if object.TYPE is MONSTER:
                        far_proximity_character_list.remove(object)
                    elif object.TYPE is ITEM:
                        far_proximity_item_list.remove(object)
                    elif object.TYPE is PROJECTILE:
                        far_proximity_projectile_list.remove(object)

                del far_proximity_entity_matrix[i][0]

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            for i, tile_row in enumerate(far_proximity_level_matrix):
                instance_renderer.update_tile_temp_instance_buffer(tile_row[0], instance_renderer.REMOVE, mode=instance_renderer.BASE_TILES)
                del far_proximity_level_matrix[i][0]

        elif matrix_type == far_proximity_primary_wall_matrix:
            for i, tile_row in enumerate(far_proximity_primary_wall_matrix):
                if tile_row[0] != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile_row[0], instance_renderer.REMOVE, mode=instance_renderer.PRIM_TILES)   
                del far_proximity_primary_wall_matrix[i][0]

        elif matrix_type == far_proximity_secondary_wall_matrix:
            for i, tile_row in enumerate(far_proximity_secondary_wall_matrix):
                if tile_row[0] != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile_row[0], instance_renderer.REMOVE, mode=instance_renderer.SEC_TILES)   
                del far_proximity_secondary_wall_matrix[i][0]
                
def append_last_col_to_matrix_and_objects_to_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    i = 0
    for row_indices in far_proximity_index_matrix:
        if 0 <= row_indices[-1][0] < len(level_painter.level_layout) and row_indices[-1][1] < len(level_painter.level_layout[0]):
            
            #Entities and shadows (3D MATRIX)
            if matrix_type == far_proximity_entity_matrix:
                objects = all_entity_matrix[row_indices[-1][0]][row_indices[-1][1]]
                far_proximity_entity_matrix[i].append(objects)
                entities = []

                for object in objects:
                        entities.append(object)
                        far_proximity_entity_list.append(object)
                        if object.TYPE is MONSTER:
                            far_proximity_character_list.append(object)

                        elif object.TYPE is ITEM:
                            far_proximity_item_list.append(object)

                        elif object.TYPE is PROJECTILE:
                            far_proximity_projectile_list.append(object)

                far_proximity_entity_matrix[i].append(entities)

            #Level sprites (2D MATRIX)
            elif matrix_type == far_proximity_level_matrix:
                tile = level_matrix[row_indices[-1][0]][row_indices[-1][1]]
                far_proximity_level_matrix[i].append(tile)
                instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.BASE_TILES)

            elif matrix_type == far_proximity_primary_wall_matrix:
                tile = primary_wall_matrix[row_indices[-1][0]][row_indices[-1][1]]
                far_proximity_primary_wall_matrix[i].append(tile)
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.PRIM_TILES)

            elif matrix_type == far_proximity_secondary_wall_matrix:
                tile = secondary_wall_matrix[row_indices[-1][0]][row_indices[-1][1]]
                far_proximity_secondary_wall_matrix[i].append(tile)
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.SEC_TILES)
            i += 1

#Y = -1
def remove_last_col_from_matrix_and_objects_from_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    if far_proximity_index_matrix[0][-1][1] < len(level_painter.level_layout[0])-1:
        
        #Entities and shadows (3D MATRIX)
        if matrix_type == far_proximity_entity_matrix:
            for i, objects_row in enumerate(far_proximity_entity_matrix):
                for object in objects_row[-1]:
                        far_proximity_entity_list.remove(object)
                        if object.TYPE is MONSTER:
                            far_proximity_character_list.remove(object)
                        elif object.TYPE is ITEM:
                            far_proximity_item_list.remove(object)
                        elif object.TYPE is PROJECTILE:
                            far_proximity_projectile_list.remove(object)

                del far_proximity_entity_matrix[i][-1]

        #Level sprites (2D MATRIX)
        elif matrix_type == far_proximity_level_matrix:
            for i, tile_row in enumerate(far_proximity_level_matrix):
                instance_renderer.update_tile_temp_instance_buffer(tile_row[-1], instance_renderer.REMOVE, mode=instance_renderer.BASE_TILES)
                del far_proximity_level_matrix[i][-1]

        elif matrix_type == far_proximity_primary_wall_matrix:
            for i, tile_row in enumerate(far_proximity_primary_wall_matrix):
                if tile_row[-1] != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile_row[-1], instance_renderer.REMOVE, mode=instance_renderer.PRIM_TILES)  
                del far_proximity_primary_wall_matrix[i][-1]

        elif matrix_type == far_proximity_secondary_wall_matrix:
            for i, tile_row in enumerate(far_proximity_secondary_wall_matrix):
                if tile_row[-1] != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile_row[-1], instance_renderer.REMOVE, mode=instance_renderer.SEC_TILES)
                del far_proximity_secondary_wall_matrix[i][-1]
                    
def insert_first_col_in_matrix_and_append_objects_to_lists(matrix_type):
    global far_proximity_entity_matrix
    global far_proximity_level_matrix
    global far_proximity_primary_wall_matrix
    global far_proximity_secondary_wall_matrix

    global far_proximity_entity_list
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    i = 0
    for row_indices in far_proximity_index_matrix:
        if 0 <= row_indices[0][0] < len(level_painter.level_layout) and 0 <= row_indices[0][1]:

            #Entities and shadows (3D MATRIX)
            if matrix_type == far_proximity_entity_matrix:
                objects = all_entity_matrix[row_indices[0][0]][row_indices[0][1]]
                far_proximity_entity_matrix[i].insert(0, objects)
                entities = []

                for object in objects:
                        entities.append(object)
                        far_proximity_entity_list.append(object)
                        if object.TYPE is MONSTER:
                            far_proximity_character_list.append(object)

                        elif object.TYPE is ITEM:
                            far_proximity_item_list.append(object)

                        elif object.TYPE is PROJECTILE:
                            far_proximity_projectile_list.append(object)

                far_proximity_entity_matrix[i].insert(0,entities)
        
            #Level sprites (2D MATRIX)
            elif matrix_type == far_proximity_level_matrix:
                tile = level_matrix[row_indices[0][0]][row_indices[0][1]]
                far_proximity_level_matrix[i].insert(0, tile)
                instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.BASE_TILES)

            elif matrix_type == far_proximity_primary_wall_matrix:
                tile = primary_wall_matrix[row_indices[0][0]][row_indices[0][1]]
                far_proximity_primary_wall_matrix[i].insert(0, tile)
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.PRIM_TILES)

            elif matrix_type == far_proximity_secondary_wall_matrix:
                tile = secondary_wall_matrix[row_indices[0][0]][row_indices[0][1]]
                far_proximity_secondary_wall_matrix[i].insert(0, tile)
                if tile != 0:
                    instance_renderer.update_tile_temp_instance_buffer(tile, instance_renderer.ADD, mode=instance_renderer.SEC_TILES)
            i += 1

def get_diagonal_corrected_far_proximity_index_matrix(y_offset):
    matrix = []
    for row in far_proximity_index_matrix:
        new_matrix_row = []
        for cell in row:
            new_matrix_row.append(cell)
        matrix.append(new_matrix_row)

    for row in matrix:
        if y_offset == 1:
            del row[-1]
            row.insert(0, (row[0][0],row[0][1]-1))

        elif y_offset == -1:
            del row[0]
            row.append((row[-1][0],row[-1][1]+1))

    return matrix

#Entity matrix movement
def move_entity_in_all_matrices(entity_id, entity_type, old_tile_index, new_tile_index):
    entity = get_entity_by_id_from_matrix_cell(entity_id, old_tile_index, entity_type)

    all_entity_matrix[old_tile_index[0]][old_tile_index[1]].remove(entity)
    all_entity_matrix[new_tile_index[0]][new_tile_index[1]].append(entity)

#Monster entities
def generate_monsters():
    level_layout_key = None
    
    for key in LEVEL_LAYOUT_DICT:
        if level_painter.level_layout == LEVEL_LAYOUT_DICT[key]:
            level_layout_key = key
            break

    for monster_args in LEVEL_MONSTERS_DICT[level_layout_key]:
        generate_monster(monster_args[0],monster_args[1],monster_args[2])

def fill_map_with_monsters(density):
    for row in level_matrix:
        for tile in row:
            if tile.TYPE == FLOOR and tile.tile_index is not hero.tile_index:
                result = random.choice(range(1,101))
                if result <= density:
                    generate_monster((tile.tile_index[0],tile.tile_index[1]),DARK_BISHOP,SECTOR_S)

def generate_monster(tile_index, monster_type, facing_dir):
    global all_entity_matrix
    global all_monsters

    monster = Monster(tile_index, monster_type, facing_dir)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(monster)
    all_monsters.append(monster)

def get_new_monster(monster_type):
    return Monster((0,0), monster_type)

def summon_new_monster(monster_type, tile_index, summon_mode=SUMMON_MONSTER):
    global all_entity_matrix
    global all_monsters
    global boss
    global far_proximity_entity_matrix
    global far_proximity_entity_list
    global far_proximity_character_list

    new_monster = Monster(tile_index, monster_type)
    new_monster.update_position()
    new_monster.facing_direction = util.get_facing_direction(new_monster.map_position, hero.map_position)
    
    if summon_mode == SUMMON_MONSTER:
        sound_player.portal_open_sound.play()
        new_monster.is_summoned = True
    
    elif summon_mode == BOSS_ENTRY:
        boss = new_monster

    all_entity_matrix[tile_index[0]][tile_index[1]].append(new_monster)
    all_monsters.append(new_monster)

    far_proximity_matrix_index = get_far_proximity_entity_matrix_index(tile_index)
    
    if far_proximity_matrix_index:
        far_proximity_entity_matrix[far_proximity_matrix_index[0]][far_proximity_matrix_index[1]].append(new_monster)
        far_proximity_entity_list.append(new_monster)
        far_proximity_character_list.append(new_monster)

def remove_monster_from_the_game(monster):
    tile_index = monster.tile_index

    all_entity_matrix[tile_index[0]][tile_index[1]].remove(monster)
    far_proximity_entity_matrix[tile_index[0]][tile_index[1]].remove(monster)

    far_proximity_entity_list.remove(monster)
    far_proximity_character_list.remove(monster)

#Item entities
def generate_items():
    level_layout_key = None
    
    for key in LEVEL_LAYOUT_DICT:
        if level_painter.level_layout == LEVEL_LAYOUT_DICT[key]:
            level_layout_key = key
            break

    for item_args in LEVEL_ITEMS_DICT[level_layout_key]:
        generate_item(item_args[0], item_args[1])

def generate_item(tile_index, item_name):
    global all_entity_matrix
    global usable_objects

    item = Item(tile_index, item_name)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(item)

    if item.can_collide and not item.is_destructible and not item.is_pickable:
        level_painter.pathfinding_matrix[tile_index[0]][tile_index[1]] = 0
        level_painter.pathfinding_flying_matrix[tile_index[0]][tile_index[1]] = 0

    if item.NAME is RUBY_PEDESTAL_EMPTY:
        usable_objects.append(item)

def drop_item(dropping_entity, dropped_item):
    item = Item(dropping_entity.tile_index,dropped_item)
    item.map_position = dropping_entity.map_position[0], dropping_entity.map_position[1]+1
    item.update_position()
    put_item_in_matrices_and_lists(item)
    hero.direct_proximity_items = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, ITEM)

def put_item_in_matrices_and_lists(new_item):
    tile_index = new_item.tile_index
    far_proximity_matrix_index = get_far_proximity_entity_matrix_index(tile_index)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(new_item)
    far_proximity_entity_matrix[far_proximity_matrix_index[0]][far_proximity_matrix_index[1]].append(new_item)

    far_proximity_entity_list.append(new_item)
    far_proximity_item_list.append(new_item)

def remove_item_from_the_map(item):
    tile_index = item.tile_index
    all_entity_matrix[tile_index[0]][tile_index[1]].remove(item)
    far_proximity_entity_list.remove(item)
    far_proximity_item_list.remove(item)

def give_item_to_player(item, notify=True):
    if notify:
        append_picked_item_names_list(item)

    if item.is_weapon:
        hero.ammo[item.NAME] += item.ammo
        if hero.ammo[item.NAME] > 200:
            hero.ammo[item.NAME] = 200
        if not hero.weapons[item.NAME]:
            hero.weapons[item.NAME] = item
    
    elif item.is_ammo:
        hero.ammo[item.ammo_type] += item.ammo
        if hero.ammo[item.ammo_type] > 200:
            hero.ammo[item.ammo_type] = 200

    elif item.is_consumable:
        if hero.selected_consumable == None:
            hero.selected_consumable = item.NAME
        if item.NAME not in hero.consumables:
            hero.consumables[item.NAME] = item
        else:
            hero.consumables[item.NAME].quantity += item.quantity

    elif item.is_currency:
        hero.currency[item.NAME] += item.quantity

    elif item.NAME is LICH_EYE:
        hero.items.append(item)

def append_picked_item_names_list(item):
    text = item.NAME
    if item.is_ammo:
        text = text + f" (+{item.ammo} shots)"
    elif item.is_currency:
        if item.quantity > 1:
            text = text + f" (+{item.quantity} coins)"
        else:
            text = text + f" (+{item.quantity} coin)"

    picked_up_item_names.append(text)

def use_consumable_item():
    selected_consumable_name = hero.selected_consumable
    item = hero.consumables[selected_consumable_name]
    apply_consumable_effect(item)
    sound_player.play_consumable_use_sound(item.NAME)
    item.is_ready_to_use = False
    item.quantity -= 1
    if item.quantity == 0:
        hero.selected_consumable = None
        del hero.consumables[item.NAME]

def use_puzzle():
    puzzle_object = None

    for usable_object in usable_objects:
        if usable_object.NAME is RUBY_PEDESTAL_EMPTY:
            puzzle_object = usable_object
    
    if puzzle_object and util.elipses_intersect(hero.map_position,puzzle_object.map_position, hero.melee_range, puzzle_object.size):
        puzzle_key = None
        for item in hero.items:
            if item.NAME is LICH_EYE:
                puzzle_key = item
        
        if puzzle_key:
            #Change puzzle object status and image / texture_no
            sound_player.puzzle_solved_sound.play()
            menu.game_won = True
        else:
            sound_player.hmm_sound.play()

def apply_consumable_effect(item):
    if item.NAME is QUARTZ_FLASK:
        hero.health += hero.maxhealth//4
        if hero.health > hero.maxhealth:
            hero.health = hero.maxhealth


#Projectiles
def put_projectile_in_matrices_and_lists(new_projectile):
    tile_index = new_projectile.tile_index
    far_proximity_matrix_index = get_far_proximity_entity_matrix_index(tile_index)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(new_projectile)
    far_proximity_entity_matrix[far_proximity_matrix_index[0]][far_proximity_matrix_index[1]].append(new_projectile)

    far_proximity_entity_list.append(new_projectile)
    far_proximity_projectile_list.append(new_projectile)

def remove_projectile_from_from_matrices_and_lists(projectile):
    tile_index = projectile.tile_index
    all_entity_matrix[tile_index[0]][tile_index[1]].remove(projectile)
    far_proximity_entity_list.remove(projectile)
    far_proximity_projectile_list.remove(projectile)

#Misc
def wake_up_any_sleeping_monsters_in_far_proximity_matrix():
    for monster in far_proximity_character_list:
        if monster.monster_ai.is_idle:
            monster.monster_ai.is_waking_up = True

def fix_all_dead_objects_to_pixel_accuracy():
    for character in far_proximity_character_list:
        if character.is_living == False:
            character.map_position = math.ceil(character.map_position[0]), math.ceil(character.map_position[1])
    
    for item in far_proximity_item_list:
        if item.is_destroyed:
            item.map_position = math.ceil(item.map_position[0]), math.ceil(item.map_position[1])

def fix_player_position_to_pixel_accuracy():
    hero.map_position = math.ceil(hero.map_position[0]), math.ceil(hero.map_position[1])

#Conditions
def entity_is_in_far_proximity_matrix(new_tile_index):
    if (far_proximity_index_matrix[0][0][0] <= new_tile_index[0] <= far_proximity_index_matrix[-1][0][0]) and (far_proximity_index_matrix[0][0][1] <= new_tile_index[1] <= far_proximity_index_matrix[0][-1][1]):
        return True
    return False