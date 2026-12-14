from OpenGL.GL import *
import numpy as np
import pygame
from utilities import shader
from utilities import lighting
from utilities import level_painter
from utilities.constants import HIDDEN, PLAYER, TYPE_CHARACTER, TYPE_EFFECT, TYPE_ITEM, TYPE_PROJECTILE, TYPE_SHADOW, TYPE_TILE, VISIBLE, SHADOW_OVAL_SIZE, SLAM_EFF
from utilities.texture_array_loader import get_array_texture, get_black_hole_texture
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
#The cloaked hero (invisibility elixir): left out of the character batch and drawn alone after the shadows, depth writes
#off, so what stands behind the translucent ghost still shows through it (render_cloaked_hero)
cloaked_hero_inst_buffer = None
cloaked_hero_inst_arr_len = 0

###ITEM BUFFERS
item_inst_buffer = None
item_temp_inst_buffer = None
item_inst_arr_len = None

###BLACK HOLE BUFFERS (projectiles drawn with the black hole art array)
BLACK_HOLE_SHADER_EFFECT = 7  #entities/projectiles/projectile.py BLACK_HOLE_EFFECT
BLACK_HOLE_FLOOR_DEPTH = 12   #above the base floor tiles (z_offset 10), below the primary overlays (15: lower wall bases)
                              #and everything standing on the floor
FLOOR_EFFECTS = [SLAM_EFF]    #effects that lie flat on the floor (ground rings): drawn at BLACK_HOLE_FLOOR_DEPTH too, so
                              #nothing north of them is covered by their tall quad
black_hole_inst_buffer = None
black_hole_inst_arr_len = 0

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
silhouette_inst_buffer = None
silhouette_inst_arr_len = 0
SILHOUETTE_EFFECT = 2              #effect_params.w marking a character silhouette shadow (shader.py)
MIN_SILHOUETTE_OPACITY = 0.01
SILHOUETTE_TIP_FADE = 0.7          #how much of a silhouette's opacity is gone at its tip (0 = uniform, 1 = fades to nothing)

###WARD BUBBLES (ward stone on the hero, Warded elites): procedural instances drawn after the shadows (render_ward)
WARD_EFFECT = 8                    #effect_params.w: the procedural bubble (shader.py)
WARD_BUBBLE_SIZE = (96, 104)       #px: the bubble's width and height around the hero's body
WARD_BUBBLE_LIFT = 34              #px: the bubble's centre above the hero's ground point (about mid-body)
WARD_DEPTH_OFFSET = 0.5            #just in front of the hero: the hero shows through it, walls in front still cover it
HERO_WARD_COLOR = (0.35, 0.65, 1.0)   #cool blue (the shader takes the bubble colour from the instance colour)
ELITE_WARD_COLOR = (0.25, 0.45, 1.0)  #a deeper blue on Warded elites
#Instance template (shadow VAO, no texture): colour 0-2, depth 6, centre x/y 7-8, scale w/h 15-16, strength 27, flash 28
WARD_TEMPLATE = [0, 0, 0, 1, 0, 0, 0,
                 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0,
                 0, 0, TYPE_SHADOW, 0, 0, 0, 0, WARD_EFFECT]
ward_inst_buffer = None
ward_inst_arr_len = 0

###THUNDER WAVE (thunder stone): one procedural instance per wave, drawn last from a copy of the screen
THUNDER_WAVE_EFFECT = 9            #effect_params.w: the refracting shockwave + flash (shader.py)
THUNDER_WAVE_MARGIN = 1.25         #the quad reaches past the ring's edge, so the band can run out of it
#Instance template (shadow VAO, no texture): centre x/y in the colour rg 0-1 (world px, for the shader's radial
#direction), centre 7-8, scale w/h 15-16, progress 27, flash 28, ring radius px 29
THUNDER_WAVE_TEMPLATE = [0, 0, 0, 1, 0, 0, 0,
                         0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0,
                         0, 0, TYPE_SHADOW, 0, 0, 0, 0, THUNDER_WAVE_EFFECT]
