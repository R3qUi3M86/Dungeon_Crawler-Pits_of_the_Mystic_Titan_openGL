from OpenGL.GL import *
import numpy as np
from utilities import shader
from utilities import lighting
from utilities import level_painter
from utilities.constants import HIDDEN, TYPE_CHARACTER, TYPE_EFFECT, TYPE_ITEM, TYPE_PROJECTILE, TYPE_SHADOW, TYPE_TILE, VISIBLE, SHADOW_OVAL_SIZE
from utilities.texture_array_loader import get_array_texture
from primitives.quad import *
from utilities.profile import profile
from settings import *


#####Array objects and buffers#####
VAO = glGenVertexArrays(6)
VBO = glGenBuffers(7)
EBO = glGenBuffers(1)

tilesVAO = VAO[TYPE_TILE]
charVAO = VAO[TYPE_CHARACTER]
itemVAO = VAO[TYPE_ITEM]
effectVAO = VAO[TYPE_EFFECT]
projVAO = VAO[TYPE_PROJECTILE]
shadowVAO = VAO[TYPE_SHADOW]
VAOlist = [tilesVAO, charVAO, itemVAO, effectVAO, projVAO, shadowVAO]

quadVBO = VBO[0]
tile_inst_VBO = VBO[1]
char_inst_VBO = VBO[2]
item_inst_VBO = VBO[3]
effect_inst_VBO = VBO[4]
projectile_inst_VBO = VBO[5]
shadow_inst_VBO = VBO[6]

textures = []

ADD = "add_instance"
REMOVE = "remove_instance"

###TILE BUFFERS
BASE_TILES = 'base_layer_tiles'
tile_inst_buffer = None
tile_temp_inst_buffer = None
tile_inst_arr_len = None

PRIM_TILES = 'primary_overlay_tiles'
prim_tile_inst_buffer = None
prim_tile_temp_inst_buffer = None
prim_tile_inst_arr_len = None

SEC_TILES = 'secondary_overlay_tiles'
sec_tile_inst_buffer = None
sec_tile_temp_inst_buffer = None
sec_tile_inst_arr_len = None

merged_tile_inst_buffer = None
merged_tile_inst_arr_len = None

###CHARACTER BUFFERS
character_inst_buffer = None
character_temp_inst_buffer = None
character_inst_arr_len = None

###ITEM BUFFERS
item_inst_buffer = None
item_temp_inst_buffer = None
item_inst_arr_len = None

###EFFECT BUFFERS
effect_inst_buffer = None
effect_temp_inst_buffer = None
effect_inst_arr_len = None

###PROJECTILE BUFFERS
projectile_inst_buffer = None
projectile_temp_inst_buffer = None
projectile_inst_arr_len = None

###SHADOW BUFFERS
shadow_inst_buffer = None
shadow_inst_arr_len = 0
shadows_enabled = True  #debug toggle (H key)
SHADOW_DEPTH_OFFSET = 0.5         #shadows sit just behind their caster's depth
CHARACTER_OVAL_OPACITY = 0.42      #core opacity; solid to 40% of the radius, then feathers to 0 at the edge
ITEM_OVAL_OPACITY = 0.42
SHADOW_OVAL_SCALE = 1.15           #ovals are drawn larger than the old pygame images so the soft falloff has room

#Quad buffer bindings and common atrib pointers
for i, objectVAO in enumerate(VAOlist):
    glBindVertexArray(objectVAO)
    glBindBuffer(GL_ARRAY_BUFFER, quadVBO)
    glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, EBO)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

    textures.append(get_array_texture(i) if i != TYPE_SHADOW else None)  #shadow ovals are procedural, no texture array

    for j in range(12):
        glEnableVertexAttribArray(j)

    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(0))
    glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(12))

    glBindBuffer(GL_ARRAY_BUFFER, VBO[i+1])


###Lights
def set_lights():
    """Upload this frame's lights (collected by utilities.lighting) to the entity shader."""
    glUniform1i(shader.lighting_enabled_loc1, 1 if shader.lighting_enabled else 0)
    glUniform1i(shader.lght_src_count1, lighting.count)
    if lighting.count:
        glUniform4fv(shader.light_pos_radius_height_loc1, lighting.count, lighting.positions_radii_heights)
        glUniform4fv(shader.light_color_intensity_loc1, lighting.count, lighting.colors_intensities)


###Instance buffer data
#Tiles
def generate_tile_instance_buffer(tile_sprites, mode=BASE_TILES):
    global tile_temp_inst_buffer
    global prim_tile_temp_inst_buffer
    global sec_tile_temp_inst_buffer
    
    if mode == BASE_TILES:
        tile_temp_inst_buffer = {}
    elif mode == PRIM_TILES:
        prim_tile_temp_inst_buffer = {}
    elif mode == SEC_TILES:
        sec_tile_temp_inst_buffer = {}

    for tile in tile_sprites:
        x_offset = tile.tile_index[1] + 0.5
        y_offset = ((level_painter.level_y_size-1) - tile.tile_index[0]) + 0.5
        
        if mode == BASE_TILES:
            tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])
        elif mode == PRIM_TILES:
            prim_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                     tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])
        elif mode == SEC_TILES:
            sec_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                    tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])

    update_tile_instance_buffer(mode)

