import pygame
from utilities.constants import *

ettin_walk =[4, 4, 4, 4, 4, 4, 4, 4]
ettin_attack = [3, 3, 3, 3, 3, 3, 3, 3]
ettin_death = 7
ettin_overkill = 10
ettin_pain = 8

ettin_sprite_sheet = pygame.image.load("images/characters/ettin/sprite_sheet.png").convert_alpha()
ettin_sheet_index_map = [8, 8, 8, 8, 8, 8, 8, 8, 7, 10]
ettin_anim_texture_offset = { PAIN_OFFSET: 4, ATTACK_OFFSET: 5, DEATH_OFFSET: 64, OVERKILL_OFFSET: 71 }
ettin_sheet_cell_size = []
for i in range(10):
    ettin_sheet_cell_size.append([150, 110])