thunder_wave_inst_buffer = None
thunder_wave_inst_arr_len = 0

###ARENA FIELDS (utilities/arena_manager.py): one procedural energy curtain per sealed gate, drawn after the ward bubbles
ARENA_FIELD_EFFECT = 10                 #effect_params.w: the curtain (shader.py)
ARENA_FIELD_COLOR = (0.78, 0.22, 0.95)  #arcane violet-red
ARENA_FIELD_HEIGHT = 110                #px above the ground line
ARENA_FIELD_MARGIN = 20                 #px past each end of the gate: the curtain fades out over the walls beside it
ARENA_FIELD_COLUMN_WIDTH = 56           #px: a gate in one column is seen edge-on, as a soft glow around a thin core
ARENA_FIELD_DEPTH_OFFSET = 0.5          #just in front of what stands on the same ground line
#Instance template (shadow VAO, no texture): colour 0-2, quad height px in the colour's alpha 3, depth 6, centre x/y 7-8,
#scale w/h 15-16, quad width px in the texture layer 23, "only the base" 26 (walls hidden), rise 27, flash 28, ground px 29:
#how far up the quad its foot runs over the floor (a gate in one column; 0 = it stands on one line across the screen)
ARENA_FIELD_TEMPLATE = [0, 0, 0, 1, 0, 0, 0,
                        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0,
                        0, 0, TYPE_SHADOW, 0, 0, 0, 0, ARENA_FIELD_EFFECT]
arena_field_inst_buffer = None
arena_field_inst_arr_len = 0

###SCREEN TEXTURE: a copy of the finished world frame on texture unit 1 (fragment_src1 screenTex), for effects that
#refract what is behind them. Copied only while such an effect plays. Everything else binds on unit 0 and assumes it:
#capture_screen restores the active unit.
SCREEN_TEXTURE_UNIT = 1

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


black_hole_texture = get_black_hole_texture()  #open black holes draw from their own art array (render_projectiles)

def create_screen_texture():
    texture = glGenTextures(1)
    glActiveTexture(GL_TEXTURE0 + SCREEN_TEXTURE_UNIT)
    glBindTexture(GL_TEXTURE_2D, texture)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA8, screen_width, screen_height, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    glActiveTexture(GL_TEXTURE0)
    return texture

screen_texture = create_screen_texture()  #allocated once

def capture_screen():
    """Copy the back buffer (the world drawn so far this frame) into screen_texture."""
    glActiveTexture(GL_TEXTURE0 + SCREEN_TEXTURE_UNIT)
    glBindTexture(GL_TEXTURE_2D, screen_texture)
    glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, screen_width, screen_height)
    glActiveTexture(GL_TEXTURE0)

###Lights
def set_lights():
    """Upload this frame's lights (collected by utilities.lighting) to the entity shader."""
    glUniform1i(shader.lighting_enabled_loc1, 1 if shader.lighting_enabled else 0)
    glUniform1f(shader.time_loc1, pygame.time.get_ticks() / 1000.0)  #animates the lava surface
    glUniform1i(shader.lght_src_count1, lighting.count)
    if lighting.count:
        glUniform4fv(shader.light_pos_radius_height_loc1, lighting.count, lighting.positions_radii_heights)
        glUniform4fv(shader.light_color_intensity_loc1, lighting.count, lighting.colors_intensities)


###Instance buffer data
#Tiles
LAVA_SURFACE_EFFECT = 4   #effect_params.w: the shader turns this tile's lava-coloured pixels into animated lava

