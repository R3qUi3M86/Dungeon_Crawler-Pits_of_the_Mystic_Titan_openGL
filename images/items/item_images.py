import pygame
from utilities.constants import *

pickable_item_sprite_sheet = pygame.image.load("images/items/pickable_items.png").convert_alpha()
pickable_item_index_map = [3, 7, 2, 8, 1]
pickable_item_sheet_cell_size = [[17,20], [20,20], [45,42], [26,28], [19,25]]

decor_item_sprite_sheet = pygame.image.load("images/items/decor_items.png").convert_alpha()
decor_item_index_map = [8, 8, 8, 8]
decor_item_sheet_cell_size = [[71,128], [13,57], [41,82], [35,48]]

ANIMATED_ITEMS = [EMERALD_CROSSBOW_QUIVER,
                  QUARTZ_FLASK, 
                  WALL_TORCH, 
                  FLAME_PEDESTAL1, 
                  GOLD_COINS, 
                  NECRO_SMALL_AMMO, 
                  NECRO_LARGE_AMMO]

DESTRUCTIBLE_ITEMS = [VASE]
