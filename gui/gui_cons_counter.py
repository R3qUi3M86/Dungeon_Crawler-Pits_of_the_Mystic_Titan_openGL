from OpenGL.GL import glDeleteTextures
from gui.gui_abstract_element import GuiElement
from gui.gui_consumable import CONS_ELEM_POS_X, CONS_ELEM_POS_Y
from entities.characters.player import Hero
from utilities.texture_loader import get_texture
from utilities.constants import *
from fonts.fonts import ammo_runic_font, PALE_WHITE_COLOR


CONS_COUNTER_OFFSET = 41, 3
CONS_COUNTER_POS_X = CONS_ELEM_POS_X - CONS_COUNTER_OFFSET[0]
CONS_COUNTER_POS_Y = CONS_ELEM_POS_Y + CONS_COUNTER_OFFSET[1]

class GuiConsumableCounter(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        self.uses = 0
        
        super().__init__(
            [0, 0, 0, 0],
            [CONS_COUNTER_POS_X, CONS_COUNTER_POS_Y, 9991],
            [0, 0, 0],
            [0, 0],
            [0, 0, 0, 0])

        self.set_fin_use_texture()    


    def update(self):
        super().update()
        if self.hero.selected_consumable:
            uses = self.hero.consumables[self.hero.selected_consumable].quantity
        else:
            uses = 0
        if uses != self.uses:
            self.uses = uses
            self.set_texture()

    
    def set_texture(self):
        if self.uses == 0:
            self.color[3] = 0
        else:
            self.color[3] = 1
            self.set_fin_use_texture()


    def set_fin_use_texture(self):
        text_surf = ammo_runic_font.render(str(self.uses),True,PALE_WHITE_COLOR)
        text_rect = text_surf.get_rect()
        self.scale = [text_rect[2], text_rect[3], 1]
        if self.texture:
            glDeleteTextures(1, [self.texture])
        self.texture = get_texture(text_surf)