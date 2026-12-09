from lib2to3.pgen2.token import NAME
import pygame
import random
import pyrr
import math
from images.effects.effects_images import *
from utilities.constants import *
from utilities import util
from utilities import entity_manager
from utilities import t_ctrl

EFFECT_IMAGE_DISPLAY_CORRECTION = {PORTAL_EFF:47, SUMMON_EFF:90, SLAM_EFF:128}  #px: the quad hangs from its bottom edge (a_offset y 0.5 of 256); slam: 256/2 puts the frame centre on the ground point

portal_tex_index_map = {PORTAL_EFF: 0}
effect_tex_index_map = {SUMMON_EFF: 0, SLAM_EFF: sum(effects_sheet_index_map)}
effect_anim_len = {PORTAL_EFF: sum(portal_sheet_index_map), SUMMON_EFF: 9, SLAM_EFF: sum(slam_sheet_index_map)}
EFFECT_ANIM_SPEED = {SLAM_EFF: 0.2}  #frames per frame at 60 fps (default 0.1): the slam ring plays in about 0.65 s
EFFECT_Z_OFFSET = {}  #per-effect depth nudge (default 1); the slam ring lies on the floor instead (instance_renderer.FLOOR_EFFECTS)
effect_tex_index_start = sum(portal_sheet_index_map)

#Light emitting effects: name -> (light_radius in px, light_intensity, light_color (r, g, b), light_height in px)
EFFECT_LIGHT_DICT = {PORTAL_EFF: (620, 1.75, (0.72, 0.4, 1.0), 70), SUMMON_EFF: (140, 0.9, (0.8, 0.4, 1.0), 40),
                     SLAM_EFF: (180, 1.2, (1.0, 0.65, 0.3), 20)}
#Lich portal light: grows with the opening, flares when the portal is fully open, then pulses in step with the
#portal's pulsating glow (plus a slight flicker) until it closes
PORTAL_OPEN_FLARE = 0.7        #extra intensity factor at the moment the portal opens, decaying over PORTAL_FLARE_TIME
PORTAL_FLARE_TIME = 1.2        #seconds (portal_open_time units)
PORTAL_PULSE_DEPTH = 0.25      #+- share of intensity following the pulsating glow
PORTAL_FLICKER = 0.06          #random +- share per frame

scale_matrix = pyrr.matrix44.create_from_scale(pyrr.Vector3([256, 256, 1]))

#Thunder stone visual (ThunderWave): a bright flash at the hero and a shockwave band that refracts the screen behind it
#(shader effect 9, instance_renderer.render_thunder_waves), expanding out to the stone's ring
THUNDER_WAVE_SECONDS = 0.55   #the band's travel from the hero to the ring's edge
THUNDER_FLASH_SECONDS = 0.28  #the white flash at the centre
THUNDER_LIGHT = (640, 3.2, (1.0, 0.95, 0.78), 70)  #radius px, peak intensity, colour, height: lights the room for a moment
THUNDER_LIGHT_SECONDS = 0.5

class ThunderWave:
    """Not an Effect (no sprite): its own list in entity_manager (thunder_waves), drawn after the world from a copy of
    the screen. A light source while it lasts (lighting.collect reads it with the effects)."""
    def __init__(self, map_pos, radius):
        self.map_position = map_pos
        self.radius = radius          #ring edge, ground px (the ellipse's rx)
        self.age = 0.0
        self.is_light_source = True
        self.light_radius, self.light_base_intensity, self.light_color, self.light_height = THUNDER_LIGHT
        self.light_intensity = self.light_base_intensity

    def update(self):
        self.age += SECONDS_PER_FRAME * t_ctrl.dt
        self.light_intensity = self.light_base_intensity * max(1 - self.age / THUNDER_LIGHT_SECONDS, 0) ** 2

    def progress(self):
        return min(self.age / THUNDER_WAVE_SECONDS, 1.0)

    def flash(self):
        return max(1 - self.age / THUNDER_FLASH_SECONDS, 0.0)

    def is_done(self):
        return self.age >= THUNDER_WAVE_SECONDS

