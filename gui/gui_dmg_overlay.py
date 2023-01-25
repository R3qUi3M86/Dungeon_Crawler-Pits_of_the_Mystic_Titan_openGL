import utilities.t_ctrl as t_ctrl

from gui.gui_abstract_element import GuiElement
from entities.characters.player import Hero
from utilities.constants import *
from images.ui.gui_images import gui_dmg_overlay
from utilities.texture_loader import get_texture


class GuiDamageOverlay(GuiElement):
    def __init__(self, hero: Hero):
        self.hero = hero
        self.is_displayed = False
        self.damage_timer = 0
        self.damage_timer_limit = 0.5
        
        super().__init__(
            [0, 0, 0, 0],
            [0, 0, 9985],
            [screen_width, screen_height, 1],
            [0, 0],
            [0, 0, 0, 0],
            get_texture(gui_dmg_overlay))


    def update(self):
        super().update()
        if self.hero.has_taken_damage == True:
            self.set_vars()
        if self.is_displayed:
            self.clock_tick()
        if self.damage_timer >= self.damage_timer_limit:
            self.damage_timer = 0
            self.is_displayed = False


    def set_vars(self):
        self.hero.has_taken_damage = False
        self.damage_timer = 0
        self.is_displayed = True


    def clock_tick(self):
        self.damage_timer += 0.02 * t_ctrl.dt
        self.color[3] = 1-(self.damage_timer/self.damage_timer_limit)
        if self.color[3] < 0:
            self.color[3] = 0