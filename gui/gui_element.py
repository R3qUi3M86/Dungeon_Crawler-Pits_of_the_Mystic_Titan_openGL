import numpy as np
from utilities.constants import *

SCALE_VEC_DICT =  {PLAYER_HEALTH: 0,BOSS_HEALTH: 0, CONSUMABLE_BG: 0, CONSUMABLE_ITEM: 0, CONSUMABLE_ITEM_EFFECT: 0, WEAPON_BG: 0, WEAPON_ITEM: 0, WEAPON_ITEM_EFFECT: 0, AMMO_COUNTER_TEXT: 0, MESSAGE_TEXT: 0}
COLOR_DICT =      {PLAYER_HEALTH: 0,BOSS_HEALTH: 0, CONSUMABLE_BG: 0, CONSUMABLE_ITEM: 0, CONSUMABLE_ITEM_EFFECT: 0, WEAPON_BG: 0, WEAPON_ITEM: 0, WEAPON_ITEM_EFFECT: 0, AMMO_COUNTER_TEXT: 0, MESSAGE_TEXT: 0}
SHADER_EFF_DICT = {PLAYER_HEALTH: 0,BOSS_HEALTH: 0, CONSUMABLE_BG: 0, CONSUMABLE_ITEM: 0, CONSUMABLE_ITEM_EFFECT: 0, WEAPON_BG: 0, WEAPON_ITEM: 0, WEAPON_ITEM_EFFECT: 0, AMMO_COUNTER_TEXT: 0, MESSAGE_TEXT: 0}


class GuiElement():
    def __init__(self, name):
        self.TYPE = TYPE_UIELEM
        self.NAME = name
        self.scale_vector = [1, 1, 1, 0]
        self.color = [0,0,0,1]
        self.shader_effect = [0, 0, 0, 0]
        self.texture_index = [0, 0]
        self.texture_no = [0, 0]
        self.alpha_thresh = 0
        self.z_offset = 2980
        self.translation_vector = [0,0,0,0]
        self.model = np.array([self.translation_vector, [0,0,0,0], self.scale_vector, [0,0,0,0]], np.float32).flatten()

    def get_buffer_data(self):
        return [self.color[0], self.color[1], self.color[2], self.color[3], 
                0, 0, 
                self.z_offset,
                self.model[0],  self.model[1],  self.model[2],  self.model[3], 
                self.model[4],  self.model[5],  self.model[6],  self.model[7], 
                self.model[8],  self.model[9],  self.model[10], self.model[11],
                self.model[12], self.model[13], self.model[14], self.model[15],
                self.texture_no[0], self.texture_no[1], 
                TYPE_UIELEM, self.alpha_thresh, 
                self.shader_effect[0], self.shader_effect[1], self.shader_effect[2], self.shader_effect[3]]