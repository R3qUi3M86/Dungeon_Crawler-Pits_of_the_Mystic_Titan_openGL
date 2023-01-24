from gui.gui_abstract_element import GuiElement
from utilities.constants import *
from utilities.texture_array_loader import get_array_texture
from images.ui.gui_images import STATIC_GUI_CELL_SIZE_DICT


LEFT = 1
RIGHT = 0
BOX_SIZE = STATIC_GUI_CELL_SIZE_DICT[WEAP_CONS_BG]
BOX_POS_LEFT_X = -screen_width//2 + (BOX_SIZE[0]//2)
BOX_POS_RIGHT_X = screen_width//2 - (BOX_SIZE[0]//2)
BOX_POS_Y = -screen_height//2 + (BOX_SIZE[1]//2)

class GuiWeaponConsBox(GuiElement):
    def __init__(self, side):
        x_pos = BOX_POS_LEFT_X if side == LEFT else BOX_POS_RIGHT_X

        super().__init__(
            [0, 0, 0, 1],
            [x_pos, BOX_POS_Y, 9990],
            [BOX_SIZE[0], BOX_SIZE[1], 1],
            [side, 0],
            [0, 0, 0, 0],
            get_array_texture(WEAP_CONS_BG))


    def update(self):
        super().update()
