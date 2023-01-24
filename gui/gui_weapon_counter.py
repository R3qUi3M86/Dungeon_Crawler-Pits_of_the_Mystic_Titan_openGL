from OpenGL.GL import glDeleteTextures
from gui.gui_abstract_element import GuiElement
from gui.gui_weapon import WEAP_ELEM_POS_X, WEAP_ELEM_POS_Y
from entities.characters.player import Hero
from images.ui.gui_images import gui_inf_sign
from utilities.texture_loader import get_texture
from utilities.constants import *
from fonts.fonts import ammo_runic_font, PALE_WHITE_COLOR


AMMO_COUNTER_OFFSET = 41, 3
AMMO_COUNTER_POS_X = WEAP_ELEM_POS_X + AMMO_COUNTER_OFFSET[0]
AMMO_COUNTER_POS_Y = WEAP_ELEM_POS_Y + AMMO_COUNTER_OFFSET[1]

class GuiWeaponCounter(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        self.ammo = -1
        self.inf_ammo_tex = get_texture(gui_inf_sign)
        
        super().__init__(
            [0, 0, 0, 1],
            [AMMO_COUNTER_POS_X, AMMO_COUNTER_POS_Y-AMMO_COUNTER_OFFSET[1], 9991],
            [46, 22, 1],
            [0, 0],
            [0, 0, 0, 0],
            self.inf_ammo_tex)


    def update(self):
        super().update()
        ammo = self.hero.ammo[self.hero.selected_weapon]
        if ammo != self.ammo:
            self.ammo = ammo
            self.set_texture()

    
    def set_texture(self):
        if self.ammo == -1:
            self.set_inf_ammo_texture()
        else:
            self.set_fin_ammo_texture()


    def set_inf_ammo_texture(self):
        self.texture = self.inf_ammo_tex
        self.scale = [46, 22, 1]
        self.translation[1] = WEAP_ELEM_POS_Y


    def set_fin_ammo_texture(self):
        text_surf = ammo_runic_font.render(str(self.ammo),True,PALE_WHITE_COLOR)
        text_rect = text_surf.get_rect()
        self.scale = [text_rect[2], text_rect[3], 1]
        self.translation[1] = AMMO_COUNTER_POS_Y
        if self.texture != self.inf_ammo_tex:
            glDeleteTextures(1, [self.texture])
        self.texture = get_texture(text_surf)