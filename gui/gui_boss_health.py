from gui.gui_abstract_element import GuiElement
from entities.characters.monster import Monster
from utilities.constants import *
from utilities.texture_array_loader import get_array_texture
from images.ui.gui_images import STATIC_GUI_CELL_SIZE_DICT


BOSS_HP_SIZE = STATIC_GUI_CELL_SIZE_DICT[BOSS_HEALTH]
BOSS_HP_POS = 0, screen_height//2-35
HP_BAR_SIZE = 667

class GuiBossHealth(GuiElement):
    def __init__(self, boss: Monster):
        self.boss = boss
        
        super().__init__( 
            [0, 0, 0, 1],
            [BOSS_HP_POS[0], BOSS_HP_POS[1], 9990],
            [BOSS_HP_SIZE[0], BOSS_HP_SIZE[1], 1],
            [0, 1],
            [2, 0, 0, HP_BAR_SIZE],
            get_array_texture(BOSS_HEALTH))


    def update(self):
        super().update()
        self.shader_effect[1] = self.boss.health
        self.shader_effect[2] = self.boss.maxhealth
