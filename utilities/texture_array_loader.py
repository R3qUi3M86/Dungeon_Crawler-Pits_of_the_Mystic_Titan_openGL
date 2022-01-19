import ctypes
from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import *
import pygame.image
import pygame.surface
from pygame.transform import flip
from OpenGL.GL import glBindTexture, glTexParameteri, glTexParameterf, glTexImage3D,glTexSubImage3D, GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE
import numpy as np
from profile import profile

def get_texture(img, texture):


    glBindTexture(GL_TEXTURE_2D_ARRAY, texture)
    
    # #Set the texture wrapping params
    # glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_S, GL_REPEAT)
    # glTexParameteri(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_WRAP_T, GL_REPEAT)
    #Set texture filtering params
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MIN_FILTER, GL_NEAREST) #GL_LINEAR
    glTexParameterf(GL_TEXTURE_2D_ARRAY, GL_TEXTURE_MAG_FILTER, GL_NEAREST) #GL_LINEAR

    glEnable(GL_TEXTURE_3D)

    #Image loading
    img = flip(img, False, True)

    glTexImage3D(GL_TEXTURE_2D_ARRAY, 0, GL_RGBA, 16, 16, 2, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)
    for i in range(2):
        sub_img = img.subsurface((0,i*16,16,16))
        img_data = pygame.image.tostring(sub_img, "RGBA")
        glTexSubImage3D(GL_TEXTURE_2D_ARRAY, 0, 0, 0, i, 16, 16, 1, GL_RGBA,  GL_UNSIGNED_BYTE, img_data)

    return texture

@profile
def generate_texture_indices_buffer():
    instance_texel_array = []
    for i in range(11):
        for j in range(11):
            if i%2 == 0:
                texel_index = 0
            else:
                texel_index = 1
            instance_texel_array.append(texel_index)

    instance_texel_array = np.array(instance_texel_array, np.float32)

    instVBO_tex = glGenBuffers(1)
    glBindBuffer(GL_ARRAY_BUFFER, instVBO_tex)
    glBufferData(GL_ARRAY_BUFFER, instance_texel_array.nbytes, instance_texel_array, GL_STATIC_DRAW)

    glEnableVertexAttribArray(5)
    glVertexAttribPointer(5, 1, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glVertexAttribDivisor(5, 1)