class Effect(pygame.sprite.Sprite):
    def __init__(self, tile_index, name, map_pos=None):
        """map_pos: where it plays (default: the centre of the tile at tile_index)."""
        super().__init__()
        ###Constants###
        self.NAME = name
        self.TYPE = EFFECT
        self.IMAGE_DISPLAY_CORRECTION = EFFECT_IMAGE_DISPLAY_CORRECTION[self.NAME]

        ###Position variables###
        self.tile_index = tile_index
        self.map_position = tuple(map_pos) if map_pos is not None else self.get_map_pos()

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
        self.z_offset = EFFECT_Z_OFFSET.get(self.NAME, 1)
        self.translation_matrix = pyrr.matrix44.create_from_translation(pyrr.Vector3([math.floor(self.map_position[0]),math.floor(self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION),0]))
        self.model = pyrr.matrix44.multiply(scale_matrix, self.translation_matrix).flatten()

        ### Lights ###
        self.is_light_source = self.NAME in EFFECT_LIGHT_DICT
        if self.is_light_source:
            self.light_radius, self.light_base_intensity, self.light_color, self.light_height = EFFECT_LIGHT_DICT[self.NAME]
            self.light_intensity = 0

    #Updates
    def update(self):
        if self.NAME is not PORTAL_EFF:
            self.increment_animation_timer()
        else:
            self.update_portal_animation()
        self.update_texture_no()
        self.update_light_intensity()

    def update_light_intensity(self):
        #Portal light follows its opening/closing animation; summon light fades out as the animation plays
        if not self.is_light_source:
            return
        progress = min(max(self.animation_index / max(effect_anim_len[self.NAME]-1, 1), 0), 1)
        if self.NAME is PORTAL_EFF:
            if self.portal_is_open:
                half_cycle_time = self.pulse_osc_freq / 2
                phase = (self.portal_open_time % self.pulse_osc_freq) / half_cycle_time
                pulse = phase if phase <= 1 else 2 - phase  #same triangle wave as the pulsating glow, 0..1
                flare = PORTAL_OPEN_FLARE * max(1 - self.portal_open_time / PORTAL_FLARE_TIME, 0) ** 2
                flicker = random.uniform(-PORTAL_FLICKER, PORTAL_FLICKER)
                self.light_intensity = self.light_base_intensity * (1 + PORTAL_PULSE_DEPTH * (2 * pulse - 1) + flare + flicker)
            else:
                self.light_intensity = self.light_base_intensity * progress ** 1.5
        else:
            self.light_intensity = self.light_base_intensity * (1 - progress)

    def update_texture_no(self):
        self.texture_no[0] = self.anim_texture_index + self.static_texture_no

    def update_portal_animation(self):
        if self.portal_is_opening:
            self.z_offset = -100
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
                    entity_manager.effect_list.remove(self)

        elif self.portal_is_closing:
            self.animation_index -= ((effect_anim_len[self.NAME]-1)/(self.portal_closing_duration*60)) * t_ctrl.dt
            if self.animation_index < 0:
                self.animation_index = 0
                entity_manager.effect_list.remove(self)
            self.anim_texture_index = int(self.animation_index)


    #Getters
    def get_map_pos(self):
        return entity_manager.level_matrix[self.tile_index[0]][self.tile_index[1]].map_position

    def get_static_texture_no(self):
        if self.NAME is not PORTAL_EFF:
            static_texture_no = effect_tex_index_start + effect_tex_index_map[self.NAME]
        else:
            static_texture_no = 0
        return static_texture_no    

    #Timers
    def increment_animation_timer(self):
        self.animation_index += EFFECT_ANIM_SPEED.get(self.NAME, 0.1) * t_ctrl.dt
        self.anim_texture_index = (int)(self.animation_index)
        if self.animation_index >= effect_anim_len[self.NAME]:
            entity_manager.effect_list.remove(self)

    #Other
    def add_portal_pulsating_effect(self):
        sec_eff = Effect(self.tile_index, self.NAME)
        sec_eff.set_open_duration(self.portal_open_duration)
        sec_eff.z_offset = -99
        sec_eff.portal_is_opening = False
        sec_eff.portal_is_open = True
        sec_eff.is_portal_sec_effect = True
        sec_eff.is_light_source = False  #the pulsating copy shares the portal's light
        sec_eff.anim_texture_index = effect_anim_len[self.NAME]-1
        sec_eff.color[3] = 0
        entity_manager.effect_list.append(sec_eff)

    def oscilate_alpha_channel(self):
        half_cycle_time = self.pulse_osc_freq / 2
        if (self.portal_open_time % self.pulse_osc_freq) / half_cycle_time <= 1:
            self.color[3] = (self.portal_open_time % self.pulse_osc_freq) / half_cycle_time
        else:
            self.color[3] = 1 - (((self.portal_open_time % self.pulse_osc_freq) / half_cycle_time) - 1)

    def set_open_duration(self, duration):
        self.portal_open_duration = duration