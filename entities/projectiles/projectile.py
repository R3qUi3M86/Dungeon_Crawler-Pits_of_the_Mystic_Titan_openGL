import random
import pygame
import math
import numpy as np
from images.projectiles.projectile_images import *
from entities.colliders.collider import Collider
from utilities.constants import *
from utilities import util
from utilities import level_painter
from utilities import collision_manager
from utilities.level_painter import TILE_SIZE
from utilities import entity_manager
from utilities import combat_manager
from utilities import t_ctrl
from sounds import sound_player

#Alt-attack projectiles reuse another projectile's art and sounds: name -> asset name
PROJECTILE_ASSET_DICT = {PIERCING_BOLT: CROSSBOW_BOLT}
PROJECTILE_SCALE_DICT = {PIERCING_BOLT: 1.6}  #sprite scale relative to its asset
PROJECTILE_PIERCE_DICT = {PIERCING_BOLT: True}  #flies through monsters, hitting each once; walls and items stop it
PROJECTILE_HEAVY_DICT = {NECRO_BALL: True, PIERCING_BOLT: True}
PROJECTILE_SPEED_DICT = {CROSSBOW_BOLT:13, PIERCING_BOLT:26, NECRO_BALL:8, MAGIC_MISSILE:6, SPIKE_BALL:8, SPIKE_SHARD:13, WHIRLWIND:4, RED_ORB:5}
PROJECTILE_SIZE_DICT = {CROSSBOW_BOLT:(15, 8), PIERCING_BOLT:(24, 13), NECRO_BALL:(20, 11), MAGIC_MISSILE:(13, 7), SPIKE_BALL:(15, 8), SPIKE_SHARD:(9, 5), WHIRLWIND:(60, 34), RED_ORB:(20, 11)}
PROJECTILE_TRAVEL_IMG_DICT = {CROSSBOW_BOLT:emerald_crossbow_bolt_shot, NECRO_BALL:necrolight_ball_shot, MAGIC_MISSILE:bishop_magic_missile_shot, SPIKE_BALL:spike_ball, SPIKE_SHARD:spike_shard, WHIRLWIND:whirlwind, RED_ORB:red_orb}
PROJECTILE_DESTRUCT_IMG_DICT = {CROSSBOW_BOLT:emerald_crossbow_bolt_destruct, NECRO_BALL:necrolight_ball_destruct, MAGIC_MISSILE:bishop_magic_missile_destruct, SPIKE_BALL:spike_ball_destruct, SPIKE_SHARD:spike_shard_destruct, WHIRLWIND:whirlwind_destruct, RED_ORB:red_orb_destruct}
PROJECTILE_GLOW_DICT = {CROSSBOW_BOLT:GREEN_GLOW, NECRO_BALL:RED_GLOW, MAGIC_MISSILE:GREEN_GLOW, SPIKE_BALL:BLUE_GLOW, SPIKE_SHARD:BLUE_GLOW, WHIRLWIND:None, RED_ORB:RED_GLOW}
#Light emitting projectiles: name -> (light_radius in px, light_intensity, light_color (r, g, b)); colours follow PROJECTILE_GLOW_DICT
PROJECTILE_LIGHT_DICT = {CROSSBOW_BOLT: (80, 0.8, (0.45, 1.0, 0.5)), PIERCING_BOLT: (130, 1.1, (0.45, 1.0, 0.5)), NECRO_BALL: (110, 0.95, (1.0, 0.35, 0.3)), MAGIC_MISSILE: (100, 0.9, (0.45, 1.0, 0.5)), RED_ORB: (140, 1.0, (1.0, 0.3, 0.25)),
                         SPIKE_BALL: (180, 1.2, (0.35, 0.55, 1.0)), SPIKE_SHARD: (70, 0.8, (0.35, 0.55, 1.0))}
