import pygame
import random
import pyrr
import math
from images.items.item_images import *
from entities.shadow import Shadow
from entities.colliders.collider import Collider
from utilities.constants import *
from utilities import util
from utilities import level_painter
from utilities import entity_manager
from utilities import collision_manager
from utilities import t_ctrl
from sounds import sound_player

WEAPON_DAMAGE_DICT = {SWORD:2, EMERALD_CROSSBOW:2, NECROLIGHT:15, ETTIN_MACE:1, BISHOP_MAGIC_MISSILE:1, SPIKE_BALL_SPELL:5, WHIRLWIND_SPELL:1, RED_ORB_SPELL:8}
WEAPON_RANGE_DICT = {EMERALD_CROSSBOW:30, NECROLIGHT:30, BISHOP_MAGIC_MISSILE:20, SPIKE_BALL_SPELL:30, WHIRLWIND_SPELL:30, RED_ORB_SPELL:30}
WEAPON_CHAINFIRE_DICT = {SWORD:1, NECROLIGHT:1, ETTIN_MACE:1, BISHOP_MAGIC_MISSILE:5, EMERALD_CROSSBOW:1, SPIKE_BALL_SPELL:1, WHIRLWIND_SPELL:1, RED_ORB_SPELL:1}
WEAPON_CHAINFIRE_COOLDOWN_LIMIT_DICT = {SWORD:0, EMERALD_CROSSBOW:0, NECROLIGHT:0, ETTIN_MACE:0, BISHOP_MAGIC_MISSILE:0.15, SPIKE_BALL_SPELL:0, WHIRLWIND_SPELL:0, RED_ORB_SPELL:0}
WEAPON_ATTACK_SPEED_DICT = {SWORD:3, EMERALD_CROSSBOW:3, NECROLIGHT:8, ETTIN_MACE:6, BISHOP_MAGIC_MISSILE:3, SPIKE_BALL_SPELL:3.5, WHIRLWIND_SPELL:3.5, RED_ORB_SPELL:3.5}
WEAPON_ATTACK_COOLDOWN_DICT = {SWORD:0, EMERALD_CROSSBOW:1.2, NECROLIGHT:0.22, ETTIN_MACE:0, BISHOP_MAGIC_MISSILE:3.5, SPIKE_BALL_SPELL:3, WHIRLWIND_SPELL:4, RED_ORB_SPELL:6}
CONSUMABLE_COOLDOWN_DICT = {QUARTZ_FLASK:5}

pickable_item_tex_index_map = {QUARTZ_FLASK: 0, GOLD_COINS: 3, EMERALD_CROSSBOW: 10, NECROLIGHT: 11, EMERALD_CROSSBOW_BOLTS: 12, EMERALD_CROSSBOW_QUIVER: 13, NECRO_SMALL_AMMO: 16, NECRO_LARGE_AMMO: 18, LICH_EYE: 20}
decor_item_tex_index_map = {BANNER: 0, CORPSE1: 1, CORPSE2: 2, SCULPTURE1: 3, STALAG_L: 4, STALAG_S: 5, RUBY_PEDESTAL_EMPTY: 6, RUBY_PEDESTAL_FULL: 7, WALL_TORCH: 8, FLAME_PEDESTAL1: 16, VASE: 24}
item_anim_len = {QUARTZ_FLASK: 3, GOLD_COINS: 7, EMERALD_CROSSBOW_QUIVER: 3, NECRO_SMALL_AMMO: 2, NECRO_LARGE_AMMO: 2, WALL_TORCH: 8, FLAME_PEDESTAL1: 8, VASE: 7}
item_tex_index_start = {DECOR_ITEM: sum(pickable_item_index_map)}

scale_matrix = pyrr.matrix44.create_from_scale(pyrr.Vector3([128, 128, 1]))

