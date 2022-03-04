from lib2to3.pgen2.token import NAME
import pygame
import random
import pyrr
import math
from images.effects.effects_images import *
from entities.shadow import Shadow
from entities.colliders.collider import Collider
from utilities.constants import *
from utilities import util
from utilities import level_painter
from utilities import entity_manager
from utilities import collision_manager
from utilities import t_ctrl
from sounds import sound_player

EFFECT_IMAGE_DISPLAY_CORRECTION = {PORTAL_EFF:18, SUMMON_EFF:0}

portal_tex_index_map = {PORTAL_EFF: 0}
effect_tex_index_map = {SUMMON_EFF: 0}
effect_anim_len = {PORTAL_EFF: sum(portal_sprite_sheet_index_map), SUMMON_EFF: 9}
effect_tex_index_start = sum(portal_sprite_sheet_index_map)

scale_matrix = pyrr.matrix44.create_from_scale(pyrr.Vector3([256, 256, 1]))

class Effect(pygame.sprite.Sprite):
    def __init__(self, tile_index, name):
        super().__init__()
        ###Constants###
        self.NAME = name
        self.TYPE = EFFECT
        self.IMAGE_DISPLAY_CORRECTION = EFFECT_IMAGE_DISPLAY_CORRECTION[self.NAME]

        ###Position variables###
        self.tile_index = tile_index
        self.map_position = self.get_map_pos()
        self.position = round(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0],2), round(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1] + self.IMAGE_DISPLAY_CORRECTION,2)

        ###Object ID###
        self.id = util.generate_entity_id()

        ###Animation###
        self.animation_index = 0

        ###Portal specific variables###
        self.portal_is_opening = True
        self.portal_is_open = False
        self.portal_is_closing = False
        self.is_portal_sec_effect = False
        self.pulse_osc_freq = 2.0
        self.portal_opening_duration = 2
        self.portal_open_duration = 5
        self.portal_closing_duration = 2
        self.portal_open_time = 0
        
        ###Graphics buffer variables###
        self.color = [0,0,0,1]
        self.texture_index = 0
        self.static_texture_no = self.get_static_texture_no()
        self.texture_no = [self.static_texture_no, 0]
        self.anim_texture_index = 0
        self.alpha_thresh = 0
        self.eff_z_offset = 0
        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1] + self.eff_z_offset
        self.translation_matrix = pyrr.matrix44.create_from_translation(pyrr.Vector3([math.floor(self.map_position[0]),math.floor(self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION),0]))
        self.model = pyrr.matrix44.multiply(scale_matrix, self.translation_matrix).flatten()

    #Updates
    def update(self):
        if self.NAME is not PORTAL_EFF:
            self.increment_animation_timer()
        else:
            self.update_portal_animation()
        self.update_texture_no()    

        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1] + self.eff_z_offset

    def update_texture_no(self):
        self.texture_no[0] = self.anim_texture_index + self.static_texture_no

    def update_portal_animation(self):
        if self.portal_is_opening:
            self.eff_z_offset = -100
            self.animation_index += ((effect_anim_len[self.NAME]-1)/(self.portal_opening_duration*60)) * t_ctrl.dt
            if self.animation_index >= (effect_anim_len[self.NAME]-1):
                self.animation_index = (effect_anim_len[self.NAME]-2)
                self.portal_is_opening = False
                self.portal_is_open = True
                self.add_portal_pulsating_effect()
            self.anim_texture_index = int(self.animation_index)
        
        elif self.portal_is_open:
            self.portal_open_time += 0.017
            if self.is_portal_sec_effect:
                self.oscilate_alpha_channel()
            if self.portal_open_time >= self.portal_open_duration:
                self.portal_is_open = False
                self.portal_is_closing = True
                if self.is_portal_sec_effect:
                    entity_manager.effect_sprite_list.remove(self)

        elif self.portal_is_closing:
            self.animation_index -= ((effect_anim_len[self.NAME]-1)/(self.portal_closing_duration*60)) * t_ctrl.dt
            if self.animation_index < 0:
                self.animation_index = 0
                entity_manager.effect_sprite_list.remove(self)
            self.anim_texture_index = int(self.animation_index)


    #Getters
    def get_map_pos(self):
        return entity_manager.level_sprites_matrix[self.tile_index[0]][self.tile_index[1]].map_position

    def get_static_texture_no(self):
        if self.NAME is not PORTAL_EFF:
            static_texture_no = effect_tex_index_start + effect_tex_index_map[self.NAME]
        else:
            static_texture_no = 0
        return static_texture_no    

    #Timers
    def increment_animation_timer(self):
        self.animation_index += 0.1 * t_ctrl.dt
        self.anim_texture_index = int(self.anim_texture_index)
        if self.animation_index >= effect_anim_len[self.NAME]:
            entity_manager.effect_sprite_list.remove(self)

    #Other
    def add_portal_pulsating_effect(self):
        sec_eff = Effect(self.tile_index, self.NAME)
        sec_eff.set_open_duration(self.portal_open_duration)
        sec_eff.eff_z_offset = -99
        sec_eff.portal_is_opening = False
        sec_eff.portal_is_open = True
        sec_eff.is_portal_sec_effect = True
        sec_eff.anim_texture_index = effect_anim_len[self.NAME]-1
        sec_eff.color[3] = 0
        entity_manager.effect_sprite_list.append(sec_eff)

    def oscilate_alpha_channel(self):
        half_cycle_time = self.pulse_osc_freq / 2
        if (self.portal_open_time % self.pulse_osc_freq) / half_cycle_time <= 1:
            self.color[3] = (self.portal_open_time % self.pulse_osc_freq) / half_cycle_time
        else:
            self.color[3] = 1 - (((self.portal_open_time % self.pulse_osc_freq) / half_cycle_time) - 1)

    def set_open_duration(self, duration):
        self.portal_open_duration = duration