def tile_effect(tile):
    #effect_params for tiles: (lava edge world y, underglow strength, underglow fade px, LAVA_SURFACE_EFFECT) near lava,
    #else zeros
    edge_y, underglow, falloff = level_painter.lava_underglow_tiles.get(tile.tile_index, (0, 0, 1))
    if underglow or tile.tile_index in level_painter.lava_surface_tiles:
        return [edge_y, underglow, falloff, LAVA_SURFACE_EFFECT]
    return [0, 0, 0, 0]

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
                                                                tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])
        elif mode == PRIM_TILES:
            prim_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                     tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])
        elif mode == SEC_TILES:
            sec_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                    tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])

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
                                                                tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])
        elif mode == PRIM_TILES:
            prim_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                     tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])
        elif mode == SEC_TILES:
            sec_tile_temp_inst_buffer[tile.tile_index] = np.hstack([tile.color, [x_offset, y_offset, tile.z_offset], 
                                                                    tile.model, tile.texture_index, TYPE_TILE, tile.alpha_thresh, tile_effect(tile)])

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
def character_instance(sprite, cloak=0.0):
    """One character instance (31 floats). cloak: the invisibility ghost strength 0..1, in the model's unused 4th
    column .z (read by the vertex shader as v_cloak; free next to effect 6, the dash trail).
    Elite monsters: the tint rgb rides in the unused .w of the translation, rotation and scale rows (floats 10, 14, 18)
    and its strength in model[3].w (float 22); all 0 for everything else (v_elite_tint / v_elite_strength)."""
    tint = getattr(sprite, "elite_tint", None)
    if tint is None:
        tint_r = tint_g = tint_b = strength = 0
    else:
        tint_r, tint_g, tint_b = tint
        strength = sprite.elite_tint_strength
    return [sprite.color[0], sprite.color[1], sprite.color[2], sprite.color[3], 0, 0.5, 10000-sprite.map_position[1],
            sprite.model[0], sprite.model[1], sprite.model[2], tint_r, sprite.model[4], sprite.model[5], sprite.model[6], tint_g, sprite.model[8], sprite.model[9], sprite.model[10], tint_b, sprite.map_position[1], 1, cloak, strength,
            sprite.texture_no[0], sprite.texture_no[1], TYPE_CHARACTER, sprite.alpha_thresh, sprite.shader_effect[0], sprite.shader_effect[1], sprite.shader_effect[2], sprite.shader_effect[3]]

def generate_character_instance_buffer(character_sprites):
    global character_inst_buffer
    global cloaked_hero_inst_buffer
    global cloaked_hero_inst_arr_len

    character_inst_buffer = []
    cloaked_hero_inst_arr_len = 0

    for sprite in character_sprites:
        cloak = getattr(sprite, "cloak_strength", 0)
        if cloak > 0:
            #the cloaked hero is drawn alone, late and translucent (render_cloaked_hero)
            cloaked_hero_inst_buffer = np.array(character_instance(sprite, cloak), np.float32)
            cloaked_hero_inst_arr_len = 1
            continue
        character_inst_buffer += character_instance(sprite)

    update_character_instance_buffer()

def update_character_instance_buffer():
    global character_inst_buffer
    global character_inst_arr_len

    character_inst_arr_len = len(character_inst_buffer) // 31  #flat list: 31 floats per instance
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
def effect_depth(sprite):
    """A floor effect lies under everything standing on the floor; the others sort by their ground point."""
    if sprite.NAME in FLOOR_EFFECTS:
        return BLACK_HOLE_FLOOR_DEPTH
    return 10000-sprite.map_position[1]+sprite.z_offset

def generate_effect_instance_buffer(effect_sprites):
    global effect_temp_inst_buffer
    
    effect_temp_inst_buffer = {}

    for sprite in effect_sprites:
        effect_temp_inst_buffer[sprite.id] = np.hstack([sprite.color, [0, 0.5, effect_depth(sprite)], 
                                                        sprite.model, sprite.texture_no, TYPE_EFFECT, sprite.alpha_thresh, [0, 0, 0, 0]])
                                     
    update_effect_instance_buffer()


