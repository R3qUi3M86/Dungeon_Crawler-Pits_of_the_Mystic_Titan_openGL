import pygame
import settings
from images.misc.cursors import *
from utilities import entity_manager
from utilities.opengl_menu_wraper import GL_wraper
from utilities import shader

MENU_MODE = "menu_mode"
MAP_MODE = "map_mode"

GAME_CURS_Y_OFFSET = 33

class Cursor(pygame.sprite.Sprite):
    def __init__(self,position):
        super().__init__()
        self.image = attack_cursor
        self.position = position
        self.rect = self.image.get_rect(center = (position[0]-settings.screen_width//2,settings.screen_height//2-position[1]))
        self.cursor_w = None

    def update(self, mode=MENU_MODE):
        position = pygame.mouse.get_pos()
        if mode == MENU_MODE:
            self.cursor_w.update_position((position[0]-settings.screen_width//2,settings.screen_height//2-position[1]))
        else:
            self.cursor_w.update_position((entity_manager.hero.map_position[0] - settings.screen_width//2 + position[0],(entity_manager.hero.map_position[1] + settings.screen_height//2)-position[1]+GAME_CURS_Y_OFFSET))
            self.position = entity_manager.hero.map_position[0] - (settings.screen_width//2) + position[0],(entity_manager.hero.map_position[1] + settings.screen_height//2)-position[1]

    def GL_wrap_cursor_object(self):
        self.cursor_w = GL_wraper(self.rect, attack_cursor_texel, None, shader.shader, shader.projection, shader.look_at_matrix)
        self.cursor_w.bind_buffer_data()

cursor = Cursor(pygame.mouse.get_pos())
