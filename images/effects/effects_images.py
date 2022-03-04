import pygame
from utilities.constants import *

portal_sprite_sheet = pygame.image.load("images/effects/portal/sprite_sheet.png").convert_alpha()
portal_sprite_sheet_index_map = [7, 7, 7]
portal_sheet_cell_size = [[121,162], [121,162], [121,162]]

effects_sprite_sheet = pygame.image.load("images/effects/effects_sprite_sheet.png").convert_alpha()
effects_sprite_sheet_index_map = [9]
effects_sheet_cell_size = [[91,75]]

