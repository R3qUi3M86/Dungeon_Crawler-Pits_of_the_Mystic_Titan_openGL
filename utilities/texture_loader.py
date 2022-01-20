
from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import glGenTextures
from pygame import Surface
import pygame.image
from pygame.transform import flip
from OpenGL.GL import glActiveTexture, glBindTexture, glTexParameteri, glTexSubImage3D, glTexImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE, GL_TEXTURE0

def get_texture(img : Surface, texture, mode=GL_LINEAR):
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
    for x in range(1):
        for y in range(1):
            sub_img = img.subsurface((0,0,img.get_width(),img.get_height()))
            img_data = pygame.image.tostring(sub_img, "RGBA")
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, 0, img.get_width(), img.get_height(), 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)

    return texture

def update_texture(GL_wraped_obj, img):
    texture = glGenTextures(1)
    new_texture = get_texture(img, texture, GL_NEAREST)
    GL_wraped_obj.update_textures(new_texture)