def update_effect_temp_instance_buffer(effect_sprite, flag):
    global effect_temp_inst_buffer

    if flag == REMOVE:
        del effect_temp_inst_buffer[effect_sprite.id]
    
    elif flag == ADD:
        effect_temp_inst_buffer[effect_sprite.id] = np.hstack([effect_sprite.color, [0, 0.5, effect_depth(effect_sprite)], 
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
    global black_hole_inst_buffer
    
    projectile_inst_buffer = []
    black_hole_inst_buffer = []

    for sprite in projectile_sprites:
        #an open or collapsing black hole (shader effect 7) samples the black hole art array: its own draw call
        target = black_hole_inst_buffer if sprite.shader_effect[3] == BLACK_HOLE_SHADER_EFFECT else projectile_inst_buffer
        #an open hole lies on the floor: depth just above the floor tiles, so every character, wall and shadow draws
        #over it; from the collapse flash on (is_black_hole off) it is back at its own depth and the blast covers them
        depth = BLACK_HOLE_FLOOR_DEPTH if getattr(sprite, "is_black_hole", False) else 10000-sprite.map_position[1]
        target += [sprite.color[0], sprite.color[1], sprite.color[2], sprite.color[3], 0, 0, depth, 
                                  sprite.model[0], sprite.model[1], sprite.model[2], sprite.model[3], sprite.model[4], sprite.model[5], sprite.model[6], sprite.model[7], sprite.model[8], sprite.model[9], sprite.model[10], sprite.model[11], sprite.map_position[1], 1, 0, 0,
                                  sprite.texture_no[0], sprite.texture_no[1], TYPE_CHARACTER, sprite.alpha_thresh, sprite.shader_effect[0], sprite.shader_effect[1], sprite.shader_effect[2], sprite.shader_effect[3]]

    update_projectile_instance_buffer()


def update_projectile_instance_buffer():
    global projectile_inst_buffer
    global projectile_inst_arr_len
    global black_hole_inst_buffer
    global black_hole_inst_arr_len

    projectile_inst_arr_len = len(projectile_inst_buffer) // 31  #flat list: 31 floats per instance
    projectile_inst_buffer = np.array(projectile_inst_buffer, np.float32).flatten()
    black_hole_inst_arr_len = len(black_hole_inst_buffer) // 31
    black_hole_inst_buffer = np.array(black_hole_inst_buffer, np.float32).flatten()

def bind_projectile_instance_buffer():
    glBindVertexArray(projVAO)
    glBufferData(GL_ARRAY_BUFFER, projectile_inst_buffer.nbytes, projectile_inst_buffer, GL_STATIC_DRAW)
    bind_atrib_pointers()
    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[4])

#Shadows
#Oval instance template: everything but the per-oval columns filled in by generate_shadow_instance_buffer
#(tint rgb 0-2 = black, depth 6, ground x/y 7-8, scale w/h 15-16, opacity 27); effect 3 = procedural oval
SHADOW_OVAL_TEMPLATE = np.array([0, 0, 0, 1, 0, 0, 0,
                                 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0,
                                 0, 0, TYPE_SHADOW, 0, 0, 0, 0, 3], np.float32)
OVAL_COLUMNS = [6, 7, 8, 15, 16, 27]
SHADOW_OVAL_DIMENSIONS = {size: (width * SHADOW_OVAL_SCALE, height * SHADOW_OVAL_SCALE) for size, (width, height) in SHADOW_OVAL_SIZE.items()}

def generate_shadow_instance_buffer(character_sprites, item_sprites):
    """Oval shadows at each caster's ground point, just behind the caster's depth (see render_shadows).
    Ovals are shadows only: entities decide via their casts_shadow flag (characters always, items unless they are
    a light source such as torches and glowing pickups, pedestals holding a light still do); projectiles cast none."""
    global shadow_inst_buffer
    global shadow_inst_arr_len

    ovals = []  #per oval: depth, ground x, ground y, width, height, opacity
    for sprite in character_sprites:
        if not sprite.casts_shadow or sprite.alpha_thresh > 0:  #boss dissolve: no shadow until the Lich has materialised
            continue
        shadow_factor = sprite.get_shadow_factor()
        if shadow_factor <= 0:
            continue
        x, y = sprite.map_position
        width, height = SHADOW_OVAL_DIMENSIONS[sprite.shadow_size]
        ovals += [10000 - y - SHADOW_DEPTH_OFFSET, x, y + sprite.shadow_offset_y, width, height, CHARACTER_OVAL_OPACITY * sprite.color[3] * shadow_factor]

    for sprite in item_sprites:
        if not sprite.casts_shadow:
            continue
        x, y = sprite.map_position
        width, height = SHADOW_OVAL_DIMENSIONS[sprite.shadow_size]
        ovals += [10000 - y + sprite.z_offset - SHADOW_DEPTH_OFFSET, x, y + sprite.shadow_offset_y, width, height, ITEM_OVAL_OPACITY]

    shadow_inst_arr_len = len(ovals) // 6
    buffer = np.tile(SHADOW_OVAL_TEMPLATE, (shadow_inst_arr_len, 1))
    buffer[:, OVAL_COLUMNS] = np.array(ovals, np.float32).reshape(-1, 6)
    shadow_inst_buffer = buffer.ravel()

def generate_silhouette_instance_buffer(character_sprites):
    """Per-light silhouette shadows: each living or dying character's current animation frame, laid onto the floor
    away from each of its (up to lighting.K) strongest lights. The frame is taken from the sheet row the light sees
    (death/overkill have no direction rows and reuse the current layer). Drawn with the character texture array at
    the caster's depth minus SHADOW_DEPTH_OFFSET, like the ovals. The hero ignores its own lantern."""
    global silhouette_inst_buffer
    global silhouette_inst_arr_len

    casters = [sprite for sprite in character_sprites if sprite.casts_shadow and not sprite.is_dead and sprite.get_shadow_factor() > 0]
    if not casters or not lighting.count:
        silhouette_inst_arr_len = 0
        return

    ground = [sprite.map_position for sprite in casters]
    exclude = [lighting.hero_light_index if sprite.TYPE == PLAYER else -1 for sprite in casters]
    casts = np.stack(lighting.shadow_casts(ground, exclude), axis=-1)  #C x K x (opacity, gx, gy, wx, wy, view_angle)
    active = np.nonzero((casts[:, :, 0] >= MIN_SILHOUETTE_OPACITY).any(axis=1))[0]  #leave numpy only for lit casters

    buffer = []
    for c, sprite_casts in zip(active.tolist(), casts[active].tolist()):
        sprite = casters[c]
        row = int(sprite.texture_index[1])
        pivot = sprite.IMAGE_DISPLAY_CORRECTION / sprite.model[9]  #feet height in the quad's 0..1 local space
        depth = 10000 - sprite.map_position[1] - SHADOW_DEPTH_OFFSET
        model = [float(v) for v in sprite.model[:12]]  #plain floats: numpy scalars make the list -> array conversion slow
        for opacity, gx, gy, wx, wy, view_angle in sprite_casts:
            shadow_opacity = opacity * sprite.color[3] * sprite.get_shadow_factor()
            if shadow_opacity < MIN_SILHOUETTE_OPACITY:
                continue
            if row < 8:
                #sheets are drawn as seen from the south (camera looks north = 90 deg); the light looks along u, so
                #rotate the facing row by the angle between the two views, snapped to the 45 deg sectors
                light_sector = int(round(view_angle / 45.0))
                layer = sprite.texture_layer((row + 2 - light_sector) % 8, sprite.texture_index[2], sprite.texture_index[3])
            else:
                layer = sprite.texture_no[0]
            buffer += [0, 0, 0, 1, 0, 0.5, depth, *model, gx, gy, wx, wy,
                       layer, sprite.texture_no[1], TYPE_CHARACTER, sprite.alpha_thresh, shadow_opacity, pivot, SILHOUETTE_TIP_FADE, SILHOUETTE_EFFECT]

    silhouette_inst_arr_len = len(buffer) // 31
    silhouette_inst_buffer = np.array(buffer, np.float32)

#Ward bubbles
def ward_instance(position, size, lift, strength, flash, color):
    """One bubble: .x strength (charges left / max, the fill thins as they drop), .y the absorb flash 0..1."""
    x, y = position
    instance = list(WARD_TEMPLATE)
    instance[0], instance[1], instance[2] = color
    instance[6] = 10000 - y + WARD_DEPTH_OFFSET
    instance[7], instance[8] = x, y + lift
    instance[15], instance[16] = size
    instance[27] = strength
    instance[28] = flash
    return instance

def generate_ward_instance_buffer(hero, charges_max, characters=()):
    """The hero's ward stone bubble while it holds charges, plus one per warded monster in `characters` holding
    charges (Warded elites, the Iron Lich from its second phase)."""
    global ward_inst_buffer
    global ward_inst_arr_len

    buffer = []
    if hero.ward_charges > 0 and hero.is_living:
        buffer += ward_instance(hero.map_position, WARD_BUBBLE_SIZE, WARD_BUBBLE_LIFT, hero.ward_charges / charges_max, hero.ward_flash, HERO_WARD_COLOR)
    for character in characters:
        if getattr(character, "ward_charges_max", 0) <= 0:
            continue  #the hero (drawn above) and monsters without a ward
        if character.ward_charges > 0 and character.is_living and not character.is_untargetable():
            width, height, lift = character.get_ward_bubble()
            buffer += ward_instance(character.map_position, (width, height), lift, character.ward_charges / character.ward_charges_max,
                                    character.ward_flash, character.ward_color or ELITE_WARD_COLOR)
    ward_inst_arr_len = len(buffer) // 31
    ward_inst_buffer = np.array(buffer, np.float32) if buffer else None

#Arena fields
def generate_arena_field_instance_buffer(fields, wall_drawing_mode):
    """fields: arena_manager.active_fields(). Built after the arena manager's update, every frame. With the walls hidden
    (TAB) only each curtain's glowing foot on the floor is drawn."""
    global arena_field_inst_buffer
    global arena_field_inst_arr_len

    arena_field_inst_arr_len = len(fields)
    if not fields:
        return
    buffer = []
    for x, ground_y, length, is_column, rise, flash in fields:
        if is_column:
            width, height, depth_y = ARENA_FIELD_COLUMN_WIDTH, length + ARENA_FIELD_HEIGHT, ground_y + length / 2
        else:
            width, height, depth_y = length + 2 * ARENA_FIELD_MARGIN, ARENA_FIELD_HEIGHT, ground_y
        instance = list(ARENA_FIELD_TEMPLATE)
        instance[0], instance[1], instance[2] = ARENA_FIELD_COLOR
        instance[3] = height
        instance[6] = 10000 - depth_y + ARENA_FIELD_DEPTH_OFFSET
        instance[7], instance[8] = x, ground_y + height / 2
        instance[15], instance[16] = width, height
        instance[23] = width
        instance[26] = 1 if wall_drawing_mode == HIDDEN else 0
        instance[27] = rise
        instance[28] = flash
        instance[29] = length if is_column else 0
        buffer += instance
    arena_field_inst_buffer = np.array(buffer, np.float32)

#Thunder waves
def generate_thunder_wave_instance_buffer(waves):
    global thunder_wave_inst_buffer
    global thunder_wave_inst_arr_len

    thunder_wave_inst_arr_len = len(waves)
    if not waves:
        return
    buffer = []
    for wave in waves:
        x, y = wave.map_position
        instance = list(THUNDER_WAVE_TEMPLATE)
        instance[0], instance[1] = x, y
        instance[7], instance[8] = x, y
        instance[15] = 2 * wave.radius * THUNDER_WAVE_MARGIN
        instance[16] = 2 * wave.radius * lighting.GROUND_SQUASH * THUNDER_WAVE_MARGIN
        instance[27] = wave.progress()
        instance[28] = wave.flash()
        instance[29] = wave.radius
        buffer += instance
    thunder_wave_inst_buffer = np.array(buffer, np.float32)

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
    if black_hole_inst_arr_len:
        glBufferData(GL_ARRAY_BUFFER, black_hole_inst_buffer.nbytes, black_hole_inst_buffer, GL_STATIC_DRAW)
        bind_atrib_pointers()
        glBindTexture(GL_TEXTURE_2D_ARRAY, black_hole_texture)
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, black_hole_inst_arr_len)