def update_tile_temp_instance_buffer(tile, flag, mode=BASE_TILES):
    global tile_temp_inst_buffer
    global prim_tile_temp_inst_buffer
    global sec_tile_temp_inst_buffer

    if flag == REMOVE:
        if mode == BASE_TILES:
            del tile_temp_inst_buffer[tile.tile_index]
        elif mode == PRIM_TILES:
            del prim_tile_temp_inst_buffer[tile.tile_index]
        elif mode == SEC_TILES:
            del sec_tile_temp_inst_buffer[tile.tile_index]
    
    elif flag == ADD:
        x_offset = tile.tile_index[1] + 0.5
        y_offset = ((level_painter.level_y_size-1) - tile.tile_index[0]) + 0.5
        if mode == BASE_TILES:
            tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])
        elif mode == PRIM_TILES:
            prim_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                     tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])
        elif mode == SEC_TILES:
            sec_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                    tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, [0, 0, 0, 0]])

def update_tile_instance_buffer(mode=BASE_TILES):
    global tile_inst_buffer
    global tile_inst_arr_len
    
    global prim_tile_inst_buffer
    global prim_tile_inst_arr_len
    
    global sec_tile_inst_buffer
    global sec_tile_inst_arr_len

    if mode == BASE_TILES:
        tile_inst_buffer = list(tile_temp_inst_buffer.values())
        tile_inst_arr_len = len(tile_inst_buffer)
        tile_inst_buffer = np.array(tile_inst_buffer, np.float32).flatten()

    elif mode == PRIM_TILES:
        prim_tile_inst_buffer = list(prim_tile_temp_inst_buffer.values())
        prim_tile_inst_arr_len = len(prim_tile_inst_buffer)
        prim_tile_inst_buffer = np.array(prim_tile_inst_buffer, np.float32).flatten()
    
    elif mode == SEC_TILES:
        sec_tile_inst_buffer = list(sec_tile_temp_inst_buffer.values())
        sec_tile_inst_arr_len = len(sec_tile_inst_buffer)
        sec_tile_inst_buffer = np.array(sec_tile_inst_buffer, np.float32).flatten()

def merge_tile_buffers():
    global merged_tile_inst_buffer
    global merged_tile_inst_arr_len

    merged_tile_inst_buffer = []
    merged_tile_inst_buffer.append(tile_inst_buffer)
    merged_tile_inst_buffer.append(prim_tile_inst_buffer)
    merged_tile_inst_buffer.append(sec_tile_inst_buffer)
    merged_tile_inst_buffer = np.hstack(merged_tile_inst_buffer)

    merged_tile_inst_arr_len = tile_inst_arr_len + prim_tile_inst_arr_len + sec_tile_inst_arr_len

def bind_tile_instance_buffer(wall_drawing_mode):
    glBindVertexArray(tilesVAO)

    if wall_drawing_mode == VISIBLE:
        glBufferData(GL_ARRAY_BUFFER, merged_tile_inst_buffer.nbytes, merged_tile_inst_buffer, GL_STATIC_DRAW)
    elif wall_drawing_mode == HIDDEN:
        glBufferData(GL_ARRAY_BUFFER, tile_inst_buffer.nbytes, tile_inst_buffer, GL_STATIC_DRAW)

    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[0])

#Characters
def generate_character_instance_buffer(character_sprites):
    global character_inst_buffer
    
    character_inst_buffer = []

    for sprite in character_sprites:
        character_inst_buffer += [sprite.color[0], sprite.color[1], sprite.color[2], sprite.color[3], 0, 0.5, 10000-sprite.map_position[1], 
                                  sprite.model[0], sprite.model[1], sprite.model[2], sprite.model[3], sprite.model[4], sprite.model[5], sprite.model[6], sprite.model[7], sprite.model[8], sprite.model[9], sprite.model[10], sprite.model[11], sprite.map_position[1], 1, 0, 0,
                                  sprite.texture_no[0], sprite.texture_no[1], TYPE_CHARACTER, sprite.alpha_thresh, sprite.shader_effect[0], sprite.shader_effect[1], sprite.shader_effect[2], sprite.shader_effect[3]]

    update_character_instance_buffer()

def update_character_instance_buffer():
    global character_inst_buffer
    global character_inst_arr_len

    character_inst_arr_len = len(character_inst_buffer)
    character_inst_buffer = np.array(character_inst_buffer, np.float32).flatten()

