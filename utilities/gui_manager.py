from typing import List
from entities.characters.player import Hero
from gui.gui_abstract_element import GuiElement
from gui.gui_weapon import GuiWeapon
from gui.gui_consumable import GuiConsumable
from gui.gui_weap_cons_bg import GuiWeaponConsBox, LEFT, RIGHT


class GuiManager():
    def __init__(self, hero: Hero):
        self.hero = hero
        self.gui_static_elements: List[GuiElement] = self.gen_static_elements()
        self.gui_dynamic_elements: List[GuiElement] = []

    def update_gui(self):
        for element in self.gui_static_elements:
            element.update()

    def gen_static_elements(self):
        return [GuiWeaponConsBox(LEFT), GuiWeaponConsBox(RIGHT), 
                GuiConsumable(self.hero), GuiWeapon(self.hero)]
    