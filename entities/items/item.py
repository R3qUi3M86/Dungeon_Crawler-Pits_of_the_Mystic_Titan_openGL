import pygame
import random
import pyrr
import math
import numpy as np
from images.items.item_images import *
from entities.colliders.collider import Collider
from utilities.constants import *
from utilities import util
from utilities import level_painter
from utilities import entity_manager
from utilities import collision_manager
from utilities import t_ctrl
from utilities.lighting import GROUND_SQUASH
from sounds import sound_player

ITEM_DISPLAY_CORRECTION = {QUARTZ_FLASK: 54, GOLD_COINS: 54, SWORD: 0, EMERALD_CROSSBOW: 41, NECROLIGHT: 41, ETTIN_MACE: 0, BISHOP_MAGIC_MISSILE: 0, SPIKE_BALL_SPELL: 0, WHIRLWIND_SPELL: 0, RED_ORB_SPELL: 0, EMERALD_CROSSBOW_BOLTS: 50, EMERALD_CROSSBOW_QUIVER: 50, NECRO_SMALL_AMMO: 50, NECRO_LARGE_AMMO: 50, LICH_EYE: 51, VASE: 44, WALL_TORCH: 15, FLAME_PEDESTAL1: 24, SCULPTURE1: 1, STALAG_S: 0, STALAG_L: 1, RUBY_PEDESTAL_FULL: 1, RUBY_PEDESTAL_EMPTY: 1, CORPSE1: 0, CORPSE2: 0, BANNER: 0,
                          THUNDER_STONE: 52, WARD_STONE: 52, INVISIBILITY_ELIXIR: 52}  #floor-size HUD icons (elite drops), 24 px centred in the 128 px layer
WEAPON_DAMAGE_DICT = {SWORD:2, EMERALD_CROSSBOW:2, NECROLIGHT:15, ETTIN_MACE:1, BISHOP_MAGIC_MISSILE:1, SPIKE_BALL_SPELL:5, WHIRLWIND_SPELL:1, RED_ORB_SPELL:8}
WEAPON_RANGE_DICT = {EMERALD_CROSSBOW:30, NECROLIGHT:30, BISHOP_MAGIC_MISSILE:20, SPIKE_BALL_SPELL:30, WHIRLWIND_SPELL:30, RED_ORB_SPELL:30}
WEAPON_CHAINFIRE_DICT = {SWORD:1, NECROLIGHT:1, ETTIN_MACE:1, BISHOP_MAGIC_MISSILE:5, EMERALD_CROSSBOW:1, SPIKE_BALL_SPELL:1, WHIRLWIND_SPELL:1, RED_ORB_SPELL:1}
WEAPON_CHAINFIRE_COOLDOWN_LIMIT_DICT = {SWORD:0, EMERALD_CROSSBOW:0, NECROLIGHT:0, ETTIN_MACE:0, BISHOP_MAGIC_MISSILE:0.13, SPIKE_BALL_SPELL:0, WHIRLWIND_SPELL:0, RED_ORB_SPELL:0}
WEAPON_ATTACK_SPEED_DICT = {SWORD:3, EMERALD_CROSSBOW:6, NECROLIGHT:6, ETTIN_MACE:9, BISHOP_MAGIC_MISSILE:4, SPIKE_BALL_SPELL:3.5, WHIRLWIND_SPELL:3.5, RED_ORB_SPELL:3.5}
WEAPON_ATTACK_COOLDOWN_DICT = {SWORD:0, EMERALD_CROSSBOW:0.2, NECROLIGHT:0.29, ETTIN_MACE:0.4, BISHOP_MAGIC_MISSILE:3.5, SPIKE_BALL_SPELL:3, WHIRLWIND_SPELL:4, RED_ORB_SPELL:6}
CONSUMABLE_COOLDOWN_DICT = {QUARTZ_FLASK:5, THUNDER_STONE:1, WARD_STONE:1, INVISIBILITY_ELIXIR:1}

