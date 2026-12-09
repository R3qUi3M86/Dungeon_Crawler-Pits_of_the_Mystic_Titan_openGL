import pygame
from utilities.constants import *


gui_weapons       = pygame.image.load("images/ui/gui_weapons.png").convert_alpha()
gui_consumables   = pygame.image.load("images/ui/gui_consumables.png").convert_alpha()
gui_weap_cons_bg  = pygame.image.load("images/ui/gui_weap_cons_bg.png").convert_alpha()
gui_player_hp_bar = pygame.image.load("images/ui/gui_player_hp_bar.png").convert_alpha()
gui_boss_hp_bar   = pygame.image.load("images/ui/gui_boss_hp_bar.png").convert_alpha()
gui_inf_sign      = pygame.image.load("images/ui/infinity.png").convert_alpha()
gui_dmg_overlay   = pygame.image.load("images/ui/damage_overlay.png").convert_alpha()

#The sheet: cell 0 blank, 1-4 ready sparkle, 5 quartz flask, 6 thunder stone, 7 ward stone, 8 invisibility elixir
#(gui/gui_consumable.py CONS_TEX0)

gui_weapons_cell_size = [27,47]
gui_consumables_cell_size = [35,35]
gui_weap_cons_bg_cell_size = [108,82]
gui_player_hp_bar_cell_size = [654,35]
gui_boss_hp_bar_cell_size = [734, 46]

gui_weapons_index_map = [3]
gui_consumables_index_map = [9]
gui_weap_cons_index_map = [2]
gui_player_hp_bar_index_map = [1, 1, 1, 1]
gui_boss_hp_bar_index_map = [1, 1, 1]

STATIC_GUI_IMG_DICT = {
    WEAPON_ITEM: gui_weapons, 
    CONSUMABLE_ITEM: gui_consumables, 
    WEAP_CONS_BG: gui_weap_cons_bg, 
    PLAYER_HEALTH: gui_player_hp_bar, 
    BOSS_HEALTH: gui_boss_hp_bar}

STATIC_GUI_CELL_SIZE_DICT = {
    WEAPON_ITEM: gui_weapons_cell_size, 
    CONSUMABLE_ITEM: gui_consumables_cell_size, 
    WEAP_CONS_BG: gui_weap_cons_bg_cell_size, 
    PLAYER_HEALTH: gui_player_hp_bar_cell_size, 
    BOSS_HEALTH: gui_boss_hp_bar_cell_size}

STATIC_GUI_INDEX_MAP_DICT = {
    WEAPON_ITEM: gui_weapons_index_map, 
    CONSUMABLE_ITEM: gui_consumables_index_map, 
    WEAP_CONS_BG: gui_weap_cons_index_map, 
    PLAYER_HEALTH: gui_player_hp_bar_index_map, 
    BOSS_HEALTH: gui_boss_hp_bar_index_map}