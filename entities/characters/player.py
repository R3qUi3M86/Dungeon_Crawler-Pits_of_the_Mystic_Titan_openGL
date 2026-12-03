import pygame
import random
import numpy as np
from typing import Dict
from settings import *
from sounds import sound_player
from utilities import t_ctrl
from utilities import combat_manager
from utilities import util
from utilities.constants import *
from utilities import entity_manager
from utilities import collision_manager
from utilities import feedback
import math
from images.characters.fighter_images import *
from entities.colliders.collider import Collider
from entities.items.item import Item


IMAGE_DISPLAY_CORRECTION = 8 + 64

scale_vector = [256, 256, 1, 1]

#Dash (SHIFT): a short burst with invulnerability frames; passes through monsters and projectiles, walls stop it
DASH_SPEED = 10.5         #px per frame at 60 fps, about 3x run speed (y is squashed by GROUND_SQUASH_Y)
DASH_DURATION = 0.18      #s: about 115 px of ground covered
DASH_COOLDOWN = 0.6       #s from dash start until the next dash
IFRAME_EXTRA = 0.05       #s of invulnerability after the dash ends
DASH_TRAIL_EFFECT = 6     #shader effect: sharp sprite over a fading streak behind it (utilities/shader.py dashTrail)
GROUND_SQUASH_Y = 0.55    #same squash as WSAD movement in main.get_player_wsad_input
SECONDS_PER_FRAME = 0.01667

#Pull (right mouse): yanks living monsters in a cone in front of the hero towards it, stopping near melee range
PULL_RANGE = 220          #ground px
PULL_ANGLE = 35           #degrees either side of the aim
PULL_STOP = 45            #ground px from the hero where pulled monsters stop
PULL_COOLDOWN = 3.0       #s

