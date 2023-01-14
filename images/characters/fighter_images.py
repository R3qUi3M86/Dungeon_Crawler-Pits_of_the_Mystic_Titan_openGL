import pygame

character_walk = [4, 4, 4, 4, 4, 4, 4, 4]
character_attack = [2, 2, 2, 2, 2, 2, 2, 2]
character_death = 7
character_overkill = 10
character_pain = 8

fighter_sprite_sheet = pygame.image.load("images/characters/fighter/sprite_sheet.png").convert_alpha()
fighter_sheet_index_map = [7, 7, 7, 7, 7, 7, 7, 7, 7, 10]
fighter_sheet_cell_size = []
for i in range(10):
    fighter_sheet_cell_size.append([128, 128])