CONSUMABLE_PICKUP_TEX_START = sum(pickable_item_index_map) + sum(decor_item_index_map)  #texture_array_loader: after the decor
pickable_item_tex_index_map = {QUARTZ_FLASK: 0, GOLD_COINS: 3, EMERALD_CROSSBOW: 10, NECROLIGHT: 11, EMERALD_CROSSBOW_BOLTS: 12, EMERALD_CROSSBOW_QUIVER: 13, NECRO_SMALL_AMMO: 16, NECRO_LARGE_AMMO: 18, LICH_EYE: 20,
                               THUNDER_STONE: CONSUMABLE_PICKUP_TEX_START, WARD_STONE: CONSUMABLE_PICKUP_TEX_START + 1, INVISIBILITY_ELIXIR: CONSUMABLE_PICKUP_TEX_START + 2}
decor_item_tex_index_map = {BANNER: 0, CORPSE1: 1, CORPSE2: 2, SCULPTURE1: 3, STALAG_L: 4, STALAG_S: 5, RUBY_PEDESTAL_EMPTY: 6, RUBY_PEDESTAL_FULL: 7, WALL_TORCH: 8, FLAME_PEDESTAL1: 16, VASE: 24}
item_anim_len = {QUARTZ_FLASK: 3, GOLD_COINS: 7, EMERALD_CROSSBOW_QUIVER: 3, NECRO_SMALL_AMMO: 2, NECRO_LARGE_AMMO: 2, WALL_TORCH: 8, FLAME_PEDESTAL1: 8, VASE: 7}
item_tex_index_start = {DECOR_ITEM: sum(pickable_item_index_map)}
#Light emitting items: name -> (light_radius in px, light_intensity, light_color (r, g, b), light_height in px above the item's ground point).
#Items not listed emit no light. Values are starting points tuned by eye.
ITEM_LIGHT_DICT = {WALL_TORCH: (275, 1.15, (1.0, 0.72, 0.42), 60), FLAME_PEDESTAL1: (275, 1.15, (1.0, 0.62, 0.32), 65),
                   NECROLIGHT: (70, 0.9, (1.0, 0.35, 0.3), 12), NECRO_SMALL_AMMO: (60, 0.9, (1.0, 0.35, 0.3), 10), NECRO_LARGE_AMMO: (70, 0.9, (1.0, 0.35, 0.3), 10),
                   EMERALD_CROSSBOW: (70, 0.9, (0.45, 1.0, 0.5), 12), EMERALD_CROSSBOW_BOLTS: (60, 0.9, (0.45, 1.0, 0.5), 10), EMERALD_CROSSBOW_QUIVER: (70, 0.9, (0.45, 1.0, 0.5), 10),
                   LICH_EYE: (70, 0.9, (1.0, 0.3, 0.25), 10), RUBY_PEDESTAL_FULL: (130, 0.95, (1.0, 0.25, 0.3), 40), QUARTZ_FLASK: (60, 0.9, (0.75, 0.45, 1.0), 10),
                   THUNDER_STONE: (90, 0.6, (1.0, 0.9, 0.35), 8), WARD_STONE: (90, 0.6, (0.4, 0.95, 1.0), 8), INVISIBILITY_ELIXIR: (90, 0.6, (1.0, 1.0, 1.0), 8)}
#Light-emitting items that still cast a shadow oval: solid objects holding their light source on top
ITEM_SHADOW_DESPITE_LIGHT = [FLAME_PEDESTAL1, RUBY_PEDESTAL_FULL]
#Shadow centre offset (px, up) from the ground point, tuned by eye so the oval sits under each sprite's base. Unlisted = 0.
ITEM_SHADOW_OFFSET_Y = {FLAME_PEDESTAL1: 0, GOLD_COINS: 5, SCULPTURE1: 1, VASE: 2, CORPSE1: 2, STALAG_S: 2, STALAG_L: 2,
                        RUBY_PEDESTAL_FULL: 2, RUBY_PEDESTAL_EMPTY: 2, NECROLIGHT: 2, EMERALD_CROSSBOW: 2}
