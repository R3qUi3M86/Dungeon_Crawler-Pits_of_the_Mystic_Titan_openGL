import pygame
from utilities.constants import *

pickable_item_sprite_sheet = pygame.image.load("images/items/pickable_items.png").convert_alpha()
pickable_item_index_map = [3, 7, 2, 8, 1]
pickable_item_sheet_cell_size = [[17,20], [20,20], [45,42], [26,28], [19,25]]

decor_item_sprite_sheet = pygame.image.load("images/items/decor_items.png").convert_alpha()
decor_item_index_map = [8, 8, 8, 8]
decor_item_sheet_cell_size = [[70,128], [13,57], [41,82], [35,40]]

#World pickups for the shop consumables (dropped by elites): their HUD icons, cells 6-8 of gui_consumables.png
#(thunder stone, ward stone, invisibility elixir), shrunk to floor size. Layers after the decor items.
CONSUMABLE_PICKUP_CELL = 35       #gui_consumables cell size
CONSUMABLE_PICKUP_FIRST_CELL = 6
CONSUMABLE_PICKUP_SIZE = 24       #px on the floor
def build_consumable_pickup_sheet():
    gui_sheet = pygame.image.load("images/ui/gui_consumables.png").convert_alpha()
    sheet = pygame.Surface((CONSUMABLE_PICKUP_SIZE * 3, CONSUMABLE_PICKUP_SIZE), pygame.SRCALPHA)
    for n in range(3):
        cell = gui_sheet.subsurface(((CONSUMABLE_PICKUP_FIRST_CELL + n) * CONSUMABLE_PICKUP_CELL, 0, CONSUMABLE_PICKUP_CELL, CONSUMABLE_PICKUP_CELL))
        sheet.blit(pygame.transform.smoothscale(cell, (CONSUMABLE_PICKUP_SIZE, CONSUMABLE_PICKUP_SIZE)), (n * CONSUMABLE_PICKUP_SIZE, 0))
    return sheet
consumable_pickup_sprite_sheet = build_consumable_pickup_sheet()
consumable_pickup_index_map = [3]
consumable_pickup_sheet_cell_size = [[CONSUMABLE_PICKUP_SIZE, CONSUMABLE_PICKUP_SIZE]]

ANIMATED_ITEMS = [EMERALD_CROSSBOW_QUIVER,
                  QUARTZ_FLASK, 
                  WALL_TORCH, 
                  FLAME_PEDESTAL1, 
                  GOLD_COINS, 
                  NECRO_SMALL_AMMO, 
                  NECRO_LARGE_AMMO]

DESTRUCTIBLE_ITEMS = [VASE]