#Impact flash while the projectile disintegrates: name -> (light_radius in px, peak intensity); colour as in flight.
#The flash peaks at IMPACT_FLASH_PEAK of the disintegration animation, then fades out
PROJECTILE_IMPACT_LIGHT_DICT = {RED_ORB: (420, 1.7), NECRO_BALL: (380, 1.6), MAGIC_MISSILE: (220, 1.2), SPIKE_SHARD: (200, 1.15),
                                CROSSBOW_BOLT: (120, 0.95), PIERCING_BOLT: (200, 1.25)}
IMPACT_FLASH_PEAK = 0.15
PROJECTILE_SHADOW_SIZE_DICT = {CROSSBOW_BOLT:SIZE_SMALL, PIERCING_BOLT:SIZE_SMALL, NECRO_BALL:SIZE_MEDIUM, MAGIC_MISSILE:SIZE_MEDIUM, SPIKE_BALL:SIZE_MEDIUM, SPIKE_SHARD:SIZE_TINY, WHIRLWIND:SIZE_TINY, RED_ORB:SIZE_LARGE}

class Projectile(pygame.sprite.Sprite):
    def __init__(self, tile_index, map_pos, damage, angle, name, launched_by):
        super().__init__()
        ###Constants###
        self.IMAGE_DISPLAY_CORRECTION = 28-64
        self.NAME = name
        self.ASSET_NAME = PROJECTILE_ASSET_DICT.get(name, name)  #textures and sounds
        self.TYPE = PROJECTILE

        ###Position variables###
        self.launched_by = launched_by
        self.tile_index = tile_index
        self.prevous_tile_index = tile_index
        self.map_position = map_pos
        self.prev_map_pos = map_pos
        self.position = round(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0],2), round(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1],2)
        self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
        self.direct_proximity_wall_like_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, WALL_LIKE)
        self.direct_proximity_characters = self.get_direct_proximity_characters_list()
        self.direct_proximity_coolidable_items = self.get_direct_proximity_colidable_items()

        ###Object ID###
        self.id = util.generate_entity_id()
        
        ###Animations###
        #Projectile image assets
        self.projectile_travel_images = PROJECTILE_TRAVEL_IMG_DICT[self.ASSET_NAME]
        self.projectile_travel_index = 0

        #Destruction assets
        self.projectile_destuction_images = PROJECTILE_DESTRUCT_IMG_DICT[self.ASSET_NAME]
        self.projectile_destruction_index = 0

        ###Owned sprites###
        #Colliders
        self.projectile_collider = Collider(self.map_position, self.id, PROJECTILE)

        #####General variables#####
        ###Status flags###
        self.has_impacted = False
        self.is_disintegrating = False
        self.is_destroyed = False

        ### Graphics buffer variables###
        self.color = [0,0,0,1]
        self.shader_effect = [0, 0, 0, 0]
        self.tex_index_start = self.get_projectile_tex_index_start()
        self.texture_no = [self.tex_index_start, 0]
        self.anim_texture_index = 0
        self.alpha_thresh = 0
        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1]
        self.translation_vector = [0,0,0,0]
        self.rotation_vector = [0,0,0,0]
        self.sprite_scale = PROJECTILE_SCALE_DICT.get(self.NAME, 1)
        self.scale_vector = [128 * self.sprite_scale, 128 * self.sprite_scale, 1, 0]
        self.model = np.array([self.translation_vector, self.rotation_vector, self.scale_vector, [0,0,0,0]], np.float32).flatten()

        ### Lights ###
        self.is_light_source = self.NAME in PROJECTILE_LIGHT_DICT
        if self.is_light_source:
            self.light_radius, self.light_intensity, self.light_color = PROJECTILE_LIGHT_DICT[self.NAME]
            self.light_height = -self.IMAGE_DISPLAY_CORRECTION  #flight height: lights the floor beneath the projectile

        ###Projectile properties###
        #General
        self.angle = angle
        self.damage = damage
        self.damage_ticks = self.get_damage_ticks()
        self.tick_cooldown = 0
        self.tick_cooldown_limit = self.get_tick_cooldown_limit()
        self.speed = PROJECTILE_SPEED_DICT[self.NAME]
        self.size = PROJECTILE_SIZE_DICT[self.NAME]
        self.is_heavy = PROJECTILE_HEAVY_DICT.get(self.NAME, False)  #heavy hits launch monsters (knockback physics)
        self.direct_hit_target = None  #the character it hit directly: its splash (area damage) skips it
        self.pierces = PROJECTILE_PIERCE_DICT.get(self.NAME, False)
        self.pierced = set()  #monsters a piercing projectile already hit (collision runs from several call sites)
        
        self.travel_speed = util.get_travel_speed(self.angle, self.speed)
        self.set_image()
        
        self.delta_travel_speed = 0,0
        self.effects = []

    #Updates
    def update(self):
        if self.NAME is WHIRLWIND:
            self.rotate_speed_vector()
        
        if self.has_impacted:
            self.tick_cooldown += 0.02 * t_ctrl.dt
            if self.NAME is WHIRLWIND:
                self.travel_animation()
                self.pull_player_into_whirlwind()
            
            if self.tick_cooldown >= self.tick_cooldown_limit:
                self.damage_ticks -= 1
                self.has_impacted = False
                self.tick_cooldown = 0
            
            if self.damage_ticks == 0:
                self.has_impacted = False
                self.is_disintegrating = True
                self.travel_speed = 0,0
                self.delta_travel_speed = 0,0
                sound_player.play_projectile_impact_sound(self.ASSET_NAME)
                if self.NAME is SPIKE_BALL:
                    self.launch_spike_shards()
                elif self.NAME is RED_ORB or self.NAME is NECRO_BALL:
                    self.deal_aoe_damage()
        
        elif self.is_disintegrating:
             self.disintegration_animation()
        
        else:
            traveled_distance_x = 0
            traveled_distance_y = 0
            frame_travel_x = (self.travel_speed[0] + self.delta_travel_speed[0]) * t_ctrl.dt
            frame_travel_y = (self.travel_speed[1] + self.delta_travel_speed[1]) * t_ctrl.dt
            x_travel = self.travel_speed[0] + self.delta_travel_speed[0]
            y_travel = self.travel_speed[1] + self.delta_travel_speed[1]

            if abs(x_travel) > 28 and abs(x_travel) > abs(y_travel):
                proportion = y_travel/x_travel
                if x_travel > 0:
                    x_travel = 28
                else:
                    x_travel = -28
                y_travel = x_travel * proportion
            
            elif abs(y_travel) > 14 and abs(y_travel) > abs(x_travel):
                proportion = x_travel/y_travel
                if y_travel > 0:
                    y_travel = 14
                else:
                    y_travel = -14
                x_travel = y_travel * proportion
            
            while not self.has_impacted and (abs(traveled_distance_x) < abs(frame_travel_x) or abs(traveled_distance_y) < abs(frame_travel_y)):
                if abs(frame_travel_x) - abs(traveled_distance_x) <= abs(x_travel):
                    x_travel = frame_travel_x - traveled_distance_x
                if abs(frame_travel_y) - abs(traveled_distance_y) <= abs(y_travel):
                    y_travel = frame_travel_y - traveled_distance_y

                traveled_distance_x += x_travel
                traveled_distance_y += y_travel

                self.prev_map_pos = self.map_position
                self.map_position = self.map_position[0] + x_travel, self.map_position[1] + y_travel
                self.tile_index = util.get_tile_index(self.map_position)

                if self.tile_index != self.prevous_tile_index:
                    self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
                    self.direct_proximity_wall_like_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, WALL_LIKE)
                    self.direct_proximity_characters = self.get_direct_proximity_characters_list()
                    self.direct_proximity_coolidable_items = self.get_direct_proximity_colidable_items()
                    entity_manager.move_entity_in_all_matrices(self, self.prevous_tile_index, self.tile_index)
                    self.prevous_tile_index = self.tile_index
              
                # if self.leaving_far_proximity_matrix_margin():
                #     break

                collision_manager.projectile_vs_entity_collision(self)
                collision_manager.projectile_vs_level_collision(self)

            if self.projectile_travel_images >= 2:
                self.travel_animation()

            self.update_colliders_position()
        
        if self.leaving_far_proximity_matrix_margin() or self.is_destroyed:
            entity_manager.remove_projectile_from_from_matrices_and_lists(self)

        self.z_offset = 1000 + screen_height//2 + entity_manager.hero.map_position[1] - self.map_position[1]
        self.translation_vector = [math.floor(self.map_position[0]),math.floor(self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION),0,0]
        self.model = [self.translation_vector[0], self.translation_vector[1], self.translation_vector[2], 0, self.rotation_vector[0], self.rotation_vector[1], self.rotation_vector[2], 0, self.scale_vector[0],self.scale_vector[1],self.scale_vector[2],0, 0,0,0,0]

    def update_position(self, vector=None):
        self.update_colliders_position()

    def update_colliders_position(self):
        self.projectile_collider.update_position(self.map_position)

    #Getters
    def get_projectile_tex_index_start(self):
        seq_index = projectile_tex_seq.index(self.ASSET_NAME)
        text_index_start = 0
        for i in range(seq_index):
            text_index_start = text_index_start + projectile_sheet_index_map[i]
        return text_index_start

    def set_image(self):
        total_travel_speed = math.sqrt((self.travel_speed[0]*self.travel_speed[0])+(self.travel_speed[1]*self.travel_speed[1]))
        scaling_factor = total_travel_speed/self.speed
        self.set_collider_image_and_mask(scaling_factor)
        
        if self.ASSET_NAME in [CROSSBOW_BOLT, SPIKE_SHARD]:
            self.rotation_vector[2] = self.angle
            self.scale_vector[0] = scaling_factor*128*self.sprite_scale

    def set_collider_image_and_mask(self, scaling_factor):
        self.projectile_collider.image = pygame.transform.scale(self.projectile_collider.image, (self.projectile_collider.image.get_width()*scaling_factor,self.projectile_collider.image.get_height()))
        self.projectile_collider.image = pygame.transform.rotate(self.projectile_collider.image, self.angle)
        self.projectile_collider.mask = pygame.mask.from_surface(self.projectile_collider.image)
        self.projectile_collider.rect = self.projectile_collider.image.get_rect(center = (self.map_position))

    def get_direct_proximity_characters_list(self):
        if self.launched_by is PLAYER:
            return entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, MONSTER)
        else:
            if (self.tile_index[0] - entity_manager.hero.tile_index[0] <= 1 and
                entity_manager.hero.tile_index[0] - self.tile_index[0] <= 1 and
                self.tile_index[1] - entity_manager.hero.tile_index[1] <= 1 and
                entity_manager.hero.tile_index[1] - self.tile_index[1] <= 1):
                return [entity_manager.hero]
            else:
                return []
    
    def get_direct_proximity_colidable_items(self):
        items_list = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, ITEM)
        filtered_item_list = []
        for item in items_list:
            if item.can_collide and not item.is_pickable and not item.is_falling_apart and not item.is_destroyed:
                filtered_item_list.append(item)

        return filtered_item_list

    def get_damage_ticks(self):
        if self.NAME is WHIRLWIND:
            return 5
        else:
            return 1

    def get_tick_cooldown_limit(self):
        if self.NAME is WHIRLWIND:
            return 0.2
        else:
            return 0

    #Animations
    def travel_animation(self):
        self.projectile_travel_index += 0.075 * t_ctrl.dt
        if self.projectile_travel_index >= self.projectile_travel_images:
            self.projectile_travel_index = 0
        self.texture_no[0] = self.tex_index_start + (int)(self.projectile_travel_index)

    def disintegration_animation(self):
        self.projectile_destruction_index += 0.075 * t_ctrl.dt
        if self.projectile_destruction_index >= self.projectile_destuction_images:
            self.is_destroyed = True
        self.update_impact_light()
            
        self.texture_no[0] = self.tex_index_start + self.projectile_travel_images + (int)(self.projectile_destruction_index)

    def update_impact_light(self):
        if self.NAME not in PROJECTILE_IMPACT_LIGHT_DICT or not self.is_light_source:
            return
        radius, peak_intensity = PROJECTILE_IMPACT_LIGHT_DICT[self.NAME]
        progress = min(self.projectile_destruction_index / max(self.projectile_destuction_images, 1), 1)
        if progress < IMPACT_FLASH_PEAK:
            envelope = progress / IMPACT_FLASH_PEAK
        else:
            envelope = (1 - (progress - IMPACT_FLASH_PEAK) / (1 - IMPACT_FLASH_PEAK)) ** 2
        flight_radius, flight_intensity, _ = PROJECTILE_LIGHT_DICT[self.NAME]
        #grow from the in-flight light into the flash, so the hit never dims before it flares
        self.light_radius = flight_radius + (radius - flight_radius) * envelope
        self.light_intensity = max(flight_intensity * (1 - progress), peak_intensity * envelope)

    #Special behaviours
    def spawn_pierce_impact(self):
        """A piercing shot flies on through a monster: leave its asset's impact behind at the hit (the disintegration
        animation with its flash, and the impact sound). The impact is a stationary, already disintegrating projectile
        of the asset type: it never collides and removes itself when the animation ends."""
        impact = Projectile(self.tile_index, self.map_position, 0, self.angle, self.ASSET_NAME, self.launched_by)
        impact.scale_vector = list(self.scale_vector)  #as big as the shot
        impact.travel_speed = 0,0
        impact.is_disintegrating = True
        entity_manager.put_projectile_in_matrices_and_lists(impact)
        sound_player.play_projectile_impact_sound(self.ASSET_NAME)

    def launch_spike_shards(self):
        for i in range(18):
            combat_manager.launch_projectile(self.tile_index, self.prev_map_pos, i*20, self, MONSTER, -4)

    def deal_aoe_damage(self):
        if not entity_manager.hero.is_dead and not entity_manager.hero.is_overkilled and util.elipses_intersect(self.map_position,entity_manager.hero.map_position,(80,44), entity_manager.hero.size):
            entity_manager.hero.take_damage(self.damage//2)
        for character in entity_manager.far_proximity_character_list:
            if character is not entity_manager.hero and character is not self.direct_hit_target and not character.is_dead and not character.is_overkilled and not character.is_sinking:
                 if util.elipses_intersect(self.map_position,character.map_position,(100,55), character.size):
                    character.take_damage(self.damage//2)

        for item in self.direct_proximity_coolidable_items:
            if item.is_destructible:
                item.destroy_item()

    def rotate_speed_vector(self):
        self.angle += random.choice(range(10))*t_ctrl.dt
        self.delta_travel_speed = util.get_travel_speed(self.angle,5)

    def pull_player_into_whirlwind(self):
        if util.elipses_intersect(self.map_position,entity_manager.hero.map_position,self.size,entity_manager.hero.size):
            angle = util.get_total_angle(entity_manager.hero.map_position, self.map_position)
            pull_vector = util.get_travel_speed(angle,6)
            entity_manager.hero.speed_scalar=(entity_manager.hero.speed_scalar[0]+pull_vector[0]*t_ctrl.dt), (entity_manager.hero.speed_scalar[1]+pull_vector[1]*t_ctrl.dt)


    #Conditions
    def leaving_far_proximity_matrix_margin(self):
        hero_tile_index = entity_manager.hero.tile_index
        tile_row_offset = int((screen_height/2)/TILE_SIZE[Y])+1
        tile_col_offset = int((screen_width/2)/TILE_SIZE[X])+1
        if abs(self.tile_index[0]-hero_tile_index[0]) > tile_row_offset or abs(self.tile_index[1]-hero_tile_index[1]) > tile_col_offset:
            return True
        return False

    def is_outside_of_map(self):
        if self.tile_index[0] < 0 or self.tile_index[0]+1 >= len(level_painter.level_layout) or self.tile_index[1] < 0 or self.tile_index[1]+1 > len(level_painter.level_layout[0]):
            return True