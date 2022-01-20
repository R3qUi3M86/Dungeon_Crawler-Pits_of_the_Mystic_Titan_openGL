from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
from OpenGL.GL import glGenTextures
import pygame.image
from pygame.transform import flip
from OpenGL.GL import glActiveTexture, glBindTexture, glTexParameteri, glTexImage2D, GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE, GL_TEXTURE0

def get_texture(img, texture, mode=GL_LINEAR):
    glActiveTexture(GL_TEXTURE0)
    glBindTexture(GL_TEXTURE_2D, texture)

    #Set the texture wrapping params
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    
    #Set texture filtering params
    if mode == GL_LINEAR:
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
    else:
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    
    #Image loading
    #img = flip(img, False, True)
    img_data = pygame.image.tostring(img, "RGBA")
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.get_size()[0], img.get_size()[1], 0, GL_RGBA, GL_UNSIGNED_BYTE, img_data)

    return texture

def update_texture(GL_wraped_obj, img):
    texture = glGenTextures(1)
    new_texture = get_texture(img, texture, GL_NEAREST)
    GL_wraped_obj.update_textures(new_texture)