def render_cloaked_hero():
    """The cloaked hero alone, after the shadows (and before the ward bubble): depth test on (walls in front still hide
    it), depth writes off (items, effects and projectiles behind it are not cut out)."""
    if not cloaked_hero_inst_arr_len:
        return
    if shader.CLOAK_DISTORTION:
        capture_screen()  #the distortion bends what is already drawn behind the hero (only while cloaked)
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDepthMask(GL_FALSE)
    try:
        glBindVertexArray(charVAO)
        glBufferData(GL_ARRAY_BUFFER, cloaked_hero_inst_buffer.nbytes, cloaked_hero_inst_buffer, GL_STATIC_DRAW)
        bind_atrib_pointers()
        glBindTexture(GL_TEXTURE_2D_ARRAY, textures[TYPE_CHARACTER])
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, cloaked_hero_inst_arr_len)
    finally:
        glDepthMask(GL_TRUE)

def render_ward():
    """The ward bubbles (hero and Warded elites), translucent over their bodies: depth test on (walls in front cover
    them), depth writes off."""
    if not ward_inst_arr_len:
        return
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDepthMask(GL_FALSE)
    try:
        glBindVertexArray(shadowVAO)
        glBufferData(GL_ARRAY_BUFFER, ward_inst_buffer.nbytes, ward_inst_buffer, GL_STATIC_DRAW)
        bind_atrib_pointers()
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, ward_inst_arr_len)
    finally:
        glDepthMask(GL_TRUE)

