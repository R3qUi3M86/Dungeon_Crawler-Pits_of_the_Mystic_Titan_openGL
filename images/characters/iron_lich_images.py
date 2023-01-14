import pygame
from utilities.constants import *

iron_lich_walk = [2, 2, 2, 2, 2, 2, 2, 2]
iron_lich_attack = [3, 3, 3, 3, 3, 3, 3, 3]
iron_lich_death = 7
iron_lich_overkill = 2
iron_lich_pain = 8

lich_sprite_sheet = pygame.image.load("images/characters/iron_lich/sprite_sheet.png").convert_alpha()
lich_sheet_index_map = [2, 2, 2, 2, 2, 2, 2, 2, 7, 1]
lich_anim_texture_offset = { PAIN_OFFSET: 1, ATTACK_OFFSET: 1, DEATH_OFFSET: 16, OVERKILL_OFFSET: 21 }
lich_sheet_cell_size = []
for i in range(10):
    lich_sheet_cell_size.append([121, 114])