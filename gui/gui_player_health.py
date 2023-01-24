from gui.gui_abstract_element import GuiElement
from entities.characters.player import Hero
from utilities.constants import *
from utilities.texture_array_loader import get_array_texture
from images.ui.gui_images import STATIC_GUI_CELL_SIZE_DICT


PLAYER_HP_SIZE = STATIC_GUI_CELL_SIZE_DICT[PLAYER_HEALTH]
PLAYER_HP_POS = 0, -screen_height//2+30
HP_BAR_SIZE = 634

class GuiPlayerHealth(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        
        super().__init__(
            [0, 0, 0, 1],
            [PLAYER_HP_POS[0], PLAYER_HP_POS[1], 9990],
            [PLAYER_HP_SIZE[0], PLAYER_HP_SIZE[1], 1],
            [0, 1],
            [2, 0, 0, HP_BAR_SIZE],
            get_array_texture(PLAYER_HEALTH))


    def update(self):
        super().update()
        self.shader_effect[1] = self.hero.health
        self.shader_effect[2] = self.hero.maxhealth
