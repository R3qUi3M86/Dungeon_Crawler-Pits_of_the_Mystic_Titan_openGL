import pygame
from utilities.constants import *


gui_weapons       = pygame.image.load("images/ui/gui_weapons.png").convert_alpha()
gui_consumables   = pygame.image.load("images/ui/gui_consumables.png").convert_alpha()
gui_weap_cons_bg  = pygame.image.load("images/ui/gui_weap_cons_bg.png").convert_alpha()
gui_player_hp_bar = pygame.image.load("images/ui/gui_player_hp_bar.png").convert_alpha()
gui_boss_hp_bar   = pygame.image.load("images/ui/gui_boss_hp_bar.png").convert_alpha()
gui_inf_sign      = pygame.image.load("images/ui/infinity.png").convert_alpha()
gui_dmg_overlay   = pygame.image.load("images/ui/damage_overlay.png").convert_alpha()

#The sheet: cell 0 blank, 1-4 ready sparkle, 5 quartz flask, 6 thunder stone. Ward stone and invisibility elixir have no
#art of their own yet: their HUD icons are the flask cell with its colour channels rearranged, appended after the sheet
#as cells 7, 8 (gui/gui_consumable.py CONS_TEX0)
GUI_FLASK_CELL = (175, 0, 35, 35)
GUI_RECOLOURED_FLASKS = [(2, 1, 0),   #ward stone: blue (new r, g, b = old b, g, r; the flask is red)
                         (1, 0, 2)]   #invisibility elixir: green

def recolour(surface, channel_order):
    """A copy of `surface` whose r, g, b are the old channels at these indices (alpha kept)."""
    recoloured = surface.copy()
    rgb = pygame.surfarray.array3d(surface)
    pixels = pygame.surfarray.pixels3d(recoloured)
    pixels[...] = rgb[..., list(channel_order)]
    del pixels  #unlock the surface
    return recoloured

def extend_consumables_sheet(sheet):
    flask = sheet.subsurface(GUI_FLASK_CELL)
    extended = pygame.Surface((sheet.get_width() + GUI_FLASK_CELL[2] * len(GUI_RECOLOURED_FLASKS), sheet.get_height()), pygame.SRCALPHA)
    extended.blit(sheet, (0, 0))
    for index, order in enumerate(GUI_RECOLOURED_FLASKS):
        extended.blit(recolour(flask, order), (sheet.get_width() + index * GUI_FLASK_CELL[2], 0))
    return extended

gui_consumables = extend_consumables_sheet(gui_consumables)

gui_weapons_cell_size = [27,47]
gui_consumables_cell_size = [35,35]
gui_weap_cons_bg_cell_size = [108,82]
gui_player_hp_bar_cell_size = [654,35]
gui_boss_hp_bar_cell_size = [734, 46]

gui_weapons_index_map = [3]
gui_consumables_index_map = [9]  #7 cells of the sheet + the 2 recoloured flasks below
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