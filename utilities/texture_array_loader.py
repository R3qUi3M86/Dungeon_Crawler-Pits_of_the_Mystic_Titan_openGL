from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import *
import pygame.image
import pygame.surface
from pygame import SRCALPHA
from pygame.transform import flip
from OpenGL.GL import glBindTexture, glTexParameteri, glTexParameterf, glTexImage3D,glTexSubImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE
from images.level.cave_images import cave_images
from images.characters.fighter_images import *
from images.characters.ettin_images import *
from images.characters.dark_bishop_images import *
from images.characters.iron_lich_images import *
from images.items.item_images import *
from images.effects.effects_images import *
from images.projectiles.projectile_images import *
from images.projectiles import black_hole_images
from images.ui.gui_images import *
from utilities.constants import *

texture_no = 0

def get_array_texture(object_type=TYPE_TILE):
    global texture_no

    texture = glGenTextures(1)
    texture_no = 0
    
    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    
    #Set the texture wrapping params
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE) #GL_REPEAT
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE) #GL_REPEAT
    #Set texture filtering params
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST) #GL_LINEAR
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST) #GL_LINEAR

    glEnable(GL_TEXTURE_3D)

    #Image loading
    if object_type == TYPE_TILE:
        img = cave_images
    elif object_type == TYPE_CHARACTER:
        img_array = [fighter_sprite_sheet, ettin_sprite_sheet, bishop_sprite_sheet, lich_sprite_sheet]
        sheet_index_map_array = [fighter_sheet_index_map, ettin_sheet_index_map, bishop_sheet_index_map, lich_sheet_index_map]
        sheet_cell_size_array = [fighter_sheet_cell_size, ettin_sheet_cell_size, bishop_sheet_cell_size, lich_sheet_cell_size]
    elif object_type == TYPE_ITEM:
        img_array = [pickable_item_sprite_sheet, decor_item_sprite_sheet, consumable_pickup_sprite_sheet]
        sheet_index_map_array = [pickable_item_index_map, decor_item_index_map, consumable_pickup_index_map]
        sheet_cell_size_array = [pickable_item_sheet_cell_size, decor_item_sheet_cell_size, consumable_pickup_sheet_cell_size]
    elif object_type == TYPE_EFFECT:
        img_array = [portal_sprite_sheet, effects_sprite_sheet, slam_sprite_sheet]
        sheet_index_map_array = [portal_sheet_index_map, effects_sheet_index_map, slam_sheet_index_map]
        sheet_cell_size_array = [portal_sheet_cell_size, effects_sheet_cell_size, slam_sheet_cell_size]
    elif object_type == TYPE_PROJECTILE:
        img_array = [projectile_sprite_sheet]
        sheet_index_map_array = [projectile_sheet_index_map]
        sheet_cell_size_array = [projectile_sheet_cell_size]
    elif object_type in STATIC_GUI:
        img_array = STATIC_GUI_IMG_DICT[object_type]
        sheet_index_map_array = STATIC_GUI_INDEX_MAP_DICT[object_type]
        sheet_cell_size_array = STATIC_GUI_CELL_SIZE_DICT[object_type]
    else:
        img = cave_images

    if object_type == TYPE_TILE:
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 16, 16, 240, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for x in range(12):
            for y in range(20):
                sub_img = flip(img.subsurface((y*16,x*16,16,16)), False, True)
                img_data = pygame.image.tostring(sub_img, "RGBA")
                glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, texture_no, 16, 16, 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)
                texture_no += 1
    
    elif object_type == TYPE_CHARACTER:
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 256, 256, 244, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for n, img in enumerate(img_array):
            create_entity_texture(img, sheet_index_map_array[n], sheet_cell_size_array[n])

    elif object_type == TYPE_ITEM:
        item_layers = sum(pickable_item_index_map) + sum(decor_item_index_map) + sum(consumable_pickup_index_map)
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 128, 128, item_layers, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for n, img in enumerate(img_array):
            create_entity_texture(img, sheet_index_map_array[n], sheet_cell_size_array[n], size=[128,128])

    elif object_type == TYPE_EFFECT:
        effect_layers = sum(portal_sheet_index_map) + sum(effects_sheet_index_map) + sum(slam_sheet_index_map)
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 256, 256, effect_layers, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for n, img in enumerate(img_array):
            create_entity_texture(img, sheet_index_map_array[n], sheet_cell_size_array[n], size=[256,256])   

    elif object_type == TYPE_PROJECTILE:
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 128, 128, 50, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        for n, img in enumerate(img_array):
            create_entity_texture(img, sheet_index_map_array[n], sheet_cell_size_array[n], size=[128,128])     

    elif object_type in STATIC_GUI:
        glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, sheet_cell_size_array[0], sheet_cell_size_array[1], sum(sheet_index_map_array), 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
        create_gui_texture(img_array, sheet_index_map_array, sheet_cell_size_array)

    return texture

def get_black_hole_texture():
    """The black hole art (images/projectiles/black_hole_images.py) in its own array: premultiplied layers, smooth
    filtering with mipmaps (the shader spins and scales the disc, so nearest sampling would shimmer)."""
    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR_MIPMAP_LINEAR)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    size = black_hole_images.BLACK_HOLE_LAYER_SIZE
    layers = black_hole_images.load_black_hole_layers()
    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, size, size, len(layers), 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    for layer, surface in enumerate(layers):
        img_data = pygame.image.tostring(flip(surface, False, True), "RGBA")
        glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, layer, size, size, 1, GL_RGBA, GL_UNSIGNED_BYTE, img_data)
    glGenerateMipmap(GL_TEXTURE_2D_ARRAY)
    return texture

def create_entity_texture(img_sprite_sheet, sheet_index_map, sheet_cell_size, size=[256,256]):
    global texture_no
    
    vert_rect_start_pos = 0
    for x in range(len(sheet_index_map)):
        for y in range(sheet_index_map[x]):
            sub_img = flip(img_sprite_sheet.subsurface((y*sheet_cell_size[x][0], vert_rect_start_pos, sheet_cell_size[x][0], sheet_cell_size[x][1])), False, True)
            entity_surf = pygame.Surface((size[0],size[1]), SRCALPHA)
            entity_surf_rect = entity_surf.get_rect()
            sub_img_rect = sub_img.get_rect()
            sub_img_rect.center = entity_surf_rect.center
            entity_surf.blit(sub_img, sub_img_rect)
            img_data = pygame.image.tostring(entity_surf, "RGBA")
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, texture_no, size[0], size[1], 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)
            texture_no += 1
        vert_rect_start_pos += sheet_cell_size[x][1]


def create_gui_texture(img_sprite_sheet, sheet_index_map, sheet_cell_size):
    global texture_no
    
    vert_rect_start_pos = 0
    for x in range(len(sheet_index_map)):
        for y in range(sheet_index_map[x]):
            sub_img = flip(img_sprite_sheet.subsurface((y*sheet_cell_size[0], vert_rect_start_pos, sheet_cell_size[0], sheet_cell_size[1])), False, True)
            entity_surf = pygame.Surface((sheet_cell_size[0],sheet_cell_size[1]), SRCALPHA)
            entity_surf_rect = entity_surf.get_rect()
            sub_img_rect = sub_img.get_rect()
            sub_img_rect.center = entity_surf_rect.center
            entity_surf.blit(sub_img, sub_img_rect)
            img_data = pygame.image.tostring(entity_surf, "RGBA")
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, texture_no, sheet_cell_size[0], sheet_cell_size[1], 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)
            texture_no += 1
        vert_rect_start_pos += sheet_cell_size[1]