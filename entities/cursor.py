import pygame
from images.misc.cursors import *
from utilities.opengl_menu_wraper import GL_wraper
from utilities import shader



class Cursor(pygame.sprite.Sprite):
    def __init__(self,position):
        super().__init__()
        self.image = attack_cursor
        self.position = position
        self.rect = self.image.get_rect(center = (position))
        self.cursor_w = None

    def update(self):
        self.rect.center = pygame.mouse.get_pos()

    def GL_wrap_cursor_object(self):
        self.cursor_w = GL_wraper(self.rect, attack_cursor_texel, None, shader.shader, shader.projection, shader.look_at_matrix)
        self.cursor_w.bind_buffer_data()

cursor = Cursor(pygame.mouse.get_pos())