def bind_character_instance_buffer():
    glBindVertexArray(charVAO)
    glBufferData(GL_ARRAY_BUFFER, character_inst_buffer.nbytes, character_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[1])

#Items
def generate_item_instance_buffer(item_sprites):
    global item_temp_inst_buffer

    item_temp_inst_buffer = {}

    for sprite in item_sprites:
        item_temp_inst_buffer[sprite.id] = np.hstack([sprite.color, [0, 0.5, 10000-sprite.map_position[1]+sprite.z_offset], 
                                                           sprite.model[:12], [sprite.map_position[1], 1, 0, 0], sprite.texture_no, TYPE_ITEM, sprite.alpha_thresh, [0, 0, 0, 0]])

    update_item_instance_buffer()


def update_item_temp_instance_buffer(item_sprite, flag):
    global item_temp_inst_buffer

    if flag == REMOVE:
        del item_temp_inst_buffer[item_sprite.id]
    
    elif flag == ADD:
        item_temp_inst_buffer[item_sprite.id] = np.hstack([item_sprite.color, [0, 0.5, 10000-item_sprite.map_position[1]+item_sprite.z_offset], 
                                                           item_sprite.model[:12], [item_sprite.map_position[1], 1, 0, 0], item_sprite.texture_no, TYPE_ITEM, item_sprite.alpha_thresh, [0, 0, 0, 0]])

def update_item_instance_buffer():
    global item_inst_buffer
    global item_inst_arr_len

    item_inst_buffer = list(item_temp_inst_buffer.values())
    item_inst_arr_len = len(item_inst_buffer)
    item_inst_buffer = np.array(item_inst_buffer, np.float32).flatten()

def bind_item_instance_buffer():
    glBindVertexArray(itemVAO)
    glBufferData(GL_ARRAY_BUFFER, item_inst_buffer.nbytes, item_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[2])

#Effects
def generate_effect_instance_buffer(effect_sprites):
    global effect_temp_inst_buffer
    
    effect_temp_inst_buffer = {}

    for sprite in effect_sprites:
        effect_temp_inst_buffer[sprite.id] = np.hstack([sprite.color, [0, 0.5, 10000-sprite.map_position[1]+sprite.z_offset], 
                                                        sprite.model, sprite.texture_no, TYPE_EFFECT, sprite.alpha_thresh, [0, 0, 0, 0]])
                                     
    update_effect_instance_buffer()


def update_effect_temp_instance_buffer(effect_sprite, flag):
    global effect_temp_inst_buffer

    if flag == REMOVE:
        del effect_temp_inst_buffer[effect_sprite.id]
    
    elif flag == ADD:
        effect_temp_inst_buffer[effect_sprite.id] = np.hstack([effect_sprite.color, [0, 0.5, 10000-effect_sprite.map_position[1]+effect_sprite.z_offset], 
                                                               effect_sprite.model, effect_sprite.texture_no, TYPE_EFFECT, effect_sprite.alpha_thresh, [0, 0, 0, 0]])

def update_effect_instance_buffer():
    global effect_inst_buffer
    global effect_inst_arr_len

    effect_inst_buffer = list(effect_temp_inst_buffer.values())
    effect_inst_arr_len = len(effect_inst_buffer)
    effect_inst_buffer = np.array(effect_inst_buffer, np.float32).flatten()

def bind_effect_instance_buffer():
    glBindVertexArray(effectVAO)
    glBufferData(GL_ARRAY_BUFFER, effect_inst_buffer.nbytes, effect_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[3])

#Projectiles
def generate_projectile_instance_buffer(projectile_sprites):
    global projectile_inst_buffer
    
    projectile_inst_buffer = []

    for sprite in projectile_sprites:
        projectile_inst_buffer += [sprite.color[0], sprite.color[1], sprite.color[2], sprite.color[3], 0, 0, 10000-sprite.map_position[1], 
                                  sprite.model[0], sprite.model[1], sprite.model[2], sprite.model[3], sprite.model[4], sprite.model[5], sprite.model[6], sprite.model[7], sprite.model[8], sprite.model[9], sprite.model[10], sprite.model[11], sprite.map_position[1], 1, 0, 0,
                                  sprite.texture_no[0], sprite.texture_no[1], TYPE_CHARACTER, sprite.alpha_thresh, sprite.shader_effect[0], sprite.shader_effect[1], sprite.shader_effect[2], sprite.shader_effect[3]]

    update_projectile_instance_buffer()


def update_projectile_instance_buffer():
    global projectile_inst_buffer
    global projectile_inst_arr_len

    projectile_inst_arr_len = len(projectile_inst_buffer)
    projectile_inst_buffer = np.array(projectile_inst_buffer, np.float32).flatten()

