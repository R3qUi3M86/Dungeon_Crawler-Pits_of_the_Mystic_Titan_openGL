import random
import pygame
import math
import numpy as np
from images.projectiles.projectile_images import *
from images.projectiles.black_hole_images import (BLACK_HOLE_OPEN_LAYER, BLACK_HOLE_OPEN_FRAMES, BLACK_HOLE_COLLAPSE_LAYER,
                                                  BLACK_HOLE_COLLAPSE_FRAMES)
from entities.colliders.collider import Collider
from utilities.constants import *
from utilities import util
from utilities import level_painter
from utilities import collision_manager
from utilities.level_painter import TILE_SIZE
from utilities import entity_manager
from utilities import combat_manager
from utilities import t_ctrl
from utilities import feedback
from sounds import sound_player
from utilities.lighting import GROUND_SQUASH

#Alt-attack projectiles reuse another projectile's art and sounds: name -> asset name
PROJECTILE_ASSET_DICT = {PIERCING_BOLT: CROSSBOW_BOLT, BLACK_HOLE_BALL: NECRO_BALL}
PROJECTILE_SCALE_DICT = {PIERCING_BOLT: 1.6}  #sprite scale relative to its asset
PROJECTILE_PIERCE_DICT = {PIERCING_BOLT: True}  #flies through monsters, hitting each once; breakables shatter and it flies on; walls and solid decor stop it
PROJECTILE_HEAVY_DICT = {NECRO_BALL: True, PIERCING_BOLT: True}
PROJECTILE_SPEED_DICT = {CROSSBOW_BOLT:13, PIERCING_BOLT:26, NECRO_BALL:8, BLACK_HOLE_BALL:8, MAGIC_MISSILE:6, SPIKE_BALL:8, SPIKE_SHARD:13, WHIRLWIND:4, RED_ORB:5}
PROJECTILE_SIZE_DICT = {CROSSBOW_BOLT:(15, 8), PIERCING_BOLT:(24, 13), NECRO_BALL:(20, 11), BLACK_HOLE_BALL:(20, 11), MAGIC_MISSILE:(13, 7), SPIKE_BALL:(15, 8), SPIKE_SHARD:(9, 5), WHIRLWIND:(60, 34), RED_ORB:(20, 11)}
PROJECTILE_TRAVEL_IMG_DICT = {CROSSBOW_BOLT:emerald_crossbow_bolt_shot, NECRO_BALL:necrolight_ball_shot, MAGIC_MISSILE:bishop_magic_missile_shot, SPIKE_BALL:spike_ball, SPIKE_SHARD:spike_shard, WHIRLWIND:whirlwind, RED_ORB:red_orb}
PROJECTILE_DESTRUCT_IMG_DICT = {CROSSBOW_BOLT:emerald_crossbow_bolt_destruct, NECRO_BALL:necrolight_ball_destruct, MAGIC_MISSILE:bishop_magic_missile_destruct, SPIKE_BALL:spike_ball_destruct, SPIKE_SHARD:spike_shard_destruct, WHIRLWIND:whirlwind_destruct, RED_ORB:red_orb_destruct}
PROJECTILE_GLOW_DICT = {CROSSBOW_BOLT:GREEN_GLOW, NECRO_BALL:RED_GLOW, MAGIC_MISSILE:GREEN_GLOW, SPIKE_BALL:BLUE_GLOW, SPIKE_SHARD:BLUE_GLOW, WHIRLWIND:None, RED_ORB:RED_GLOW}
#Light emitting projectiles: name -> (light_radius in px, light_intensity, light_color (r, g, b)); colours follow PROJECTILE_GLOW_DICT
PROJECTILE_LIGHT_DICT = {CROSSBOW_BOLT: (80, 0.8, (0.45, 1.0, 0.5)), PIERCING_BOLT: (130, 1.1, (0.45, 1.0, 0.5)), NECRO_BALL: (110, 0.95, (1.0, 0.35, 0.3)), BLACK_HOLE_BALL: (110, 0.95, (0.75, 0.3, 1.0)), MAGIC_MISSILE: (100, 0.9, (0.45, 1.0, 0.5)), RED_ORB: (140, 1.0, (1.0, 0.3, 0.25)),
                         SPIKE_BALL: (180, 1.2, (0.35, 0.55, 1.0)), SPIKE_SHARD: (70, 0.8, (0.35, 0.55, 1.0))}