class Item(pygame.sprite.Sprite):
    def __init__(self, tile_index, name):
        super().__init__()
        ###Constants###
        self.NAME = name
        self.TYPE = ITEM
        self.IMAGE_DISPLAY_CORRECTION = self.get_img_display_correction()

        ###Position variables###
        self.tile_index = tile_index
        self.prevous_tile_index = tile_index
        self.map_position = self.get_map_pos()
        self.position = round(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0],2), round(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1] + self.IMAGE_DISPLAY_CORRECTION,2)
        self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
        self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)

        ###Object ID###
        self.id = util.generate_entity_id()
        
        ###Animations###
        self.item_static_image = STATIC_IMAGE_DICT[name]
        self.item_animation_images = self.get_item_animation_images()
        self.item_destruction_images = self.get_item_destruction_images()
        self.animation_index = 0
        self.destruction_index = 0

        ###Owned sprites###
        #Colliders
        self.entity_small_square_collider  = Collider(self.map_position, self.id, SQUARE, size=SIZE_SMALL)
        self.entity_tiny_omni_collider = Collider(self.map_position, self.id, ENTITY_OMNI, size=SIZE_TINY)
        self.entity_collider_omni  = Collider(self.map_position, self.id, ENTITY_OMNI)

        #Shadow
        self.shadow_size = self.get_shadow_size()
        self.shadow = Shadow(self.position, self.map_position, self.id, self.shadow_size, self.tile_index)

        #Sprite lists
        self.entity_collider_sprites = [self.entity_small_square_collider, self.entity_tiny_omni_collider, self.entity_collider_omni]

        ###Initial sprite definition###
        self.image = self.item_static_image
        self.rect = self.image.get_rect(midbottom = (self.position))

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
        self.chainfire = self.get_chainfire()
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
        self.texture_index = 0
        self.static_texture_no = self.get_static_texture_no()
        self.texture_no = [self.static_texture_no, 0]
        self.anim_texture_index = 0
        self.alpha_thresh = 0
        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1]
        self.translation_matrix = pyrr.matrix44.create_from_translation(pyrr.Vector3([math.floor(self.map_position[0]),math.floor(self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION),0]))
        self.model = pyrr.matrix44.multiply(scale_matrix, self.translation_matrix).flatten()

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

        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1]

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
                    entity_manager.move_entity_in_all_matrices(self.id, ITEM, self.prevous_tile_index, self.tile_index)
                    self.prevous_tile_index = self.tile_index

                self.update_colliders_position()
                collision_manager.item_vs_level_collision(self)

                if self.has_collided or (abs(traveled_distance_x) >= abs(frame_travel_x) and abs(traveled_distance_y) >= abs(frame_travel_y)):
                    break

            self.has_collided = False

        self.position = round(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0],2), round(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1] + self.IMAGE_DISPLAY_CORRECTION  ,2)   
        self.rect.midbottom = self.position
        self.shadow.update_position(self.map_position)
        self.translation_matrix = pyrr.matrix44.create_from_translation(pyrr.Vector3([math.floor(self.map_position[0]),math.floor(self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION),0]))
        self.model = pyrr.matrix44.multiply(scale_matrix, self.translation_matrix).flatten()

    def update_colliders_position(self):
        for collider_sprite in self.entity_collider_sprites:
                collider_sprite.update_position(self.map_position)

    def update_texture_no(self):
        self.texture_no[0] = self.anim_texture_index + self.static_texture_no

    #Getters
    def get_map_pos(self):
        map_pos = entity_manager.level_sprites_matrix[self.tile_index[0]][self.tile_index[1]].map_position
        if self.NAME is WALL_TORCH:
            return (map_pos[0], map_pos[1] + level_painter.TILE_SIZE[Y]//2)
        return map_pos

    def get_img_display_correction(self): #FIXME - need to figure out proper image display corrections!
        if self.NAME is GOLD_COINS:
            return 3
        
        elif self.NAME is VASE:
            return 9

        elif self.NAME is WALL_TORCH:
            return -15

        elif self.NAME is FLAME_PEDESTAL1:
            return 22

        elif self.NAME is SCULPTURE1:
            return 6

        elif self.NAME is STALAG_S:
            return 2

        elif self.NAME is STALAG_L:
            return 3
        
        elif self.NAME is RUBY_PEDESTAL_FULL or self.NAME is RUBY_PEDESTAL_EMPTY:
            return 3

        elif self.NAME is CORPSE1:
            return 3

        else:
            return 0

    def get_is_pickable(self):
        if self.NAME in PICKABLES:
            return True
        return False       

    def get_is_destructible(self):
        if self.NAME in DESTRUCTIBLE_ITEMS:
            return True
        return False

    def get_item_animation_images(self):
        if self.NAME in ANIMATED_ITEMS:
            return ANIMATED_ITEM_IMAGES[self.NAME]
        elif self.NAME in [RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL]:
            return ruby_pedestal_images

    def get_item_destruction_images(self):
        if self.NAME in DESTRUCTIBLE_ITEMS:
            return DESTRUCTIBLE_ITEM_IMAGES[self.NAME]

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
            entity_manager.drop_item(self, GOLD_COINS)
            entity_manager.fix_all_dead_objects_to_pixel_accuracy()
        self.anim_texture_index = 1 + int(self.animation_index)

    def increment_item_cooldown_timer(self):
        if not self.is_ready_to_use:
            self.use_cooldown += 0.02 * t_ctrl.dt
        
        if self.use_cooldown >= self.use_cooldown_limit:
            self.is_ready_to_use = True
            self.use_cooldown = 0
            if self.is_weapon:
                self.chainfire_cooldown = self.chainfire_cooldown_limit
                self.chainfire = WEAPON_CHAINFIRE_DICT[self.NAME]

    def increment_chainfire_cooldown(self):
        self.chainfire_cooldown += 0.02 * t_ctrl.dt