def bind_projectile_instance_buffer():
    glBindVertexArray(projVAO)
    glBufferData(GL_ARRAY_BUFFER, projectile_inst_buffer.nbytes, projectile_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[4])

#Shadows
def shadow_oval_row(ground_x, ground_y, depth, size, opacity, tint=(0.0, 0.0, 0.0)):
    width, height = SHADOW_OVAL_SIZE[size]
    width, height = width * SHADOW_OVAL_SCALE, height * SHADOW_OVAL_SCALE
    return [tint[0], tint[1], tint[2], 1, 0, 0, depth - SHADOW_DEPTH_OFFSET,
            ground_x, ground_y, 0, 0, 0, 0, 0, 0, width, height, 1, 0, 0, 0, 0, 0,
            0, 0, TYPE_SHADOW, 0, opacity, 0, 0, 3]

def generate_shadow_instance_buffer(character_sprites, item_sprites):
    """Oval shadows at each caster's ground point, just behind the caster's depth (see render_shadows).
    Ovals are shadows only: entities decide via their casts_shadow flag (characters always, items unless they are
    a light source such as torches and glowing pickups, pedestals holding a light still do); projectiles cast none."""
    global shadow_inst_buffer
    global shadow_inst_arr_len

    buffer = []
    for sprite in character_sprites:
        if not sprite.casts_shadow or sprite.alpha_thresh > 0:  #boss dissolve: no shadow until the Lich has materialised
            continue
        buffer += shadow_oval_row(sprite.map_position[0], sprite.map_position[1] + sprite.shadow_offset_y, 10000-sprite.map_position[1],
                                  sprite.shadow_size, CHARACTER_OVAL_OPACITY * sprite.color[3])

    for sprite in item_sprites:
        if not sprite.casts_shadow:
            continue
        buffer += shadow_oval_row(sprite.map_position[0], sprite.map_position[1] + sprite.shadow_offset_y, 10000-sprite.map_position[1]+sprite.z_offset,
                                  sprite.shadow_size, ITEM_OVAL_OPACITY)

    shadow_inst_arr_len = len(buffer) // 31
    shadow_inst_buffer = np.array(buffer, np.float32)

###Atrib pointers
def bind_atrib_pointers():
    glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(0))
    glVertexAttribDivisor(2, 1)

    glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(16))
    glVertexAttribDivisor(3, 1)

    glVertexAttribPointer(4, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(28))
    glVertexAttribDivisor(4, 1)

    glVertexAttribPointer(5, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(44))
    glVertexAttribDivisor(5, 1)

    glVertexAttribPointer(6, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(60))
    glVertexAttribDivisor(6, 1)

    glVertexAttribPointer(7, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(76))
    glVertexAttribDivisor(7, 1)

    glVertexAttribPointer(8, 2, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(92))
    glVertexAttribDivisor(8, 1)

    glVertexAttribPointer(9, 1, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(100))
    glVertexAttribDivisor(9, 1)

    glVertexAttribPointer(10, 1, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(104))
    glVertexAttribDivisor(10, 1)

    glVertexAttribPointer(11, 4, GL_FLOAT, GL_FALSE, 124, ctypes.c_void_p(108))
    glVertexAttribDivisor(11, 1)

###Render calls
def render_level_tiles(wall_drawing_mode):
    bind_tile_instance_buffer(wall_drawing_mode)
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0) #if condition for UI ELEMENTS; all others switcher = 2
    if wall_drawing_mode == VISIBLE:
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, merged_tile_inst_arr_len)
    elif wall_drawing_mode == HIDDEN:
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, tile_inst_arr_len)

def render_characters():
    bind_character_instance_buffer()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0) #if condition for UI ELEMENTS; all others switcher = 2
    glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, character_inst_arr_len)

def render_items():
    bind_item_instance_buffer()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0) #if condition for UI ELEMENTS; all others switcher = 2
    glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, item_inst_arr_len)

def render_effects():
    bind_effect_instance_buffer()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0) #if condition for UI ELEMENTS; all others switcher = 2
    glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, effect_inst_arr_len)

def render_projectiles():
    bind_projectile_instance_buffer()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0) #if condition for UI ELEMENTS; all others switcher = 2
    glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, projectile_inst_arr_len) 

def render_shadows():
    """Draw after all entities with depth writes off: each shadow sits just behind its caster's depth, so the
    depth test lands it on everything farther away (floor, back walls, entities behind the caster) and hides it
    behind everything closer (the caster itself, entities in front, front walls). Overlapping shadows stack."""
    if not shadows_enabled or not shadow_inst_arr_len:
        return
    glBindVertexArray(shadowVAO)
    glBufferData(GL_ARRAY_BUFFER, shadow_inst_buffer.nbytes, shadow_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDepthMask(GL_FALSE)
    try:
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, shadow_inst_arr_len)
    finally:
        glDepthMask(GL_TRUE)
 