def render_arena_fields():
    """The curtains on a sealed arena's gates, translucent: depth test on (walls and characters in front cover them),
    depth writes off."""
    if not arena_field_inst_arr_len:
        return
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDepthMask(GL_FALSE)
    try:
        glBindVertexArray(shadowVAO)
        glBufferData(GL_ARRAY_BUFFER, arena_field_inst_buffer.nbytes, arena_field_inst_buffer, GL_STATIC_DRAW)
        bind_atrib_pointers()
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, arena_field_inst_arr_len)
    finally:
        glDepthMask(GL_TRUE)

def render_thunder_waves():
    """Last in the world pass: copy the screen, then draw each wave from the copy (it replaces the pixels it covers:
    refracted in its band, brightened by the flash). No depth test: the wave bends everything, walls in front too."""
    if not thunder_wave_inst_arr_len:
        return
    capture_screen()
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDisable(GL_DEPTH_TEST)
    try:
        glBindVertexArray(shadowVAO)
        glBufferData(GL_ARRAY_BUFFER, thunder_wave_inst_buffer.nbytes, thunder_wave_inst_buffer, GL_STATIC_DRAW)
        bind_atrib_pointers()
        glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, thunder_wave_inst_arr_len)
    finally:
        glEnable(GL_DEPTH_TEST)

