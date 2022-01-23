from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import *
import pygame.image
import pygame.surface
from pygame.transform import flip
from OpenGL.GL import glBindTexture, glTexParameteri, glTexParameterf, glTexImage3D,glTexSubImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE
from images.level.cave_images import cave_images
from images.level.cave_images import wall_top_water_01

def get_array_texture(texture, object_index=0):
    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    
    #Set the texture wrapping params
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE) #GL_REPEAT
    glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE) #GL_REPEAT
    #Set texture filtering params
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST) #GL_LINEAR
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST) #GL_LINEAR

    glEnable(GL_TEXTURE_3D)

    #Image loading
    #img = flip(cave_images, False, True)
    img = cave_images

    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 16, 16, 240, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    for x in range(12):
        for y in range(20):
            sub_img = flip(img.subsurface((y*16,x*16,16,16)), False, True)
            img_data = pygame.image.tostring(sub_img, "RGBA")
            glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, (x*20)+y, 16, 16, 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)

    return texture