class Hero(pygame.sprite.Sprite):
    def __init__(self):
        super().__init__()
        ###Constants###
        self.IMAGE_DISPLAY_CORRECTION = IMAGE_DISPLAY_CORRECTION
        self.NAME = PLAYER
        self.TYPE = PLAYER

        ###Position variables###
        self.tile_index = 0,0
        self.prevous_tile_index = self.tile_index
        self.direct_proximity_index_matrix = []
        self.direct_proximity_collision_tiles = []
        self.direct_proximity_monsters = []
        self.direct_proximity_items = []
        self.direct_proximity_projectiles = []
        self.map_position = 0, 0
        
        ### Graphics buffer variables###
        self.color = [0, 0, 0, 1]
        self.shader_effect = [0 , 0, 0, 0]
        self.texture_index = [0, 6, 0, 0]
        self.texture_no = [42, 0]
        self.alpha_thresh = 0
        self.z_offset = 1000 + screen_height//2
        self.translation_vector = [0,0,0,1]
        self.model = np.array([self.translation_vector, [0,0,0,0], scale_vector,[0,0,0,0]], np.float32).flatten()

        ### Lights ###
        self.is_light_source = True
        self.light_radius = 650  #lantern: lights the player's surroundings, screen edges stay dark
        self.light_height = 40   #carried at about hip height
        self.light_intensity = 0.9
        self.light_color = (1.0, 0.95, 0.88)

        ### Shadows ###
        self.casts_shadow = True  #the lantern is carried, the body still casts a contact shadow
        self.shadow_size = SIZE_SMALL
        self.shadow_offset_y = 0

        ###Object ID###
        self.id = PLAYER_ID

        ###Animations
        #Walk assets
        self.character_walk = character_walk
        self.character_walk_index = [6,0]
        
        #Attack assets
        self.character_attack = character_attack
        self.character_attack_index = [6,0]
        
        #Death assets
        self.character_death = character_death
        self.character_death_index = 0

        #Overkill assets
        self.character_overkill = character_overkill
        self.character_overkill_index = 0

        #Pain assets
        self.character_pain = character_pain
        self.character_pain_index = 0
        self.character_pain_timer = 0
        
        ###Owned sprites###
        #Colliders
        self.entity_collider_nw    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_NW)
        self.entity_collider_ne    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_NE)
        self.entity_collider_sw    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_SW)
        self.entity_collider_se    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_SE)
        self.entity_collider_omni  = Collider(self.map_position, self.id, ENTITY_OMNI)
        self.wall_hider_collider_primary = Collider((self.map_position[0], self.map_position[1] -48), self.id, WALL_HIDER1)
        self.wall_hider_collider_secondary = Collider((self.map_position[0], self.map_position[1] -48), self.id, WALL_HIDER2)
        self.wall_hider_collider_tertiary = Collider((self.map_position[0], self.map_position[1] -48), self.id, WALL_HIDER3)

        #Sprite lists
        self.entity_collider_sprites = [self.entity_collider_omni,self.entity_collider_nw,self.entity_collider_ne,self.entity_collider_sw,self.entity_collider_se, self.wall_hider_collider_primary, self.wall_hider_collider_secondary, self.wall_hider_collider_tertiary]

        ###General variables###
        #Status flags
        self.is_monster = False
        self.is_attacking = False
        self.has_attacked = False
        self.is_living = True
        self.is_dying = False
        self.is_overkilled = False
        self.is_in_pain = False
        self.is_dead = False
        self.is_corpse = False
        self.can_collide = True
        self.has_collided = False
        self.is_summoned = False

        ###Character properties###
        #General
        self.maxhealth = 25
        self.health = self.maxhealth

        #Combat
        self.melee_damage_modifier = 2
        self.ranged_damage_modifier = 1
        self.x_melee_range = 58
        self.y_melee_range = 32
        self.melee_range = self.x_melee_range, self.y_melee_range
        self.x_size = 20
        self.y_size = 11
        self.size = self.x_size, self.y_size
        self.attack_can_be_interrupted = False
        self.selected_weapon = WEAPONS[0]
        self.selected_consumable = None
        self.has_taken_damage = False
        
        #Abilities and items list
        self.abilities = []
        self.items = []
        self.consumables: Dict[str, Item] = {}
        self.weapons = {SWORD:None, EMERALD_CROSSBOW:None, NECROLIGHT:None}
        self.ammo = {SWORD:0, EMERALD_CROSSBOW:0, NECROLIGHT:0}
        self.currency = {GOLD_COINS:0}
        
        #Movement
        self.speed = 3.5
        self.speed_scalar = 0,0
        self.speed_vector = 0,0
        self.facing_direction = SECTOR_S

        #Dash
        self.is_dashing = False
        self.dash_timer = 0
        self.dash_cooldown_timer = DASH_COOLDOWN
        self.dash_vector = 0,0
        self.iframe_timer = 0

        #Pull
        self.pull_cooldown_timer = PULL_COOLDOWN

    #Update functions
    def update(self):
        self.increment_all_items_cooldown()
        self.update_dash()
        self.update_animation()
        self.translation_vector = [self.map_position[0],self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION,0,1]
        self.model = np.array([self.translation_vector, [0,0,0,0], scale_vector, [0,0,0,0]], np.float32).flatten()

    def update_position(self,vector):
        traveled_distance_x = 0
        traveled_distance_y = 0
        frame_travel_x = self.speed_vector[0] * t_ctrl.dt
        frame_travel_y = self.speed_vector[1] * t_ctrl.dt
        x_travel = self.speed_vector[0]
        y_travel = self.speed_vector[1]

        if abs(x_travel) > 6 and abs(x_travel) > abs(y_travel):
            proportion = y_travel/x_travel
            if x_travel > 0:
                x_travel = 6
            else:
                x_travel = -6
            y_travel = x_travel * proportion
        
        elif abs(y_travel) > 4 and abs(y_travel) > abs(x_travel):
            proportion = x_travel/y_travel
            if y_travel > 0:
                y_travel = 4
            else:
                y_travel = -4
            x_travel = y_travel * proportion

        while 1:
            if abs(frame_travel_x) - abs(traveled_distance_x) <= abs(x_travel):
                x_travel = frame_travel_x - traveled_distance_x
            if abs(frame_travel_y) - abs(traveled_distance_y) <= abs(y_travel):
                y_travel = frame_travel_y - traveled_distance_y

            traveled_distance_x += x_travel
            traveled_distance_y += y_travel

            self.map_position = self.map_position[0] + x_travel, self.map_position[1] + y_travel
            self.tile_index = util.get_tile_index(self.map_position)
            
            if self.tile_index != self.prevous_tile_index:
                self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
                self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)
                self.direct_proximity_monsters = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, MONSTER)
                self.direct_proximity_items = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, ITEM)
                self.direct_proximity_projectiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, PROJECTILE)
                entity_manager.update_far_proximity_matrices_and_lists(util.get_tile_offset(self.prevous_tile_index, self.tile_index))
                self.prevous_tile_index = self.tile_index

            self.update_colliders_position()
            collision_manager.character_vs_level_collision(self)
            if not self.is_invulnerable():
                collision_manager.player_vs_monster_movement_collision()
            collision_manager.player_vs_item_collision()
            for projectile in self.direct_proximity_projectiles:
                if projectile.launched_by == MONSTER:
                    collision_manager.projectile_vs_entity_collision(projectile)

            if not self.is_living or self.has_collided or (abs(traveled_distance_x) >= abs(frame_travel_x) and abs(traveled_distance_y) >= abs(frame_travel_y)):
                break

        if self.is_dashing and self.has_collided:
            self.end_dash()
        self.has_collided = False

    def update_colliders_position(self):
        for collider in self.entity_collider_sprites:
            collider.update_position(self.map_position)

    def update_animation(self):
        if not self.is_dead:
            self.set_character_animation_direction_indices()
            
            if self.is_living:
                self.walking_animation()
                self.texture_index[2] = 0
                self.texture_index[3] = int(self.character_walk_index[1])

                if self.is_attacking == True:
                    if self.weapons[self.selected_weapon].is_ready_to_use and (self.ammo[self.selected_weapon] > 0 or self.ammo[self.selected_weapon] == -1):
                        if self.selected_weapon in MELEE_WEAPONS:          
                            self.character_melee_attack_animation()
                        elif self.selected_weapon in RANGED_WEAPONS:
                            self.character_ranged_attack_animation()
                            self.texture_index[2] = 2
                            self.texture_index[3] = int(self.character_attack_index[1])  
                    else:
                        self.is_attacking = False

                elif self.is_in_pain == True:
                    self.character_pain_animation()
                    self.texture_index[2] = 1
                    self.texture_index[3] = 0  
            
            elif self.is_dying == True:
                self.character_death_animation()
                self.texture_index[1] = 8
                self.texture_index[2] = 0
                self.texture_index[3] = int(self.character_death_index)

            elif self.is_overkilled == True:
                self.character_overkill_animation()
                self.texture_index[1] = 9
                self.texture_index[2] = 0
                self.texture_index[3] = int(self.character_overkill_index)

            self.update_texture_no()

    def get_shadow_factor(self):
        return 1

    def update_texture_no(self):
        self.texture_no[0] = self.texture_layer(self.texture_index[1], self.texture_index[2], self.texture_index[3])

    def texture_layer(self, row, anim, frame):
        """Texture array layer for a sheet row (direction 0-7, death 8, overkill 9), animation type and frame.
        Shared by the sprite and its silhouette shadows (which pick the row the light sees)."""
        row_offset = row * 7
        col_offset = frame
        if anim == 1:
            col_offset += 4
        elif anim == 2:
            col_offset += 5

        return row_offset + col_offset

    #Getters
    def get_item_by_name(self, item_name):
        for item in self.items:
            if item.NAME is item_name:
                return item

    def get_weapon_by_name(self, item_name):
        for item in self.items:
            if item.NAME is item_name:
                return item

    #Animations
    def walking_animation(self):
        keys = pygame.key.get_pressed()
        if keys[pygame.K_s] and self.facing_southwards():
            self.character_walk_forward_animation()
        elif keys[pygame.K_w] and self.facing_northwards():
            self.character_walk_forward_animation()
        elif keys[pygame.K_a] and self.facing_westwards():
            self.character_walk_forward_animation()
        elif keys[pygame.K_d] and self.facing_eastwards():
            self.character_walk_forward_animation()
        elif keys[pygame.K_s] and self.facing_northwards():
            self.character_walk_backward_animation()
        elif keys[pygame.K_w] and self.facing_southwards():
            self.character_walk_backward_animation()
        elif keys[pygame.K_a] and self.facing_eastwards():
            self.character_walk_backward_animation()
        elif keys[pygame.K_d] and self.facing_westwards():
            self.character_walk_backward_animation()

    def character_pain_animation(self):
        if self.is_attacking or self.speed_vector[0] != 0 or self.speed_vector[1] != 0:
            self.is_in_pain = False
            self.character_pain_timer = 0
        else:
            self.character_pain_timer += 0.05 * t_ctrl.dt
            if int(self.character_pain_timer) >= 1:
                self.is_in_pain = False
                self.character_pain_timer = 0

    def character_death_animation(self):
        if self.is_overkilled == False:
            self.character_death_index += 0.1 * t_ctrl.dt
            if self.character_death_index >= 7:
                self.character_death_index = 6
                self.is_dying = False
                self.is_dead = True

    def character_overkill_animation(self):
        self.character_overkill_index += 0.1 * t_ctrl.dt
        if self.character_overkill_index >= 10:
            self.character_overkill_index = 9
            self.is_overkilled = False
            self.is_dead = True

    def character_walk_forward_animation(self):
        if self.speed_vector[0] != 0 or self.speed_vector[1] != 0:
            self.character_walk_index[1] += 0.1 * t_ctrl.dt
            if self.character_walk_index[1] >= 4:
                self.character_walk_index[1] = 0

    def character_walk_backward_animation(self):
        if self.speed_vector[0] != 0 or self.speed_vector[1] != 0:
            self.character_walk_index[1] -= 0.1 * t_ctrl.dt
            self.texture_index[2] -= 0.1 * t_ctrl.dt
            if self.character_walk_index[1] <= 0:
                self.character_walk_index[1] = 3.9

    def character_melee_attack_animation(self):
        weapon = self.weapons[self.selected_weapon]
        self.character_attack_index[1] += 0.02 * weapon.attack_speed * t_ctrl.dt
        
        if not self.has_attacked and self.character_attack_index[1] >= 1:
            self.has_attacked = True
            combat_manager.attack_monster_with_melee_attack(weapon, self.melee_damage_modifier)
        
        if self.character_attack_index[1] >= 2:
            self.is_attacking = False
            self.has_attacked = False
            self.character_attack_index[1] = 0
            self.texture_index[2] = 0
            self.weapons[self.selected_weapon].is_ready_to_use = False
            if self.ammo[weapon.NAME] != -1:
                self.ammo[weapon.NAME] -= 1
        
        if self.character_attack_index[1] != 0 or pygame.mouse.get_pressed()[0]:
            self.texture_index[2] = 2
            self.texture_index[3] = int(self.character_attack_index[1]) 

    def character_ranged_attack_animation(self):
        weapon = self.weapons[self.selected_weapon]

        if weapon.chainfire != 0 and self.character_attack_index[1] >= 1:
            self.character_attack_index[1] = 1
            if weapon.chainfire_cooldown >= weapon.chainfire_cooldown_limit:
                combat_manager.attack_monsters_with_ranged_weapon(weapon, self.ranged_damage_modifier)
                weapon.chainfire_cooldown = 0
                weapon.chainfire -= 1
            else:
                weapon.increment_chainfire_cooldown()

        elif weapon.chainfire == 0:
            self.character_attack_index[1] += 0.02 * weapon.attack_speed * t_ctrl.dt
            if self.character_attack_index[1] >= 2:
                self.is_attacking = False
                self.character_attack_index[1] = 1
                self.weapons[self.selected_weapon].is_ready_to_use = False
                if self.ammo[weapon.NAME] != -1:
                    self.ammo[weapon.NAME] -= 1

    def set_character_animation_direction_indices(self):
        for sector in SECTORS:
            if sector == self.facing_direction:
                self.texture_index[1] = sector
                self.character_walk_index[0] = sector
                self.character_attack_index[0] = sector
                self.character_pain_index = sector

    #Dash
    def can_dash(self):
        weapon_name = self.selected_weapon
        ranged_attack_in_progress = self.is_attacking and weapon_name in RANGED_WEAPONS
        return self.is_living and not self.is_dashing and self.dash_cooldown_timer >= DASH_COOLDOWN and not ranged_attack_in_progress

    def start_dash(self, ground_direction):
        """Dash along a ground-space direction (x, y up; any length). A melee swing in progress is cancelled;
        a ranged attack in progress blocks the dash (it is short and its shot bookkeeping would break)."""
        length = math.hypot(ground_direction[0], ground_direction[1])
        if length == 0 or not self.can_dash():
            return False

        if self.is_attacking:
            self.cancel_melee_attack()

        ux = ground_direction[0] / length
        uy = ground_direction[1] / length
        self.dash_vector = ux * DASH_SPEED, uy * DASH_SPEED * GROUND_SQUASH_Y
        self.is_dashing = True
        self.dash_timer = 0
        self.dash_cooldown_timer = 0
        self.iframe_timer = DASH_DURATION + IFRAME_EXTRA
        self.is_in_pain = False
        self.speed_scalar = 0,0

        #trail behind the motion: the shader lays the streak towards (sin a, cos a) in uv space (uv y up = map y up)
        trail_angle = math.degrees(math.atan2(-self.dash_vector[0], -self.dash_vector[1]))
        self.shader_effect = [1.0, 0, trail_angle, DASH_TRAIL_EFFECT]
        return True

    def update_dash(self):
        step = SECONDS_PER_FRAME * t_ctrl.dt
        if self.pull_cooldown_timer < PULL_COOLDOWN:
            self.pull_cooldown_timer += step
        if self.dash_cooldown_timer < DASH_COOLDOWN:
            self.dash_cooldown_timer += step
        if self.iframe_timer > 0:
            self.iframe_timer = max(self.iframe_timer - step, 0)
        if self.is_dashing:
            self.dash_timer += step
            if self.dash_timer >= DASH_DURATION or not self.is_living:
                self.end_dash()
            else:
                self.shader_effect[0] = 1 - (self.dash_timer / DASH_DURATION) ** 3  #trail stays strong, fades out at the end

    def end_dash(self):
        self.is_dashing = False
        self.dash_vector = 0,0
        self.speed_vector = 0,0
        self.speed_scalar = 0,0
        self.shader_effect = [0, 0, 0, 0]

    def pull(self, aim_ground_direction):
        """Pull every living monster within PULL_RANGE and PULL_ANGLE of the aim towards the hero (a light knockback,
        no damage, resistance applies). Returns True if the pull was used."""
        if not self.is_living or self.pull_cooldown_timer < PULL_COOLDOWN:
            return False
        aim_angle = math.atan2(aim_ground_direction[1], aim_ground_direction[0])
        for monster in list(entity_manager.far_proximity_character_list):
            if not monster.is_living or monster.is_summoned or monster.is_sinking:
                continue
            ground_x = monster.map_position[0] - self.map_position[0]
            ground_y = (monster.map_position[1] - self.map_position[1]) / GROUND_SQUASH_Y
            distance = math.hypot(ground_x, ground_y)
            if distance <= PULL_STOP or distance > PULL_RANGE:
                continue
            offset = math.degrees(math.atan2(ground_y, ground_x) - aim_angle)
            offset = (offset + 180) % 360 - 180
            if abs(offset) <= PULL_ANGLE:
                monster.apply_knockback((-ground_x, -ground_y * GROUND_SQUASH_Y), distance - PULL_STOP)
        self.pull_cooldown_timer = 0
        feedback.shake(feedback.SHAKE_HIT)
        return True

    def is_invulnerable(self):
        return self.iframe_timer > 0

    def reset_dash(self):
        self.end_dash()
        self.iframe_timer = 0
        self.dash_cooldown_timer = DASH_COOLDOWN
        self.pull_cooldown_timer = PULL_COOLDOWN

    def cancel_melee_attack(self):
        if self.has_attacked:
            self.weapons[self.selected_weapon].is_ready_to_use = False
        self.is_attacking = False
        self.has_attacked = False
        self.character_attack_index[1] = 0
        self.texture_index[2] = 0

    #Combat functions
    def take_damage(self, damage):
        if self.is_invulnerable():
            return
        self.health -= damage
        self.has_taken_damage = True
        feedback.hero_hit(self)

        if self.health > 0:
            self.is_in_pain = True
            sound_player.player_pain_sound.stop()
            sound_player.player_pain_sound.play()

        else:
            sound_player.player_pain_sound.stop()
            if not self.is_dying:
                sound_player.player_death_sound.play()
            self.is_living = False
            self.is_dying = True

            if -(self.maxhealth//2) >= self.health:
                sound_player.player_death_sound.stop()
                if not self.is_overkilled:
                    random.choice(sound_player.player_overkill_sounds).play()
                self.is_living = False
                self.is_dying = False
                self.is_overkilled = True

    def increment_all_items_cooldown(self):
        for weapon_name in self.weapons:
            weapon = self.weapons[weapon_name]
            if weapon and not weapon.is_ready_to_use:
                weapon.increment_item_cooldown_timer()

        for consumable_name in self.consumables:
            consumable = self.consumables[consumable_name]
            if not consumable.is_ready_to_use:
                consumable.increment_item_cooldown_timer()


    #Conditions
    def facing_southwards(self):
        if self.facing_direction == SECTOR_S or self.facing_direction == SECTOR_SE or self.facing_direction == SECTOR_SW or self.facing_direction == SECTOR_E or self.facing_direction == SECTOR_W:
            return True
        return False
    
    def facing_eastwards(self):
        if self.facing_direction == SECTOR_E or self.facing_direction == SECTOR_SE or self.facing_direction == SECTOR_NE or self.facing_direction == SECTOR_N or self.facing_direction == SECTOR_S:
            return True
        return False
    
    def facing_northwards(self):
        if self.facing_direction == SECTOR_N or self.facing_direction == SECTOR_NE or self.facing_direction == SECTOR_NW or self.facing_direction == SECTOR_E or self.facing_direction == SECTOR_W:
            return True
        return False

    def facing_westwards(self):
        if self.facing_direction == SECTOR_W or self.facing_direction == SECTOR_SW or self.facing_direction == SECTOR_NW or self.facing_direction == SECTOR_N or self.facing_direction == SECTOR_S:
            return True
        return False
