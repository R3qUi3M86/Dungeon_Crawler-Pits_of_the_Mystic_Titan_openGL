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
from gui.gui_elite_label import GuiEliteLabel
from gui import gui_debug_minimap


class GuiManager():
    def __init__(self, hero: Hero):
        self.hero = hero
        self.boss_hp_bar = None
        self.gui_main_text = GuiMainText()
        self.gui_static_elements: List[GuiElement] = self.gen_static_elements()
        self.elite_labels = {}  #monster id -> GuiEliteLabel, for elites near the hero
        self.debug_minimap = None  #made while the M debug map is on (gui_debug_minimap.enabled), freed when it is off


    def update_gui(self):
        for element in self.gui_static_elements:
            element.update()
        self.sync_elite_labels()
        self.sync_debug_minimap()


    def sync_debug_minimap(self):
        if gui_debug_minimap.enabled:
            if self.debug_minimap is None:
                self.debug_minimap = gui_debug_minimap.GuiDebugMinimap(self.hero)
            self.debug_minimap.update()
        elif self.debug_minimap is not None:
            self.debug_minimap.delete()
            self.debug_minimap = None


    def get_debug_elements(self):
        return [self.debug_minimap] if self.debug_minimap is not None and self.debug_minimap.texture is not None else []


    def sync_elite_labels(self):
        """One label per living elite near the hero (entity_manager.near_characters); labels of elites that left it or died are freed."""
        import utilities.entity_manager as entity_manager  #late: entity_manager imports this module's users
        present = {}
        for character in entity_manager.near_characters:
            if getattr(character, "elite", None) is not None and not character.is_dead and not character.is_overkilled:
                present[character.id] = character
        for monster_id in [monster_id for monster_id in self.elite_labels if monster_id not in present]:
            self.elite_labels.pop(monster_id).delete()
        for monster_id, monster in present.items():
            if monster_id not in self.elite_labels:
                self.elite_labels[monster_id] = GuiEliteLabel(monster, self.hero)
            self.elite_labels[monster_id].update()


    def get_elite_labels(self):
        return list(self.elite_labels.values())


    def release_textures(self):
        """Free every label's textures and the debug map's (a new floor or run replaces this manager)."""
        for label in self.elite_labels.values():
            label.delete()
        self.elite_labels = {}
        if self.debug_minimap is not None:
            self.debug_minimap.delete()
            self.debug_minimap = None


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