#Impact flash while the projectile disintegrates: name -> (light_radius in px, peak intensity); colour as in flight.
#The flash peaks at IMPACT_FLASH_PEAK of the disintegration animation, then fades out
PROJECTILE_IMPACT_LIGHT_DICT = {RED_ORB: (420, 1.7), NECRO_BALL: (380, 1.6), BLACK_HOLE_BALL: (520, 1.9), MAGIC_MISSILE: (220, 1.2), SPIKE_SHARD: (200, 1.15),
                                CROSSBOW_BOLT: (120, 0.95), PIERCING_BOLT: (200, 1.25)}
IMPACT_FLASH_PEAK = 0.15
#Black hole (necrolight alt): the ball opens on impact or after BLACK_HOLE_MAX_TRAVEL and pulls monsters towards its core
#for BLACK_HOLE_DURATION, then collapses with a heavy outward launch in the core. It opens fed with its own ball
#(BLACK_HOLE_PREFED); normal necrolight shots fed into it are absorbed, each adding its damage to the collapse and growing
#the hole (size, pull reach and strength, core). The BLACK_HOLE_* sizes below are the hole fed BLACK_HOLE_FULL_FEEDS
#shots; with no feeds it would work at BLACK_HOLE_BASE_FACTOR of them, each shot adds an equal step
PROJECTILE_BLACK_HOLE_DICT = {BLACK_HOLE_BALL: True}
BLACK_HOLE_MAX_TRAVEL = 300     #ground px
#Shot range: a shot that gets this far (ground px, straight from where it was fired) fades out without a hit; the path
#cap stops a spinning whirlwind living forever. Not the black hole ball (BLACK_HOLE_MAX_TRAVEL) or an open hole
SHOT_RANGE = 960
SHOT_PATH_LIMIT = 4 * SHOT_RANGE
SPIKE_SHARD_SHARE = 0.2    #each of a spike ball's 18 burst shards deals this share of the ball's damage (Lich 5 -> 1)
BLACK_HOLE_DURATION = 4.0       #s
BLACK_HOLE_RADIUS = 550         #ground px: most of the screen
BLACK_HOLE_CORE = 110           #ground px: the collapse hits everything this close (full damage + launch)
BLACK_HOLE_CORE_MIN = 90        #ground px: core floor for a small hole, so it covers the group held around the settle ring
SPLIT_BOLT_SPREAD = 35          #degrees either side of a piercing shot: the Splitting bolt card's side bolts
BLACK_HOLE_BITE_INTERVAL = 0.5  #s between core bites (the Black hole bites card: run stat black_hole_bite per ball held)
BLACK_HOLE_BITE_FLARE = 0.4     #the hole's pulse when it bites (a swallowed shot flares at 1)
BLACK_HOLE_FALLOFF_MULT = 2     #x core: outside the core the collapse damage falls off linearly to 0 at this distance
BLACK_HOLE_HERO_DAMAGE_MULT = 0.5  #the hero takes this share of the collapse damage a monster would take there
BLACK_HOLE_SETTLE = 30          #ground px: pulled monsters stop here (no jitter at the centre)
BLACK_HOLE_EASE = 90            #ground px: inside this the pull eases off towards the settle distance
BLACK_HOLE_PULL_SPEED = 5.0     #ground px per frame (60 fps) before resistance
BLACK_HOLE_GROW_TIME = 0.3      #s: the vortex opens / collapses over this
BLACK_HOLE_SCALE = 2.5          #sprite scale of the open hole
BLACK_HOLE_LIGHT = (300, 1.0)   #radius px, base intensity (pulses); colour as in flight
BLACK_HOLE_EFFECT = 7           #shader effect: the art disc + opening / collapse frames (utilities/shader.py blackHole)
BLACK_HOLE_OPEN_TIME = 0.5      #s: the opening frames play, the last one fading into the spinning disc
BLACK_HOLE_COLLAPSE_TIME = 0.8  #s: the collapse frames play
BLACK_HOLE_COLLAPSE_FLASH_FRAME = 3  #the collapse frame with the white flash: it lands on the collapse itself (damage and
                                     #launch), the frames before it play as the end of the hold (the vortex contracting)
