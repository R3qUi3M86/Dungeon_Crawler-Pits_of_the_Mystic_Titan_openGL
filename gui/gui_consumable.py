from gui.gui_abstract_element import GuiElement
from gui.gui_weap_cons_bg import BOX_POS_LEFT_X, BOX_POS_Y
from entities.characters.player import Hero
from entities.items.item import Item
from utilities.constants import *
from utilities.texture_array_loader import get_array_texture
from images.ui.gui_images import STATIC_GUI_CELL_SIZE_DICT


CONS_ELEM_SIZE = STATIC_GUI_CELL_SIZE_DICT[CONSUMABLE_ITEM]
CONS_OFFSET = 17, 0
CONS_ELEM_POS_X = BOX_POS_LEFT_X + CONS_OFFSET[0]
CONS_ELEM_POS_Y = BOX_POS_Y + CONS_OFFSET[1]

CONS_TEX0 = {QUARTZ_FLASK: 5, THUNDER_STONE: 6, WARD_STONE: 7, INVISIBILITY_ELIXIR: 8}  #layers of images/ui/gui_images.py

class GuiConsumable(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        
        super().__init__(
            [0, 0, 0, 1],
            [CONS_ELEM_POS_X, CONS_ELEM_POS_Y, 9991],
            [CONS_ELEM_SIZE[0], CONS_ELEM_SIZE[1], 1],
            [0, 0],
            [1, 0, 0, 0],
            get_array_texture(CONSUMABLE_ITEM))


    def update(self):
        super().update()
        self.texture_index = [self.get_tex0(), self.get_tex1()]
        self.color[3] = self.get_alpha()


    def get_consumable(self) -> Item:
        cons_name = self.hero.selected_consumable
        if cons_name:
            return self.hero.consumables[cons_name]
        return


    def get_tex0(self):
        cons_name = self.hero.selected_consumable
        return 0 if cons_name is None else CONS_TEX0[cons_name]


    def get_tex1(self):
        consumable = self.get_consumable()
        if consumable and 0 != consumable.use_cooldown < 0.4:
            return int(consumable.use_cooldown * 10) + 1
        return 0

    
    def get_alpha(self):
        consumable = self.get_consumable()
        if consumable and consumable.use_cooldown != 0:
            return consumable.use_cooldown / consumable.use_cooldown_limit
        return 1