
from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import glGenTextures
from pygame import Surface
import pygame.image
from pygame.transform import flip
from OpenGL.GL import glActiveTexture, glBindTexture, glTexParameteri, glTexSubImage3D, glTexImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE, GL_TEXTURE0

def get_texture(img : Surface, mode=GL_LINEAR):
    texture = glGenTextures(1)

    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)

    #Set the texture wrapping params
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT)
    
    #Set texture filtering params
    if mode == GL_LINEAR:
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    else:
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    
    #Image loading
    img = flip(img, False, True)
    
    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, img.get_width(), img.get_height(), 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    sub_img = img.subsurface((0,0,img.get_width(),img.get_height()))
    img_data = pygame.image.tostring(sub_img, "RGBA")
    glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, 0, img.get_width(), img.get_height(), 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)

    return texture

def get_texture_layers(surfaces, mode=GL_LINEAR):
    """Uploads same-sized surfaces as the layers of one texture array (layer i = surfaces[i]), e.g. the menu background
    and its blood mask. Returns the texture id."""
    width, height = surfaces[0].get_size()
    for surface in surfaces[1:]:
        if surface.get_size() != (width, height):
            raise ValueError(f"texture layers differ in size: {(width, height)} and {surface.get_size()}")

    texture = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT)
    filtering = GL_LINEAR if mode == GL_LINEAR else GL_NEAREST
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, filtering)
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, filtering)

    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, width, height, len(surfaces), 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    for layer, surface in enumerate(surfaces):
        img_data = pygame.image.tostring(flip(surface, False, True), "RGBA")
        glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, layer, width, height, 1, GL_RGBA, GL_UNSIGNED_BYTE, img_data)

    return texture
