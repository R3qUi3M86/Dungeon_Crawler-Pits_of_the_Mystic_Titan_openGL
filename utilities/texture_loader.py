from OpenGL.raw.GL.VERSION.GL_1_0 import GL_LINEAR
import pygame.image
from pygame.transform import flip
from OpenGL.GL import glBindTexture, glTexParameteri, glTexImage2D, GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_TEXTURE_WRAP_T, GL_REPEAT, GL_TEXTURE_MIN_FILTER, GL_TEXTURE_MAG_FILTER, GL_NEAREST, GL_RGBA, GL_UNSIGNED_BYTE

def get_texture(img, texture):
    glBindTexture(GL_TEXTURE_2D, texture)

    #Set the texture wrapping params
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
    #Set texture filtering params
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST) #GL_LINEAR
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST) #GL_LINEAR

    #Image loading
    #img = flip(img, False, True)

    img_data = pygame.image.tostring(img, "RGBA")
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, img.get_size()[0], img.get_size()[1], 0, GL_RGBA, GL_UNSIGNED_BYTE, img_data)

    return texture