#Smashed vases slide away from the hit: an attack's knockback distance (LIGHT/HEAVY_KNOCKBACK_PX) x this, in ground px
VASE_KNOCKBACK_MULT = 1.5
ITEM_SPEED_BLEED = 0.05  #px per frame per frame: bleed_off_speed's deceleration (a slide of d px starts at sqrt(2 * bleed * d))
TORCH_FLICKER = (0.88, 1.05)  #random light intensity factor range, re-rolled on every flame frame change

scale_vector = [128, 128, 1, 1]

class Item(pygame.sprite.Sprite):
    def __init__(self, tile_index, name):
        super().__init__()
        ###Constants###
        self.NAME = name
        self.TYPE = ITEM
        self.IMAGE_DISPLAY_CORRECTION = ITEM_DISPLAY_CORRECTION[self.NAME]

        ###Position variables###
        self.tile_index = tile_index
        self.prevous_tile_index = tile_index
        self.map_position = self.get_map_pos()
        self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
        self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)

        ###Object ID###
        self.id = util.generate_entity_id()
        
        ###Animations###
        self.animation_index = 0
        self.destruction_index = 0

        ###Owned sprites###
        #Colliders
        self.entity_small_square_collider  = Collider(self.map_position, self.id, SQUARE, size=SIZE_SMALL)
        self.entity_tiny_omni_collider = Collider(self.map_position, self.id, ENTITY_OMNI, size=SIZE_TINY)
        self.entity_collider_omni  = Collider(self.map_position, self.id, ENTITY_OMNI)

        #Shadow
        self.shadow_size = self.get_shadow_size()

        #Sprite lists
        self.entity_collider_sprites = [self.entity_small_square_collider, self.entity_tiny_omni_collider, self.entity_collider_omni]

        #####General variables#####
        ###Status flags###
        self.is_picked = False
        self.is_animated = self.get_is_animated()
        self.is_decor = self.get_is_decor()
        self.is_weapon = self.get_is_weapon()
        self.is_ammo = self.get_is_ammo()
        self.is_currency = self.get_is_currency()
        self.is_consumable = self.get_is_consumable()
        self.is_pickable = self.get_is_pickable()
        self.is_destructible = self.get_is_destructible()
        self.is_falling_apart = False
        self.is_destroyed = False
        self.can_collide = self.get_can_collide()
        self.has_collided = False

        ###Item properties###
        #General
        self.damage = self.get_weapon_damage()
        self.base_chainfire = self.get_chainfire()  #shots per attack, restored on every cooldown (an elite affix may raise it)
        self.chainfire = self.base_chainfire
        self.chainfire_cooldown_limit = self.get_chainfire_cooldown()
        self.chainfire_cooldown = self.chainfire_cooldown_limit
        self.size = self.get_item_size()
        self.speed = 0,0

        self.ammo_type = self.get_ammo_type()
        self.ammo = self.get_ammo()
        self.attack_type = self.get_attack_type()
        self.attack_speed = self.get_attack_speed()
        self.range = self.get_weapon_range()
        self.is_ready_to_use = True
        self.use_cooldown = 0
        self.use_cooldown_limit = self.get_use_cooldown_limit()
        self.quantity = self.get_quantity()

        ###Graphics buffer variables###
        self.color = [0,0,0,1]
        self.texture_index = self.get_static_texture_no()
        self.static_texture_no = self.get_static_texture_no()
        self.texture_no = [self.static_texture_no, 0]
        self.anim_texture_index = 0
        self.alpha_thresh = 0
        self.translation_vector = [self.map_position[0],self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION,0,1]
        self.model = np.array([self.translation_vector, [0,0,0,0], scale_vector, [0,0,0,0]], np.float32).flatten()
        self.z_offset = 2

        ### Lights ###
        self.is_light_source = self.NAME in ITEM_LIGHT_DICT
        if self.is_light_source:
            self.light_radius, self.light_base_intensity, self.light_color, self.light_height = ITEM_LIGHT_DICT[self.NAME]
            self.light_intensity = self.light_base_intensity

        ### Shadows ###
        #self.shadow_size is set above (get_shadow_size)
        #Ovals are shadows only: light-emitting items cast none, except solid holders of a light (pedestals)
        self.casts_shadow = not self.is_light_source or self.NAME in ITEM_SHADOW_DESPITE_LIGHT
        self.shadow_offset_y = ITEM_SHADOW_OFFSET_Y.get(self.NAME, 0)

    #Updates
    def update(self):
        if self.is_picked:
            entity_manager.give_item_to_player(self)
            entity_manager.remove_item_from_the_map(self)
            sound_player.play_item_picked_sound(self)
        
        if self.is_animated:
            self.increment_animation_timer()
            self.update_texture_no()

        if self.is_falling_apart:
            self.update_position(self.speed)
            self.bleed_off_speed()
            self.increment_destruction_animation_timer()
            self.update_texture_no()

    def update_position(self, vector=None):
        if vector:
            traveled_distance_x = 0
            traveled_distance_y = 0
            frame_travel_x = vector[0] * t_ctrl.dt
            frame_travel_y = vector[1] * t_ctrl.dt
            x_travel = vector[0]
            y_travel = vector[1]

            if abs(x_travel) > 6 and abs(x_travel) > abs(y_travel):
                proportion = y_travel/x_travel
                if x_travel > 0:
                    x_travel = 6
                else:
                    x_travel = -6
                y_travel = x_travel * proportion
        
            elif abs(y_travel) > 3 and abs(y_travel) > abs(x_travel):
                proportion = x_travel/y_travel
                if y_travel > 0:
                    y_travel = 3
                else:
                    y_travel = -3
                x_travel = y_travel * proportion

            while 1:
                if abs(frame_travel_x) - abs(traveled_distance_x) <= abs(x_travel):
                    x_travel = frame_travel_x - traveled_distance_x
                if abs(frame_travel_y) - abs(traveled_distance_y) <= abs(y_travel):
                    y_travel = frame_travel_y - traveled_distance_y

                traveled_distance_x += x_travel
                traveled_distance_y += y_travel

                self.map_position = round(self.map_position[0]+x_travel,2), round(self.map_position[1]+y_travel,2)
                self.tile_index = util.get_tile_index(self.map_position)
            
                if self.tile_index != self.prevous_tile_index:
                    self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
                    self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)
                    entity_manager.move_entity_in_all_matrices(self, self.prevous_tile_index, self.tile_index)
                    self.prevous_tile_index = self.tile_index

                self.update_colliders_position()
                collision_manager.item_vs_level_collision(self)

                if self.has_collided or (abs(traveled_distance_x) >= abs(frame_travel_x) and abs(traveled_distance_y) >= abs(frame_travel_y)):
                    break

            self.has_collided = False

            self.translation_vector = [self.map_position[0],self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION,0,1]
            self.model = np.array([self.translation_vector, [0,0,0,0], scale_vector, [0,0,0,0]], np.float32).flatten()

    def update_colliders_position(self):
        for collider_sprite in self.entity_collider_sprites:
            collider_sprite.update_position(self.map_position)

    def update_texture_no(self):
        self.texture_no[0] = self.anim_texture_index + self.static_texture_no

    #Getters
    def get_map_pos(self):
        map_pos = entity_manager.level_matrix[self.tile_index[0]][self.tile_index[1]].map_position
        if self.NAME is WALL_TORCH:
            return (map_pos[0], map_pos[1] + level_painter.TILE_SIZE[Y]//2)
        return map_pos

    def get_is_pickable(self):
        if self.NAME in PICKABLES:
            return True
        return False       

    def get_is_destructible(self):
        if self.NAME in DESTRUCTIBLE_ITEMS:
            return True
        return False

    def get_shadow_size(self):
        if self.NAME in [FLAME_PEDESTAL1, SCULPTURE1, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, STALAG_L, CORPSE2, BANNER, CORPSE1]:
            return SIZE_SMALL

        else:
            return SIZE_TINY

    def get_is_animated(self):
        if self.NAME in ANIMATED_ITEMS:
            return True
        return False

    def get_is_weapon(self):
        if self.NAME in WEAPONS:
            return True
        return False

    def get_is_decor(self):
        if self.NAME in DECORATIONS:
            return True
        return False

    def get_is_ammo(self):
        if self.NAME in AMMOTYPES:
            return True
        return False

    def get_is_consumable(self):
        if self.NAME in CONSUMABLES:
            return True
        return False

    def get_is_currency(self):
        if self.NAME in CURRENCIES:
            return True
        return False

    def get_ammo(self):
        if self.is_weapon:
            if self.NAME is not SWORD:
                return 3
            else:
                return -1

        elif self.is_ammo:
            if self.NAME is EMERALD_CROSSBOW_BOLTS or self.NAME is NECRO_SMALL_AMMO:
                return 5
            elif self.NAME is EMERALD_CROSSBOW_QUIVER or self.NAME is NECRO_LARGE_AMMO:
                return 10
        else:
            return 0

    def get_ammo_type(self):
        if self.is_ammo:
            if self.NAME in CROSSBOW_AMMO:
                return EMERALD_CROSSBOW
            elif self.NAME in NECROLIGHT_AMMO:
                return NECROLIGHT
    
    def get_attack_type(self):
        if self.is_weapon:
            if self.NAME in RANGED_WEAPONS:
                return RANGED
            else:
                return MELEE

    def get_item_size(self):
        if self.is_pickable or self.is_weapon:
            return 15, 8
        elif self.NAME in [VASE, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, STALAG_L]:
            return 18, 10

        elif self.NAME in [SCULPTURE1, FLAME_PEDESTAL1]:
            return 20, 11

        elif self.NAME in [CORPSE2, BANNER, STALAG_S]:
            return 8,4

    def get_can_collide(self):
        if self.is_pickable:
            return True
        elif self.NAME in [VASE, FLAME_PEDESTAL1, SCULPTURE1, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, STALAG_S,STALAG_L]:
            return True
        return False

    def get_attack_speed(self):
        if self.is_weapon:
            return WEAPON_ATTACK_SPEED_DICT[self.NAME]

    def get_weapon_damage(self):
        if self.is_weapon:
            return WEAPON_DAMAGE_DICT[self.NAME]

    def get_weapon_range(self):
        if self.is_weapon and self.attack_type is RANGED:
            return WEAPON_RANGE_DICT[self.NAME]

    def get_chainfire(self):
        if self.is_weapon:
            return WEAPON_CHAINFIRE_DICT[self.NAME]

    def get_chainfire_cooldown(self):
        if self.is_weapon:
            return WEAPON_CHAINFIRE_COOLDOWN_LIMIT_DICT[self.NAME]

    def get_use_cooldown_limit(self):
        if self.is_weapon:
            return WEAPON_ATTACK_COOLDOWN_DICT[self.NAME]

        elif self.is_consumable:
            return CONSUMABLE_COOLDOWN_DICT[self.NAME]

    def get_quantity(self):
        if self.is_consumable:
            return 1
        elif self.is_currency:
            return random.choice(range(1,26))

    def get_static_texture_no(self):
        if self.is_decor:
            static_texture_no = item_tex_index_start[DECOR_ITEM] + decor_item_tex_index_map[self.NAME]
        elif self.is_pickable:
            static_texture_no = pickable_item_tex_index_map[self.NAME]
        else:
            static_texture_no = 0
        return static_texture_no

    #Item destruction
    def destroy_item(self):
        sound_player.play_vase_break_sound()
        self.is_falling_apart = True
        entity_manager.drop_item(self, GOLD_COINS)  #at once: waiting for the animation to end only slowed the player down

    def smash(self, direction, distance):
        """An attack, projectile or knocked-back body hits a breakable item: it breaks and slides along the map-space
        direction (any length) for about `distance` ground px x VASE_KNOCKBACK_MULT. Already breaking items are left alone."""
        if not self.is_destructible or self.is_falling_apart or self.is_destroyed:
            return
        self.destroy_item()
        ground_x = direction[0]
        ground_y = direction[1] / GROUND_SQUASH
        length = math.hypot(ground_x, ground_y)
        if length == 0:
            return
        initial_speed = math.sqrt(2 * ITEM_SPEED_BLEED * distance * VASE_KNOCKBACK_MULT)
        self.speed = ground_x / length * initial_speed, ground_y / length * initial_speed * GROUND_SQUASH

    def bleed_off_speed(self):
        x_speed = self.speed[0]
        y_speed = self.speed[1]
        if x_speed > 0:
            x_speed -= 0.05 * t_ctrl.dt
            if x_speed < 0:
                x_speed = 0
        else:
            x_speed += 0.05 * t_ctrl.dt
            if x_speed > 0:
                x_speed = 0
        
        if y_speed > 0:
            y_speed -= 0.05 * t_ctrl.dt
            if y_speed < 0:
                y_speed = 0
        else:
            y_speed += 0.05 * t_ctrl.dt
            if y_speed > 0:
                y_speed = 0
        
        self.speed = x_speed, y_speed

    #Timers
    def increment_animation_timer(self):
        self.animation_index += 0.1 * t_ctrl.dt
        if self.animation_index >= item_anim_len[self.NAME]:
            self.animation_index = 0
            self.anim_texture_index = 0
        
        if self.NAME is WALL_TORCH or self.NAME is FLAME_PEDESTAL1:
            if self.animation_index >= 1:
                self.animation_index = 0
                self.anim_texture_index = random.choice(range(item_anim_len[self.NAME]))
                self.light_intensity = self.light_base_intensity * random.uniform(*TORCH_FLICKER)
        
        elif self.NAME is GOLD_COINS:
            if self.animation_index >= 5:
                spark_decision = random.choice(range(3))
                spark_choice = None
                if spark_decision > 1:
                    spark_choice = random.choice(range(1,7))
                    self.animation_index = 4.3
                else:
                    spark_choice = 0
                    self.animation_index = 0
                self.anim_texture_index = spark_choice
        else:
            self.anim_texture_index = int(self.animation_index)

    def increment_destruction_animation_timer(self):
        self.animation_index += 0.2 * t_ctrl.dt
        if self.animation_index >= item_anim_len[self.NAME]:
            self.animation_index = item_anim_len[self.NAME]-1
            self.is_destroyed = True
            self.is_falling_apart = False
            entity_manager.fix_all_dead_objects_to_pixel_accuracy()
        self.anim_texture_index = 1 + int(self.animation_index)

    def increment_item_cooldown_timer(self):
        if not self.is_ready_to_use:
            self.use_cooldown += 0.01667 * t_ctrl.dt
        
        if self.use_cooldown >= self.use_cooldown_limit:
            self.is_ready_to_use = True
            self.use_cooldown = 0
            if self.is_weapon:
                self.chainfire_cooldown = self.chainfire_cooldown_limit
                self.chainfire = self.base_chainfire

    def make_ready(self):
        """Skip the remaining cooldown (weapon-swap follow-up): ready, with a full chainfire."""
        self.is_ready_to_use = True
        self.use_cooldown = 0
        if self.is_weapon:
            self.chainfire_cooldown = self.chainfire_cooldown_limit
            self.chainfire = self.base_chainfire

    def increment_chainfire_cooldown(self):
        self.chainfire_cooldown += 0.01667 * t_ctrl.dt