BLACK_HOLE_LAUNCH_MULT = 1.5    #x HEAVY_KNOCKBACK_PX for the collapse launch of a hole fed BLACK_HOLE_FULL_FEEDS shots
BLACK_HOLE_BASE_FACTOR = 0.25   #unfed hole, as a fraction of the sizes above
BLACK_HOLE_FULL_FEEDS = 3       #shots fed for factor 1 (the sizes above)
BLACK_HOLE_MAX_FEEDS = 6        #cap (factor 1.75): keeps the hole on screen
BLACK_HOLE_PREFED = 1           #feeds the hole opens with (its own ball, paid by the BLACK_HOLE_COST ammo); counts towards the cap
BLACK_HOLE_ABSORB_MIN = 90      #ground px: shots this close are swallowed even by a small hole, before they reach the
                                #monsters clumped around its centre
BLACK_HOLE_GROWTH_RATE = 3.0    #factor per s: how fast the hole swells to its new size after a shot
PROJECTILE_SHADOW_SIZE_DICT = {CROSSBOW_BOLT:SIZE_SMALL, PIERCING_BOLT:SIZE_SMALL, NECRO_BALL:SIZE_MEDIUM, BLACK_HOLE_BALL:SIZE_MEDIUM, MAGIC_MISSILE:SIZE_MEDIUM, SPIKE_BALL:SIZE_MEDIUM, SPIKE_SHARD:SIZE_TINY, WHIRLWIND:SIZE_TINY, RED_ORB:SIZE_LARGE}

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
        self.opens_black_hole = PROJECTILE_BLACK_HOLE_DICT.get(self.NAME, False)
        self.is_black_hole = False
        self.black_hole_timer = 0
        self.traveled_ground_distance = 0
        self.launch_position = tuple(map_pos)  #SHOT_RANGE counts from here (repel starts it again)
        self.path_ground_distance = 0          #SHOT_PATH_LIMIT
        self.black_hole_feeds = 0          #necrolight shots absorbed
        self.black_hole_stored_damage = 0  #their damage, dealt by the collapse
        self.black_hole_factor = BLACK_HOLE_BASE_FACTOR  #current (eased) size factor
        self.black_hole_flare = 0          #1 when a shot is swallowed, fades out
        self.black_hole_bite_timer = 0     #s since the last core bite
        self.black_hole_collapse_clock = 0 #s into the collapse frames (they start before the collapse: the flash lands on it)
        self.ignored_target = None         #a character it never hits (a split side bolt: the monster that released it)
        
        self.travel_speed = util.get_travel_speed(self.angle, self.speed)
        self.set_image()
        
        self.delta_travel_speed = 0,0
        self.effects = []

    #Updates
    def update(self):
        if self.NAME is WHIRLWIND:
            self.rotate_speed_vector()
        
        if self.opens_black_hole and (self.has_impacted or self.is_black_hole):
            self.update_black_hole()  #opens on the first impact (wall, monster, item or the travel cap)

        elif self.has_impacted:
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

                collision_manager.projectile_vs_entity_collision(self)
                collision_manager.projectile_vs_level_collision(self)

            if self.opens_black_hole:
                self.traveled_ground_distance += math.hypot(traveled_distance_x, traveled_distance_y / GROUND_SQUASH)
                if self.traveled_ground_distance >= BLACK_HOLE_MAX_TRAVEL:
                    self.has_impacted = True
            elif not self.has_impacted and not self.is_disintegrating:
                self.path_ground_distance += math.hypot(traveled_distance_x, traveled_distance_y / GROUND_SQUASH)
                if self.path_ground_distance >= SHOT_PATH_LIMIT or self.ground_distance_from_launch() >= SHOT_RANGE:
                    self.fade_out()

            if self.projectile_travel_images >= 2:
                self.travel_animation()

            self.update_colliders_position()
        
        if self.is_destroyed:
            if self.is_black_hole:
                sound_player.stop_black_hole_hum()  #an open hole left behind vanishes without collapsing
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
        if self.opens_black_hole and self.shader_effect[3] == BLACK_HOLE_EFFECT:
            self.black_hole_collapse_animation()
            return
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

    #Black hole
    def get_black_hole_target_factor(self):
        return BLACK_HOLE_BASE_FACTOR + (1 - BLACK_HOLE_BASE_FACTOR) * self.black_hole_feeds / BLACK_HOLE_FULL_FEEDS

    def update_black_hole(self):
        if not self.is_black_hole:
            self.open_black_hole()
        step = SECONDS_PER_FRAME * t_ctrl.dt
        self.black_hole_timer += step
        self.absorb_necro_shots()
        target = self.get_black_hole_target_factor()
        self.black_hole_factor = min(self.black_hole_factor + BLACK_HOLE_GROWTH_RATE * step, target)
        factor = self.black_hole_factor
        size = 128 * BLACK_HOLE_SCALE * factor
        self.scale_vector = [size, size, 1, 0]
        duration = entity_manager.hero.stats.get("black_hole_duration")  #run stat (base BLACK_HOLE_DURATION)
        grow = min(self.black_hole_timer / BLACK_HOLE_GROW_TIME, 1, (duration - self.black_hole_timer) / BLACK_HOLE_GROW_TIME + 0.4)
        self.shader_effect[0] = max(grow, 0)  #effect 7 params: strength, age, energy (size factor raised by the flare)
        radius, intensity = BLACK_HOLE_LIGHT
        self.light_radius = radius * (0.5 + 0.5 * factor)
        self.black_hole_flare = max(self.black_hole_flare - 3 * step, 0)
        self.shader_effect[1] = self.black_hole_timer
        self.shader_effect[2] = factor * (1 + self.black_hole_flare)
        self.light_intensity = intensity * (0.75 + 0.25 * math.sin(self.black_hole_timer * 5)) * (1 + 0.8 * self.black_hole_flare)
        self.pull_monsters_into_black_hole(factor)
        self.bite_monsters_in_black_hole(factor, step)
        self.update_black_hole_frames(duration)
        if self.black_hole_timer >= duration:
            self.collapse_black_hole(factor)

    def collapse_preroll(self):
        return BLACK_HOLE_COLLAPSE_TIME * BLACK_HOLE_COLLAPSE_FLASH_FRAME / BLACK_HOLE_COLLAPSE_FRAMES

    def set_black_hole_frame(self, layer, blend):
        """The art frame drawn over the disc (shader blackHole): its layer and its blend (color[1]; 0 = the disc alone)."""
        self.texture_no[0] = layer
        self.color[1] = blend

    def set_collapse_frame(self):
        frame = int(self.black_hole_collapse_clock / BLACK_HOLE_COLLAPSE_TIME * BLACK_HOLE_COLLAPSE_FRAMES)
        self.set_black_hole_frame(BLACK_HOLE_COLLAPSE_LAYER + min(max(frame, 0), BLACK_HOLE_COLLAPSE_FRAMES - 1), 1)

    def update_black_hole_frames(self, duration):
        """Opening: the opening frames over BLACK_HOLE_OPEN_TIME, the last one cross-fading into the disc. End of the
        hold: the collapse frames before the flash, timed so the flash frame shows on the collapse."""
        preroll_start = max(duration - self.collapse_preroll(), 0)
        if self.black_hole_timer >= preroll_start:
            self.black_hole_collapse_clock = self.black_hole_timer - preroll_start
            self.set_collapse_frame()
        elif self.black_hole_timer < BLACK_HOLE_OPEN_TIME:
            progress = self.black_hole_timer / BLACK_HOLE_OPEN_TIME * BLACK_HOLE_OPEN_FRAMES
            frame = min(int(progress), BLACK_HOLE_OPEN_FRAMES - 1)
            blend = 1 if frame < BLACK_HOLE_OPEN_FRAMES - 1 else max(BLACK_HOLE_OPEN_FRAMES - progress, 0)
            self.set_black_hole_frame(BLACK_HOLE_OPEN_LAYER + frame, blend)
        else:
            self.set_black_hole_frame(0, 0)

    def black_hole_collapse_animation(self):
        """After the collapse: the rest of the collapse frames with the impact flash light, then the hole is gone."""
        self.black_hole_collapse_clock += SECONDS_PER_FRAME * t_ctrl.dt
        if self.black_hole_collapse_clock >= BLACK_HOLE_COLLAPSE_TIME:
            self.is_destroyed = True
            return
        self.set_collapse_frame()
        preroll = self.collapse_preroll()
        progress = (self.black_hole_collapse_clock - preroll) / (BLACK_HOLE_COLLAPSE_TIME - preroll)
        self.projectile_destruction_index = max(progress, 0) * self.projectile_destuction_images  #drives the flash light
        self.update_impact_light()

    def open_black_hole(self):
        self.is_black_hole = True
        self.black_hole_timer = 0
        self.travel_speed = 0,0
        self.delta_travel_speed = 0,0
        #it opens already fed with its own shot (BLACK_HOLE_PREFED feeds, the ball's damage): never a dud. Run stat:
        #the Deep void upgrade adds feeds (each one the ball's damage; they count towards BLACK_HOLE_MAX_FEEDS)
        prefed = min(entity_manager.hero.stats.get("black_hole_prefed"), BLACK_HOLE_MAX_FEEDS)
        self.black_hole_feeds = prefed
        self.black_hole_stored_damage = self.damage * prefed
        self.black_hole_factor = self.get_black_hole_target_factor()
        self.shader_effect = [0, 0, self.black_hole_factor, BLACK_HOLE_EFFECT]
        sound_player.play_black_hole_open_sound()

    def absorb_necro_shots(self):
        """Swallow the hero's normal necrolight shots that fly into the hole: each one grows it and adds its damage to
        the collapse (up to BLACK_HOLE_MAX_FEEDS; past the cap shots fly through and hit as usual)."""
        if self.black_hole_feeds >= BLACK_HOLE_MAX_FEEDS:
            return
        absorb_radius = max(BLACK_HOLE_CORE * self.black_hole_factor, BLACK_HOLE_ABSORB_MIN)
        for projectile in list(entity_manager.all_projectiles):
            if (projectile.NAME is not NECRO_BALL or projectile.launched_by != PLAYER or projectile.has_impacted
                    or projectile.is_disintegrating or projectile.is_destroyed):
                continue
            distance = math.hypot(projectile.map_position[0] - self.map_position[0], (projectile.map_position[1] - self.map_position[1]) / GROUND_SQUASH)
            if distance > absorb_radius:
                continue
            projectile.is_destroyed = True
            entity_manager.remove_projectile_from_from_matrices_and_lists(projectile)
            self.black_hole_feeds += 1
            self.black_hole_stored_damage += projectile.damage
            self.black_hole_flare = 1  #the light flares as it swallows the shot
            sound_player.play_black_hole_absorb_sound()
            if self.black_hole_feeds >= BLACK_HOLE_MAX_FEEDS:
                return

    def pull_monsters_into_black_hole(self, factor):
        pull_radius = entity_manager.hero.stats.get("black_hole_radius") * factor  #run stat (base BLACK_HOLE_RADIUS)
        pull_speed = BLACK_HOLE_PULL_SPEED * factor
        for monster in list(entity_manager.all_monsters):
            if not monster.is_living or monster.is_summoned or monster.is_sinking or monster.is_dead:
                continue
            ground_x = self.map_position[0] - monster.map_position[0]
            ground_y = (self.map_position[1] - monster.map_position[1]) / GROUND_SQUASH
            distance = math.hypot(ground_x, ground_y)
            if distance > pull_radius:
                continue
            if distance <= BLACK_HOLE_SETTLE:
                speed = 0  #settled in the core: held, no jitter
            else:
                speed = pull_speed * min(1, (distance - BLACK_HOLE_SETTLE) / BLACK_HOLE_EASE)
                speed = min(speed, distance - BLACK_HOLE_SETTLE)  #never overshoot the settle ring
            if speed > 0:
                vector = ground_x / distance * speed, ground_y / distance * speed * GROUND_SQUASH
            else:
                vector = 0,0
            monster.apply_black_hole_pull(vector)

    def bite_monsters_in_black_hole(self, factor, step):
        """Black hole bites card: every BLACK_HOLE_BITE_INTERVAL the monsters in the core (the collapse's core) take
        the black_hole_bite run stat for every ball the hole holds (its own and the fed ones), so feeding it makes it
        bite harder. Quietly: a soft flash, no hit-stop and no stagger, so the hold stays a hold. The hole pulses as
        it bites. Never the hero."""
        bite = entity_manager.hero.stats.get("black_hole_bite") * self.black_hole_feeds
        if bite <= 0:
            return
        self.black_hole_bite_timer += step
        if self.black_hole_bite_timer < BLACK_HOLE_BITE_INTERVAL:
            return
        self.black_hole_bite_timer -= BLACK_HOLE_BITE_INTERVAL
        core = max(BLACK_HOLE_CORE * factor, BLACK_HOLE_CORE_MIN)
        bitten = False
        for monster in list(entity_manager.all_monsters):
            if not monster.is_living or monster.is_summoned or monster.is_sinking or monster.is_dead:
                continue
            distance = math.hypot(monster.map_position[0] - self.map_position[0], (monster.map_position[1] - self.map_position[1]) / GROUND_SQUASH)
            if distance <= core:
                monster.take_damage(bite, with_feedback=False, stagger=False, kind=DMG_BLACK_HOLE,
                                    direction=(monster.map_position[0] - self.map_position[0], monster.map_position[1] - self.map_position[1]))
                feedback.monster_tick(monster, killed=not monster.is_living)
                bitten = True
        if bitten:
            self.black_hole_flare = max(self.black_hole_flare, BLACK_HOLE_BITE_FLARE)

    def get_collapse_damage(self, distance, core, falloff_edge, stored=None):
        """Collapse damage at a ground distance: the full stored damage (or `stored`, e.g. the hero's base-value share)
        in the core, then a linear falloff to 0 at falloff_edge."""
        if stored is None:
            stored = self.black_hole_stored_damage
        if distance <= core:
            return stored
        if distance >= falloff_edge:
            return 0
        return int(round(stored * (falloff_edge - distance) / (falloff_edge - core)))

    def collapse_black_hole(self, factor):
        """The hole collapses. Fed: the stored damage and a heavy outward launch for every monster in the core (walls,
        monsters and lava do the rest), breakables in the core shatter. Out to BLACK_HOLE_FALLOFF_MULT x core, monsters
        take a share of the damage falling off with distance (no launch). The hero takes half of it and a push. (Unfed
        it would only let go; it can't happen since black_hole_prefed has a minimum of 1.) Then the collapse frames (black_hole_collapse_animation) with a big flash."""
        core = max(BLACK_HOLE_CORE * factor, BLACK_HOLE_CORE_MIN)
        falloff_edge = core * BLACK_HOLE_FALLOFF_MULT
        fed = self.black_hole_feeds > 0
        #launch strength grows with every shot fed: BLACK_HOLE_FULL_FEEDS shots give the full launch
        launch_px = HEAVY_KNOCKBACK_PX * BLACK_HOLE_LAUNCH_MULT * self.black_hole_feeds / BLACK_HOLE_FULL_FEEDS
        for monster in list(entity_manager.all_monsters):
            if monster.is_dead or monster.is_overkilled or monster.is_summoned or monster.is_sinking:
                continue
            monster.release_black_hole()
            if not fed:
                continue
            ground_x = monster.map_position[0] - self.map_position[0]
            ground_y = (monster.map_position[1] - self.map_position[1]) / GROUND_SQUASH
            distance = math.hypot(ground_x, ground_y)
            if distance > core:
                #falloff ring: damage only (no launch), full at the core edge down to 0 at falloff_edge
                damage = self.get_collapse_damage(distance, core, falloff_edge)
                if damage > 0:
                    monster.take_damage(damage, kind=DMG_BLACK_HOLE, direction=(ground_x, ground_y * GROUND_SQUASH))
                continue
            if distance < 1:
                angle = random.uniform(0, 2 * math.pi)  #dead centre: apply_knockback ignores a zero direction
                ground_x, ground_y = math.cos(angle), math.sin(angle)
            monster.take_damage(self.black_hole_stored_damage, heavy=True, kind=DMG_BLACK_HOLE, direction=(ground_x, ground_y * GROUND_SQUASH))
            monster.apply_knockback((ground_x, ground_y * GROUND_SQUASH), launch_px, True)
        hero = entity_manager.hero
        if fed and hero.is_living and not hero.is_dead and not hero.is_invulnerable():
            #the hero is not spared: BLACK_HOLE_HERO_DAMAGE_MULT of the damage, launched like a monster in the core,
            #a light push in the falloff ring. The damage counts every feed at the base necro shot, so necrolight
            #damage upgrades never make the hero's own hole hurt the hero more
            ground_x = hero.map_position[0] - self.map_position[0]
            ground_y = (hero.map_position[1] - self.map_position[1]) / GROUND_SQUASH
            distance = math.hypot(ground_x, ground_y)
            if distance < falloff_edge:
                hero_stored = min(self.black_hole_stored_damage, hero.get_base_necro_shot_damage() * self.black_hole_feeds)
                damage = int(round(self.get_collapse_damage(distance, core, falloff_edge, hero_stored) * BLACK_HOLE_HERO_DAMAGE_MULT))
                if damage > 0:
                    hero.take_damage(damage, from_monster=False)  #may kill: the push below still throws the body; the ward lets it through
                if distance < 1:
                    angle = random.uniform(0, 2 * math.pi)
                    ground_x, ground_y = math.cos(angle), math.sin(angle)
                in_core = distance <= core
                hero.apply_knockback((ground_x, ground_y * GROUND_SQUASH), launch_px if in_core else LIGHT_KNOCKBACK_PX, in_core)
        if fed:
            for item in list(entity_manager.all_items):
                if getattr(item, "is_destructible", False) and not item.is_falling_apart and not item.is_destroyed:
                    if math.hypot(item.map_position[0] - self.map_position[0], (item.map_position[1] - self.map_position[1]) / GROUND_SQUASH) <= core:
                        item.smash((item.map_position[0] - self.map_position[0], item.map_position[1] - self.map_position[1]), HEAVY_KNOCKBACK_PX)
        self.is_black_hole = False
        self.has_impacted = False
        self.is_disintegrating = True  #shader effect 7 stays on: black_hole_collapse_animation plays the collapse frames
        sound_player.play_black_hole_collapse_sound(fed)

    def ground_distance_from_launch(self):
        return math.hypot(self.map_position[0] - self.launch_position[0], (self.map_position[1] - self.launch_position[1]) / GROUND_SQUASH)

    def fade_out(self):
        """Out of range: it stops and plays its disintegration, with no damage, splash, shards or sound."""
        self.is_disintegrating = True
        self.travel_speed = 0,0
        self.delta_travel_speed = 0,0

    def is_active_black_hole(self):
        """Flying or open, and still in the game (a level change or despawn frees the hero's one-hole slot)."""
        return not self.is_disintegrating and not self.is_destroyed and self in entity_manager.all_projectiles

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

    def spawn_split_bolts(self, released_by):
        """Splitting bolt card: a hero's piercing shot passing through a monster releases split_bolts plain bolts from
        the hit, spread evenly over +-SPLIT_BOLT_SPREAD degrees of its flight, each half a plain bolt's damage. They
        never hit the monster that released them, don't pierce and don't split again."""
        stats = entity_manager.hero.stats
        count = stats.get("split_bolts")
        if count <= 0:
            return
        damage = (stats.get_weapon(EMERALD_CROSSBOW, "damage") + stats.get("ranged_damage_bonus")) / 2
        for i in range(count):
            offset = -SPLIT_BOLT_SPREAD + 2 * SPLIT_BOLT_SPREAD * i / (count - 1) if count > 1 else 0
            bolt = Projectile(self.tile_index, tuple(self.map_position), damage, self.angle + offset, CROSSBOW_BOLT, PLAYER)
            bolt.ignored_target = released_by
            entity_manager.put_projectile_in_matrices_and_lists(bolt)

    def launch_spike_shards(self):
        entity_manager.launch_shard_ring(self.prev_map_pos, self.tile_index, 18, MONSTER, self.damage * SPIKE_SHARD_SHARE)

    def deal_aoe_damage(self):
        #hero shots keep the fraction (run-stat upgrades); monster shots stay whole numbers as before
        aoe_damage = self.damage / 2 if self.launched_by == PLAYER else self.damage // 2
        if not entity_manager.hero.is_dead and not entity_manager.hero.is_overkilled and util.elipses_intersect(self.map_position,entity_manager.hero.map_position,(80,44), entity_manager.hero.size):
            hero_damage = aoe_damage
            if self.launched_by == PLAYER:
                #the hero's own splash stays at the base necro shot: damage upgrades never hurt the hero more
                hero_damage = min(aoe_damage, entity_manager.hero.get_base_necro_shot_damage() / 2)
            entity_manager.hero.take_damage(hero_damage, from_monster=self.launched_by != PLAYER)  #own splash goes through the ward
        for character in list(entity_manager.all_monsters):
            if character is not entity_manager.hero and character is not self.direct_hit_target and not character.is_dead and not character.is_overkilled and not character.is_sinking:
                 if util.elipses_intersect(self.map_position,character.map_position,(100,55), character.size):
                    character.take_damage(aoe_damage, kind=DMG_AOE, direction=(character.map_position[0] - self.map_position[0], character.map_position[1] - self.map_position[1]))

        for item in self.direct_proximity_coolidable_items:
            if item.is_destructible:
                item.smash((item.map_position[0] - self.map_position[0], item.map_position[1] - self.map_position[1]), HEAVY_KNOCKBACK_PX)

    def repel(self, direction):
        """Thunder stone: turn a flying projectile to fly along the map-space direction (any length) at its own speed.
        It keeps its owner: an enemy shot flies away from the hero and still can't hit monsters."""
        if direction[0] == 0 and direction[1] == 0:
            return
        self.angle = math.degrees(math.atan2(-direction[1], direction[0]))  #get_travel_speed moves along (cos, -sin)
        self.travel_speed = util.get_travel_speed(self.angle, self.speed)
        self.delta_travel_speed = 0,0
        self.launch_position = tuple(self.map_position)  #a fresh range from here
        self.path_ground_distance = 0
        if self.ASSET_NAME in [CROSSBOW_BOLT, SPIKE_SHARD]:
            self.rotation_vector[2] = self.angle  #sprites drawn along their flight (set_image)

    def rotate_speed_vector(self):
        self.angle += random.choice(range(10))*t_ctrl.dt
        self.delta_travel_speed = util.get_travel_speed(self.angle,5)

    def pull_player_into_whirlwind(self):
        if util.elipses_intersect(self.map_position,entity_manager.hero.map_position,self.size,entity_manager.hero.size):
            angle = util.get_total_angle(entity_manager.hero.map_position, self.map_position)
            pull_vector = util.get_travel_speed(angle,6)
            entity_manager.hero.speed_scalar=(entity_manager.hero.speed_scalar[0]+pull_vector[0]*t_ctrl.dt), (entity_manager.hero.speed_scalar[1]+pull_vector[1]*t_ctrl.dt)


    #Conditions
    def is_outside_of_map(self):
        if self.tile_index[0] < 0 or self.tile_index[0]+1 >= len(level_painter.level_layout) or self.tile_index[1] < 0 or self.tile_index[1]+1 > len(level_painter.level_layout[0]):
            return True