def render_shadows():
    """Silhouettes, then ovals. Draw after all entities with depth writes off: each shadow sits just behind its caster's depth, so the
    depth test lands it on everything farther away (floor, back walls, entities behind the caster) and hides it
    behind everything closer (the caster itself, entities in front, front walls). Overlapping shadows stack."""
    if not shadows_enabled or not (shadow_inst_arr_len or silhouette_inst_arr_len):
        return
    glUniform1f(shader.alpha_loc1, 1.0)
    glUniform1i(shader.switcher_loc1, 0)
    glDepthMask(GL_FALSE)
    try:
        if silhouette_inst_arr_len:
            glBindVertexArray(charVAO)
            glBufferData(GL_ARRAY_BUFFER, silhouette_inst_buffer.nbytes, silhouette_inst_buffer, GL_STATIC_DRAW)
            bind_atrib_pointers()
            glBindTexture(GL_TEXTURE_2D_ARRAY, textures[TYPE_CHARACTER])
            glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, silhouette_inst_arr_len)
        if shadow_inst_arr_len:
            glBindVertexArray(shadowVAO)
            glBufferData(GL_ARRAY_BUFFER, shadow_inst_buffer.nbytes, shadow_inst_buffer, GL_STATIC_DRAW)
            bind_atrib_pointers()
            glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, shadow_inst_arr_len)
    finally:
        glDepthMask(GL_TRUE)
 