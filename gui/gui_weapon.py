from gui.gui_abstract_element import GuiElement
from gui.gui_weap_cons_bg import BOX_POS_RIGHT_X, BOX_POS_Y
from entities.characters.player import Hero
from utilities.constants import *
from utilities.texture_array_loader import get_array_texture
from images.ui.gui_images import STATIC_GUI_CELL_SIZE_DICT

WEAP_ELEM_SIZE = STATIC_GUI_CELL_SIZE_DICT[WEAPON_ITEM]
WEAP_OFFSET = -19, 0
WEAP_ELEM_POS_X = BOX_POS_RIGHT_X + WEAP_OFFSET[0]
WEAP_ELEM_POS_Y = BOX_POS_Y + WEAP_OFFSET[1]

class GuiWeapon(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        
        super().__init__(
            [0, 0, 0, 1],
            [WEAP_ELEM_POS_X, WEAP_ELEM_POS_Y, 9991],
            [WEAP_ELEM_SIZE[0], WEAP_ELEM_SIZE[1], 1],
            [HERO_WEAPONS.index(hero.selected_weapon), 0],
            [0, 0, 0, 0],
            get_array_texture(WEAPON_ITEM))


    def update(self):
        super().update()
        self.texture_index = [HERO_WEAPONS.index(self.hero.selected_weapon), 0]