from typing import List
from entities.characters.player import Hero
from gui.gui_abstract_element import GuiElement
from gui.gui_player_health import GuiPlayerHealth
from gui.gui_boss_health import GuiBossHealth
from gui.gui_weapon import GuiWeapon
from gui.gui_consumable import GuiConsumable
from gui.gui_weapon_counter import GuiWeaponCounter
from gui.gui_cons_counter import GuiConsumableCounter
from gui.gui_weap_cons_bg import GuiWeaponConsBox, LEFT, RIGHT
from gui.gui_main_text import GuiMainText
from gui.gui_dmg_overlay import GuiDamageOverlay


class GuiManager():
    def __init__(self, hero: Hero):
        self.hero = hero
        self.boss_hp_bar = None
        self.gui_main_text = GuiMainText()
        self.gui_static_elements: List[GuiElement] = self.gen_static_elements()


    def update_gui(self):
        for element in self.gui_static_elements:
            element.update()


    def gen_static_elements(self):
        return [GuiPlayerHealth(self.hero),
                GuiWeaponConsBox(LEFT), GuiWeaponConsBox(RIGHT),
                GuiConsumable(self.hero), GuiWeapon(self.hero),
                GuiConsumableCounter(self.hero), GuiWeaponCounter(self.hero),
                self.gui_main_text, GuiDamageOverlay(self.hero)]


    def append_pickup_items_queue(self, item):
        self.gui_main_text.pickup_item_queue.append(item)


    def set_narrator_text_queue(self, queue):
        self.gui_main_text.stop_text_display()
        self.gui_main_text.narrator_text_queue = queue


    def add_boss_healh_bar(self, boss):
        self.boss_hp_bar = GuiBossHealth(boss)
        self.gui_static_elements.append(self.boss_hp_bar)
    

    def remove_boss_healh_bar(self):
        self.gui_static_elements.remove(self.boss_hp_bar)
        self.boss_hp_bar = None