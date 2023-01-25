import utilities.t_ctrl as t_ctrl

from OpenGL.GL import glDeleteTextures
from typing import List
from entities.items.item import Item
from gui.gui_abstract_element import GuiElement
from gui.gui_player_health import PLAYER_HP_POS
from utilities.texture_loader import get_texture
from utilities.constants import *
from fonts.fonts import pickup_runic_font, PALE_ORANGE_COLOR


TEXT_OFFSET = 0, 40
TEXT_POS = 0, PLAYER_HP_POS[1] + TEXT_OFFSET[1]

class GuiMainText(GuiElement):
    def __init__(self):
        self.display_text = " "
        self.is_displayed = False
        self.is_narrator = False
        self.pickup_item_queue: List[Item] = []
        self.narrator_text_queue = []

        self.text_display_timer = 0
        self.text_display_timer_limit = 0
        
        super().__init__(
            [0, 0, 0, 1],
            [TEXT_POS[0], TEXT_POS[1], 9990],
            [0, 0, 1],
            [0, 0],
            [0, 0, 0, 0],
            None)

        self.set_text_texture()


    def update(self):
        super().update()
        if self.is_displayed:
            self.clock_tick()
        else:
            if len(self.narrator_text_queue) > 0:
                self.display_text = self.narrator_text_queue[0]
                self.is_narrator = True
                self.set_display_parameters()
            elif len(self.pickup_item_queue) > 0:
                self.set_display_text_pickup()
                self.set_display_parameters()
    

    def set_display_parameters(self):
        self.is_displayed = True
        self.set_text_texture()
        self.text_display_timer_limit = len(self.display_text) * 8


    def set_display_text_pickup(self):
        item = self.pickup_item_queue[0]
        text = "You have found " + item.NAME
        if item.is_ammo:
            text = text + f" (+{item.ammo} shots)"
        elif item.is_currency:
            if item.quantity > 1:
                text = text + f" (+{item.quantity} coins)"
            else:
                text = text + f" (+{item.quantity} coin)"

        if item.NAME in WEAPONS:
            text += "!"
        else:
            text += "."
        self.display_text = text


    def clock_tick(self):
        if self.text_display_timer >= self.text_display_timer_limit:
            self.text_display_timer = 0
            self.is_displayed = False
            self.display_text = " "
            self.set_text_texture()
            if self.is_narrator:
                del self.narrator_text_queue[0]
                self.is_narrator = False
            else:
                del self.pickup_item_queue[0]
        else:
            self.text_display_timer += t_ctrl.dt


    def set_text_texture(self):
        text_surf = pickup_runic_font.render(self.display_text,True,PALE_ORANGE_COLOR)
        text_rect = text_surf.get_rect()
        self.scale = [text_rect[2], text_rect[3], 1]
        if self.texture:
            glDeleteTextures(1, [self.texture])
        self.texture = get_texture(text_surf)


    def stop_text_display(self):
        self.text_display_timer = 0
        self.is_narrator = False
        self.is_displayed = False
        self.display_text = " "
        self.set_text_texture()