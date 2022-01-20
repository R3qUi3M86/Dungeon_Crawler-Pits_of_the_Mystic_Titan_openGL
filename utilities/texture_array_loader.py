import ctypes
from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import *
import pygame.image
import pygame.surface
from pygame.transform import flip
from OpenGL.GL import glBindTexture, glTexParameteri, glTexParameterf, glTexImage3D,glTexSubImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE
from images.level.cave_images import cave_images
import numpy as np
from profile import profile


def get_all_textures():
    textures = glGenTextures(2) #TODO need to generate more

    for i, texture in enumerate(textures):
        get_texture(texture, i)

    return textures

def get_texture(texture, object_index):
    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    
    # #Set the texture wrapping params
    # glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT)
    # glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT)
    #Set texture filtering params
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST) #GL_LINEAR
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST) #GL_LINEAR

    glEnable(GL_TEXTURE_3D)

    #Image loading
    img = flip(cave_images, False, True)

    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 16, 16, 240, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    for x in range(12):
        for y in range(20):
            sub_img = img.subsurface((x*16,y*16,16,16))
            img_data = pygame.image.tostring(sub_img, "RGBA")
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, (x*20)+y, 16, 16, 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)
