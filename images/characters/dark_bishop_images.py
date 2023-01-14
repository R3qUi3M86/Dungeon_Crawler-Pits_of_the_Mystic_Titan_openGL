import pygame
from utilities.constants import *

dark_bishop_walk =[2, 2, 2, 2, 2, 2, 2, 2]
dark_bishop_attack = [3, 3, 3, 3, 3, 3, 3, 3]
dark_bishop_death = 10
dark_bishop_overkill = 8
dark_bishop_pain = 8

bishop_sprite_sheet = pygame.image.load("images/characters/dark_bishop/sprite_sheet.png").convert_alpha()
bishop_sheet_index_map = [6, 6, 6, 6, 6, 6, 6, 6, 10, 8]
bishop_anim_texture_offset = { PAIN_OFFSET: 2, ATTACK_OFFSET: 3, DEATH_OFFSET: 48, OVERKILL_OFFSET: 58 }
bishop_sheet_cell_size = []
for i in range(10):
    bishop_sheet_cell_size.append([95, 79])
