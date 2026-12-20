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
from utilities.lighting import GROUND_SQUASH
from utilities import entity_manager
from utilities import collision_manager
from utilities import feedback
from utilities import cutscene_manager
import math
from images.characters.fighter_images import *
from entities.colliders.collider import Collider
from entities.items.item import Item, WEAPON_DAMAGE_DICT, WEAPON_ATTACK_SPEED_DICT, WEAPON_ATTACK_COOLDOWN_DICT
from entities.projectiles import projectile as projectile_tuning
from utilities.run_stats import RunStats
from utilities import upgrades


IMAGE_DISPLAY_CORRECTION = 8 + 64

scale_vector = [256, 256, 1, 1]

#Ward stone (gold-shop): a bubble that absorbs the next hits from monsters, no timer, kept across floors
WARD_CHARGES = 3
TIME_EATER_SECONDS = 6.0   #an elite Time-eater's landed hit lengthens the hero's cooldowns this long
TIME_EATER_FLAT = 0.3      #s added to the dash cooldown and every owned weapon's cooldown, per stack
TIME_EATER_STACKS = 3      #at most this many at once (a new hit past the cap replaces the oldest)
WARD_FLASH_SECONDS = 0.35  #the bubble brightens for this long when it absorbs a hit (or is raised)

#Invisibility elixir (gold-shop): a cloak of INVISIBILITY_SECONDS (utilities/constants.py); monsters lose track of the hero
#(utilities/entity_manager.drop_all_aggro). The ghost look eases in and out over CLOAK_FADE_SECONDS
CLOAK_FADE_SECONDS = 0.3
CLOAK_LANTERN_DIM = 0.7   #the lantern loses this share of its intensity at full cloak
HERO_LIGHT_INTENSITY = 0.9

#Dash (right mouse, sword only): a short burst of movement, no invulnerability (hits and projectiles land during it);
#monsters and walls stop it
DASH_SPEED = 10.5         #px per frame at 60 fps, about 3x run speed (y is squashed by GROUND_SQUASH_Y)
DASH_DURATION = 0.18      #s: about 115 px of ground covered
DASH_COOLDOWN = 1.0       #s from dash start until the next dash (run stat minimum 0.5: utilities/run_stats.py)
DASH_TRAIL_EFFECT = 6     #shader effect: sharp sprite over a fading streak behind it (utilities/shader.py dashTrail)
GROUND_SQUASH_Y = GROUND_SQUASH  #on-screen foreshortening of ground y (utilities/lighting.py)
#held WSAD (d - a, w - s) -> the sector the walking hero faces
WALK_SECTORS = {(1, 0): SECTOR_E, (1, 1): SECTOR_NE, (0, 1): SECTOR_N, (-1, 1): SECTOR_NW,
                (-1, 0): SECTOR_W, (-1, -1): SECTOR_SW, (0, -1): SECTOR_S, (1, -1): SECTOR_SE}

#Sword combo: fresh LMB presses inside the window after a swing chain hit 1 -> hit 2 (faster) -> heavy finisher.
#Holding LMB keeps auto-swinging hit 1. Per step: (attack speed multiplier, damage bonus, hit arc in degrees either
#side of the aim, heavy, reach multiplier, dash-trail streak on the hero, forward step in ground px)
COMBO_STEPS = [(1.0, 0, 30, False, 1.0, False, 10),
               (1.25, 0, 30, False, 1.0, False, 12),
               (0.8, 2, 50, True, 1.15, True, 30)]
COMBO_WINDOW = 0.35       #s after a swing ends in which a fresh press continues the chain
DASH_ATTACK = (1.2, 2, 40, True, 1.3, True, 0)  #attacking out of a dash: a heavy lunge (its own slide), counts as hit 1
DASH_ATTACK_GRACE = 0.15  #s after a dash in which a fresh press still lunges
LUNGE_SPEED = 6.0         #px per frame at the lunge start, decaying to 0
LUNGE_DURATION = 0.15     #s (also the duration of a sword swing's forward step)
LIGHT_KNOCKBACK_DURATION = 0.12  #s, hero pushed by a hit (as monsters)
HEAVY_KNOCKBACK_DURATION = 0.25  #s
FOLLOWUP_AIM_ANGLE = 35   #degrees: a stunned monster this close to the aim allows a weapon-swap follow-up
FOLLOWUP_RANGE = 400      #ground px

#Charged shot (right mouse, crossbow): hold to charge (the hero glows green), release a full charge to fire a heavy
#bolt that pierces every monster in its line
CHARGE_TIME = 0.6         #s to a full charge; an earlier release cancels at no cost
PIERCE_SHOT_COST = 3      #bolts
PIERCE_DAMAGE_MULT = 3    #x (bolt damage + ranged modifier)
CHARGE_READY_PULSE = 0.25 #glow pulse depth once fully charged

#Black hole (right mouse, necrolight): a short-range ball that opens into a black hole (entities/projectiles/projectile.py)
BLACK_HOLE_COST = 3       #necro ammo; one hole at a time

#Run stats (utilities/run_stats.py): base values of the numbers in-run modifiers (upgrades, the K debug test build) change
HERO_BASE_MAX_HEALTH = 25
HERO_BASE_SPEED = 3.5
HERO_BASE_MELEE_DAMAGE_BONUS = 2
HERO_BASE_RANGED_DAMAGE_BONUS = 1
HERO_BASE_MELEE_RANGE = 75, 42  #+30% (combat-feel): hit 2 and the finisher still reach an Ettin pushed back by hit 1
FLASK_HEAL = 0.25         #fraction of max HP healed by a quartz flask (floored)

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
        self.light_intensity = HERO_LIGHT_INTENSITY  #dimmed while cloaked (update_cloak)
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
        #Run stats: maxhealth, speed, the damage modifiers and melee_range below are kept in sync with them (apply_stats)
        self.stats = self.create_run_stats()

        #General
        self.maxhealth = HERO_BASE_MAX_HEALTH
        self.health = self.maxhealth

        #Combat
        self.melee_damage_modifier = HERO_BASE_MELEE_DAMAGE_BONUS
        self.ranged_damage_modifier = HERO_BASE_RANGED_DAMAGE_BONUS
        self.x_melee_range = HERO_BASE_MELEE_RANGE[0]  #base range (the puzzle-use range); melee_range applies melee_reach
        self.y_melee_range = HERO_BASE_MELEE_RANGE[1]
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
        self.upgrade_stacks = {}  #floor upgrade card id -> stacks taken this run (utilities/upgrades.py)
        self.ward_charges = 0      #ward stone: hits from monsters it still absorbs (0 = no bubble)
        self.ward_flash = 0.0      #1 when the bubble absorbs a hit or is raised, fades over WARD_FLASH_SECONDS
        self.cloak_timer = 0       #invisibility elixir: seconds of cloak left (0 = visible)
        self.time_eater_stacks = []  #[run-stats source tag, seconds left] per Time-eater hit (eat_time)
        self.time_eater_count = 0    #numbers the tags
        self.cloak_strength = 0.0  #ghost look 0..1, eased towards 1 while cloaked and back to 0 after (rendering only)

        #Movement
        self.speed = HERO_BASE_SPEED
        self.speed_scalar = 0,0
        self.speed_vector = 0,0
        self.facing_direction = SECTOR_S  #the aim (towards the mouse); attacks use it
        self.body_direction = SECTOR_S  #where the sprite faces: the walk (WSAD), the dash, or the aim while attacking

        #Dash
        self.is_dashing = False
        self.dash_timer = 0
        self.dash_cooldown_timer = self.stats.get("dash_cooldown")
        self.dash_vector = 0,0
        self.iframe_timer = 0
        self.dash_ended_freely = False  #the last dash ran its full length (no wall/monster): walking resumes at full speed

        #Charged shot
        self.is_charging = False
        self.charge_timer = 0

        #Black hole
        self.black_hole = None  #the hero's black hole projectile (flying or open), None when free to fire

        #Combo, dash-attack lunge
        self.attack_pressed = False    #fresh LMB press this frame (set by main, consumed in update)
        self.combo_step = 0            #index into COMBO_STEPS of the swing in progress or the last one
        self.combo_window_timer = 0
        self.combo_queued = False
        self.swing = None              #parameters of the swing in progress
        self.time_since_dash = DASH_ATTACK_GRACE + 1
        self.last_dash_vector = 0,0
        self.lunge_vector = 0,0
        self.lunge_timer = 0
        self.followup_used = False     #one free swap follow-up per combo window or per new stun
        #Knockback (e.g. a black hole collapse): overrides walking, dashing and lunging while it lasts
        self.knockback_vector = 0,0
        self.knockback_timer = 0
        self.knockback_duration = LIGHT_KNOCKBACK_DURATION

    #Run stats
    def create_run_stats(self):
        hero_base = {"max_health": HERO_BASE_MAX_HEALTH, "move_speed": HERO_BASE_SPEED,
                     "melee_damage_bonus": HERO_BASE_MELEE_DAMAGE_BONUS, "ranged_damage_bonus": HERO_BASE_RANGED_DAMAGE_BONUS,
                     "melee_reach": 1.0, "flask_heal": FLASK_HEAL,
                     "dash_cooldown": DASH_COOLDOWN, "dash_duration": DASH_DURATION, "lunge_damage": 0,
                     "charge_time": CHARGE_TIME, "pierce_cost": PIERCE_SHOT_COST, "pierce_damage_mult": PIERCE_DAMAGE_MULT,
                     "black_hole_cost": BLACK_HOLE_COST, "black_hole_prefed": projectile_tuning.BLACK_HOLE_PREFED,
                     "black_hole_duration": projectile_tuning.BLACK_HOLE_DURATION,
                     "black_hole_radius": projectile_tuning.BLACK_HOLE_RADIUS,
                     #behaviour cards (floor-upgrade-choice): neutral at base, so a run with no card plays as before
                     "black_hole_bite": 0, "split_bolts": 0, "slam_blast": 0,
                     "finisher_arc": COMBO_STEPS[-1][2], "finisher_reach": COMBO_STEPS[-1][4]}
        weapon_base = {name: {"damage": WEAPON_DAMAGE_DICT[name], "attack_speed": WEAPON_ATTACK_SPEED_DICT[name],
                              "cooldown": WEAPON_ATTACK_COOLDOWN_DICT[name]} for name in HERO_WEAPONS}
        stats = RunStats(hero_base, weapon_base, on_change=self.apply_stats)
        upgrades.validate(stats)  #a card naming an unknown stat fails at launch, not on the first pick
        return stats

    def get_base_necro_shot_damage(self):
        """Damage of a necrolight ball at base stats (no upgrades): the hero's own splash and black-hole collapse hurt
        the hero by this, so damage upgrades stay pure buffs."""
        return self.stats.weapon_base[NECROLIGHT]["damage"] + self.stats.hero_base["ranged_damage_bonus"]

    def apply_stats(self):
        """Write the resolved run stats onto the attributes the game reads. Raising max HP heals a living hero by the
        amount gained (not to full: an upgrade is worth its number), lowering it clamps the health; a dead hero's
        health is left alone (a stat change never revives)."""
        old_maxhealth = self.maxhealth
        self.maxhealth = self.stats.get("max_health")
        if self.is_living:
            if self.maxhealth > old_maxhealth:
                self.health = min(self.health + self.maxhealth - old_maxhealth, self.maxhealth)
            elif self.health > self.maxhealth:
                self.health = self.maxhealth

        self.speed = self.stats.get("move_speed")
        self.melee_damage_modifier = self.stats.get("melee_damage_bonus")
        self.ranged_damage_modifier = self.stats.get("ranged_damage_bonus")
        reach = self.stats.get("melee_reach")
        self.melee_range = self.x_melee_range * reach, self.y_melee_range * reach

        #owned hero weapons (a weapon picked up later gets its values on pickup: entity_manager.give_item_to_player)
        for weapon_name in HERO_WEAPONS:
            weapon = self.weapons[weapon_name]
            if weapon:
                weapon.damage = self.stats.get_weapon(weapon_name, "damage")
                weapon.attack_speed = self.stats.get_weapon(weapon_name, "attack_speed")
                weapon.use_cooldown_limit = self.stats.get_weapon(weapon_name, "cooldown")

    #Update functions
    def update(self):
        self.increment_all_items_cooldown()
        self.update_time_eater()
        self.update_ward()
        self.update_cloak()
        self.update_dash()
        self.update_charge()
        self.update_combo()
        self.update_animation()
        self.attack_pressed = False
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
                self.prevous_tile_index = self.tile_index

            self.update_colliders_position()
            collision_manager.character_vs_level_collision(self)
            collision_manager.character_vs_arena_field(self)
            collision_manager.player_vs_monster_movement_collision()  #a dash stops at a monster (then attack to lunge)
            collision_manager.player_vs_item_collision()
            for projectile in self.direct_proximity_projectiles:
                if projectile.launched_by == MONSTER:
                    collision_manager.projectile_vs_entity_collision(projectile)

            if (not self.is_living and self.knockback_timer <= 0) or self.has_collided or (abs(traveled_distance_x) >= abs(frame_travel_x) and abs(traveled_distance_y) >= abs(frame_travel_y)):
                break

        if self.is_dashing and self.has_collided:
            self.end_dash(collided=True)
        self.has_collided = False

    def update_colliders_position(self):
        for collider in self.entity_collider_sprites:
            collider.update_position(self.map_position)

    def update_animation(self):
        if not self.is_dead:
            self.update_body_direction()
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

                elif self.is_charging:
                    self.texture_index[2] = 2  #hold the crossbow aiming pose while charging
                    self.texture_index[3] = 1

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
        return 1 - self.cloak_strength  #the cloak fades the hero's shadows out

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
        if self.swing is None:
            self.choose_next_swing()
        speed_mult, damage_bonus, arc, heavy, reach, trail, _ = self.swing
        self.character_attack_index[1] += 0.02 * weapon.attack_speed * speed_mult * t_ctrl.dt
        if trail and self.shader_effect[3] == DASH_TRAIL_EFFECT:
            self.shader_effect[0] = max(1 - self.character_attack_index[1] / 2, 0)  #streak fades over the swing
        
        if not self.has_attacked and self.character_attack_index[1] >= 1:
            self.has_attacked = True
            combat_manager.attack_monster_with_melee_attack(weapon, self.melee_damage_modifier + damage_bonus, heavy, arc, reach)
        
        if self.character_attack_index[1] >= 2:
            self.is_attacking = False
            self.has_attacked = False
            self.character_attack_index[1] = 0
            self.texture_index[2] = 0
            self.weapons[self.selected_weapon].is_ready_to_use = False
            if self.ammo[weapon.NAME] != -1:
                self.ammo[weapon.NAME] -= 1
            self.swing = None
            self.end_swing_visuals()
            if self.combo_step < len(COMBO_STEPS) - 1:
                self.combo_window_timer = COMBO_WINDOW  #a fresh press now continues the chain
                self.followup_used = False
                if self.combo_queued:
                    self.is_attacking = True  #pressed during the follow-through: the next hit starts right away
            else:
                self.reset_combo()  #the finisher ends the chain
        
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
                    self.ammo[weapon.NAME] = max(self.ammo[weapon.NAME] - 1, 0)  #never -1 (= infinite) if an alt spent ammo mid-shot

    def update_body_direction(self):
        """The sprite faces the aim while attacking or charging (so swings and shots point at the mouse), the dash
        while dashing, and otherwise the held WSAD direction while walking; standing still it keeps its last facing."""
        if not self.is_living:
            return
        if self.is_attacking or self.is_charging:
            self.body_direction = self.facing_direction
        elif self.is_dashing:
            self.body_direction = util.get_facing_direction((0, 0), self.dash_vector)
        elif self.speed_vector[0] != 0 or self.speed_vector[1] != 0:
            keys = pygame.key.get_pressed()
            held = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_w] - keys[pygame.K_s])
            if held in WALK_SECTORS:
                self.body_direction = WALK_SECTORS[held]

    def set_character_animation_direction_indices(self):
        for sector in SECTORS:
            if sector == self.body_direction:
                self.texture_index[1] = sector
                self.character_walk_index[0] = sector
                self.character_attack_index[0] = sector
                self.character_pain_index = sector

    #Dash
    def can_dash(self):
        weapon_name = self.selected_weapon
        ranged_attack_in_progress = self.is_attacking and weapon_name in RANGED_WEAPONS
        return (self.is_living and weapon_name in MELEE_WEAPONS and not self.is_dashing and self.dash_cooldown_timer >= self.stats.get("dash_cooldown")
                and not ranged_attack_in_progress)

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
        self.is_in_pain = False
        self.speed_scalar = 0,0

        #trail behind the motion: the shader lays the streak towards (sin a, cos a) in uv space (uv y up = map y up)
        trail_angle = math.degrees(math.atan2(-self.dash_vector[0], -self.dash_vector[1]))
        self.shader_effect = [1.0, 0, trail_angle, DASH_TRAIL_EFFECT]
        return True

    def update_dash(self):
        step = SECONDS_PER_FRAME * t_ctrl.dt
        self.time_since_dash += step
        dash_duration = self.stats.get("dash_duration")
        if self.dash_cooldown_timer < self.stats.get("dash_cooldown"):
            self.dash_cooldown_timer += step
        if self.iframe_timer > 0:
            self.iframe_timer = max(self.iframe_timer - step, 0)
        if self.is_dashing:
            self.dash_timer += step
            if self.dash_timer >= dash_duration or not self.is_living:
                self.end_dash()
            else:
                self.shader_effect[0] = 1 - (self.dash_timer / dash_duration) ** 3  #trail stays strong, fades out at the end

    def end_dash(self, collided=False):
        if self.is_dashing:
            self.last_dash_vector = self.dash_vector
            self.time_since_dash = 0
            self.dash_ended_freely = not collided
        self.is_dashing = False
        self.dash_vector = 0,0
        self.speed_vector = 0,0
        self.speed_scalar = 0,0
        self.shader_effect = [0, 0, 0, 0]

    #Charged shot
    def start_charge(self):
        if (not self.is_living or self.is_charging or self.selected_weapon != EMERALD_CROSSBOW or self.is_attacking
                or self.ammo[EMERALD_CROSSBOW] < self.stats.get("pierce_cost")):
            return False
        self.is_charging = True
        self.charge_timer = 0
        self.is_in_pain = False
        return True

    def update_charge(self):
        if not self.is_charging:
            return
        if not self.is_living or self.selected_weapon != EMERALD_CROSSBOW:
            self.cancel_charge()  #death (take_damage never resets the dash state) or a weapon switch / swap follow-up
            return
        charge_time = self.stats.get("charge_time")
        self.charge_timer = min(self.charge_timer + SECONDS_PER_FRAME * t_ctrl.dt, charge_time)
        glow = self.charge_timer / charge_time
        if self.charge_timer >= charge_time:
            glow = 1 - CHARGE_READY_PULSE * (0.5 + 0.5 * math.sin(pygame.time.get_ticks() * 0.012))  #ready: pulses
        self.color[1] = glow

    def release_charge(self):
        """RMB released: fire the piercing bolt if fully charged (and no LMB shot is mid-animation), else cancel."""
        if not self.is_charging:
            return False
        fully_charged = self.charge_timer >= self.stats.get("charge_time")
        pierce_cost = self.stats.get("pierce_cost")
        self.cancel_charge()
        ranged_attack_in_progress = self.is_attacking and self.selected_weapon in RANGED_WEAPONS
        if (not fully_charged or not self.is_living or ranged_attack_in_progress
                or self.ammo[EMERALD_CROSSBOW] < pierce_cost):
            return False
        self.ammo[EMERALD_CROSSBOW] -= pierce_cost
        combat_manager.launch_alt_projectile(PIERCING_BOLT, self.weapons[EMERALD_CROSSBOW], self.stats.get("pierce_damage_mult"))
        feedback.shake(feedback.SHAKE_HIT)  #recoil
        return True

    def cancel_charge(self):
        self.is_charging = False
        self.charge_timer = 0
        self.color[1] = 0

    #Black hole
    def fire_black_hole(self):
        """RMB with the necrolight: costs black_hole_cost ammo (run stat), one hole at a time, not while an LMB shot is mid-animation
        (its ammo would be spent after ours). Fails silently."""
        if self.black_hole is not None and not self.black_hole.is_active_black_hole():
            self.black_hole = None
        if (not self.is_living or self.selected_weapon != NECROLIGHT or self.black_hole is not None or self.is_attacking
                or self.ammo[NECROLIGHT] < self.stats.get("black_hole_cost")):
            return False
        self.ammo[NECROLIGHT] -= self.stats.get("black_hole_cost")
        self.black_hole = combat_manager.launch_alt_projectile(BLACK_HOLE_BALL, self.weapons[NECROLIGHT], 1)
        return True

    #Combo
    def update_combo(self):
        step = SECONDS_PER_FRAME * t_ctrl.dt
        if self.lunge_timer > 0:
            self.lunge_timer = max(self.lunge_timer - step, 0)
        if self.knockback_timer > 0:
            self.knockback_timer = max(self.knockback_timer - step, 0)
        if self.attack_pressed and (self.combo_window_timer > 0 or (self.is_attacking and self.has_attacked)):
            self.combo_queued = True  #a press during the swing's follow-through or in the window continues the chain
        if self.combo_window_timer > 0 and not self.is_attacking:
            self.combo_window_timer -= step
            if self.combo_window_timer <= 0:
                self.reset_combo()

    def reset_combo(self):
        self.combo_step = 0
        self.combo_window_timer = 0
        self.combo_queued = False
        self.end_swing_visuals()

    def end_swing_visuals(self):
        if self.shader_effect[3] == DASH_TRAIL_EFFECT and not self.is_dashing:
            self.shader_effect = [0, 0, 0, 0]

    def start_swing(self, params):
        self.swing = params
        if params[6] > 0:
            self.step_forward(params[6])
        if params[5]:
            #streak behind the swing, along the facing direction (sectors run counter-clockwise from east, y up)
            angle = math.radians(self.facing_direction * 45)
            motion = math.cos(angle), math.sin(angle) * GROUND_SQUASH_Y
            self.shader_effect = [1.0, 0, math.degrees(math.atan2(-motion[0], -motion[1])), DASH_TRAIL_EFFECT]

    def choose_next_swing(self):
        """At the start of a sword swing: the next combo hit if a press was queued in time, else hit 1."""
        if self.combo_queued and self.combo_step < len(COMBO_STEPS) - 1 and self.combo_window_timer > 0:
            self.combo_step += 1
        else:
            self.combo_step = 0
        self.combo_queued = False
        self.combo_window_timer = 0
        params = COMBO_STEPS[self.combo_step]
        if self.combo_step == len(COMBO_STEPS) - 1:
            #the finisher's arc and reach are run stats (Wide finisher card); the dash attack keeps its own
            params = (params[0], params[1], self.stats.get("finisher_arc"), params[3],
                      self.stats.get("finisher_reach"), params[5], params[6])
        self.start_swing(params)

    def step_forward(self, distance):
        """A sword swing carries the hero `distance` ground px towards its facing over LUNGE_DURATION (the lunge
        movement, so walls and monsters stop it)."""
        angle = math.radians(self.facing_direction * 45)  #sectors run counter-clockwise from east, y up
        initial_speed = 2 * distance / (LUNGE_DURATION * 60)  #linear decay to 0 covers `distance`
        self.lunge_vector = math.cos(angle) * initial_speed, math.sin(angle) * initial_speed * GROUND_SQUASH_Y
        self.lunge_timer = LUNGE_DURATION

    def can_dash_attack(self):
        return (self.is_living and self.selected_weapon in MELEE_WEAPONS and self.weapons[self.selected_weapon].is_ready_to_use
                and (self.is_dashing or self.time_since_dash <= DASH_ATTACK_GRACE))

    def start_dash_attack(self):
        """Attack out of a dash: the dash ends in a short forward slide with a heavy, wider swing (combo hit 1)."""
        direction = self.dash_vector if self.is_dashing else self.last_dash_vector
        self.end_dash()
        self.dash_ended_freely = False  #the lunge, not walking, follows a dash-attack
        length = math.hypot(direction[0], direction[1]) or 1
        self.lunge_vector = direction[0] / length * LUNGE_SPEED, direction[1] / length * LUNGE_SPEED
        self.lunge_timer = LUNGE_DURATION
        self.is_in_pain = False
        self.is_attacking = True
        self.has_attacked = False
        self.character_attack_index[1] = 0
        self.combo_step = 0
        self.combo_queued = False
        self.combo_window_timer = 0
        lunge_damage = DASH_ATTACK[1] + self.stats.get("lunge_damage")  #Long dash card
        self.start_swing(DASH_ATTACK[:1] + (lunge_damage,) + DASH_ATTACK[2:])

    def apply_knockback(self, direction, distance, heavy=False):
        """Push the hero along a map-space direction (any length) by `distance` ground px, decaying to 0 like a monster
        knockback. It cuts a dash or lunge short; a heavy push also cancels a melee swing. A hero the hit just killed
        (dying or overkilled) still flies: the body slides during the death animation."""
        if self.is_dead:
            return
        ground_x = direction[0]
        ground_y = direction[1] / GROUND_SQUASH_Y
        length = math.hypot(ground_x, ground_y)
        if length == 0:
            return
        duration = HEAVY_KNOCKBACK_DURATION if heavy else LIGHT_KNOCKBACK_DURATION
        initial_speed = 2 * distance / (duration * 60)  #linear decay to 0 covers `distance` over `duration`
        self.knockback_vector = ground_x / length * initial_speed, ground_y / length * initial_speed * GROUND_SQUASH_Y
        self.knockback_duration = duration
        self.knockback_timer = duration
        self.end_dash(collided=True)  #no free flow into walking afterwards
        self.lunge_timer = 0
        if heavy and self.is_attacking and self.selected_weapon in MELEE_WEAPONS:
            self.cancel_melee_attack()

    def get_knockback_vector(self):
        decay = self.knockback_timer / self.knockback_duration
        return self.knockback_vector[0] * decay, self.knockback_vector[1] * decay

    def get_lunge_vector(self):
        decay = self.lunge_timer / LUNGE_DURATION
        return self.lunge_vector[0] * decay, self.lunge_vector[1] * decay

    def can_follow_up(self):
        """A weapon swap fires at once during the combo window, or when a stunned monster is near the aim. Not while a
        ranged attack is in progress: its shot bookkeeping (ammo, cooldown) would be left half done."""
        if self.followup_used or (self.is_attacking and self.selected_weapon in RANGED_WEAPONS):
            return False
        return self.combo_window_timer > 0 or self.stunned_monster_in_aim()

    def stunned_monster_in_aim(self):
        aim_angle = math.radians(self.facing_direction * 45)
        for monster in entity_manager.near_characters:
            if not getattr(monster, "is_stunned", False) or not monster.is_living:
                continue
            ground_x = monster.map_position[0] - self.map_position[0]
            ground_y = (monster.map_position[1] - self.map_position[1]) / GROUND_SQUASH_Y
            if math.hypot(ground_x, ground_y) > FOLLOWUP_RANGE:
                continue
            offset = (math.degrees(math.atan2(ground_y, ground_x) - aim_angle) + 180) % 360 - 180
            if abs(offset) <= FOLLOWUP_AIM_ANGLE + 22.5:  #facing is snapped to 45 degree sectors
                return True
        return False

    def follow_up_with(self, weapon_name):
        """Swap to a ranged weapon and fire it immediately (once, ignoring its cooldown)."""
        if self.is_attacking and self.selected_weapon in MELEE_WEAPONS:
            self.cancel_melee_attack()
        self.reset_combo()
        self.followup_used = True  #spent until a new combo window opens or a monster is newly stunned
        self.selected_weapon = weapon_name
        self.weapons[weapon_name].make_ready()
        self.character_attack_index[1] = 1
        self.is_in_pain = False
        self.is_attacking = True

    def is_invulnerable(self):
        """Invulnerability frames. The dash no longer grants any (floor-upgrade-choice), so nothing sets them today;
        the checks stay for a future source."""
        return self.iframe_timer > 0

    def reset_dash(self):
        self.end_dash()
        self.cancel_charge()
        self.dash_ended_freely = False
        self.swing = None  #a swing cut short by death must not carry its (e.g. heavy) parameters past a resurrect
        self.followup_used = False
        self.reset_combo()
        self.lunge_timer = 0
        self.knockback_timer = 0
        self.iframe_timer = 0
        self.dash_cooldown_timer = self.stats.get("dash_cooldown")

    def cancel_melee_attack(self):
        if self.has_attacked:
            self.weapons[self.selected_weapon].is_ready_to_use = False
        self.is_attacking = False
        self.has_attacked = False
        self.character_attack_index[1] = 0
        self.texture_index[2] = 0
        self.swing = None
        self.end_swing_visuals()

    #Combat functions
    def take_damage(self, damage, from_monster=True):
        """from_monster: False for the hero's own damage (black hole collapse, necrolight splash), which the ward
        stone lets through."""
        if self.is_invulnerable():
            return
        if from_monster and self.ward_charges > 0:
            #the ward absorbs the hit: no health loss, no pain stagger, the combo goes on (a push that comes with the
            #hit is applied by the caller as usual)
            self.ward_charges -= 1
            self.ward_flash = 1.0
            sound_player.play_ward_absorb_sound()
            return
        self.health -= damage
        self.has_taken_damage = True
        feedback.hero_hit(self, damage)
        self.reset_combo()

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

    #Elite Time-eater
    def eat_time(self):
        """A Time-eater's hit landed: +TIME_EATER_FLAT s on the dash cooldown and each owned weapon's cooldown for
        TIME_EATER_SECONDS (run-stat modifiers under the tag time_eater:<n>), at most TIME_EATER_STACKS at once."""
        if len(self.time_eater_stacks) >= TIME_EATER_STACKS:
            self.stats.remove_source(self.time_eater_stacks.pop(0)[0])
        self.time_eater_count += 1
        source = f"time_eater:{self.time_eater_count}"
        self.stats.add_modifier(source, "dash_cooldown", flat=TIME_EATER_FLAT)
        for weapon_name in HERO_WEAPONS:
            if self.weapons[weapon_name]:
                self.stats.add_modifier(source, "cooldown", weapon=weapon_name, flat=TIME_EATER_FLAT)
        self.time_eater_stacks.append([source, TIME_EATER_SECONDS])

    def update_time_eater(self):
        for stack in list(self.time_eater_stacks):
            stack[1] -= SECONDS_PER_FRAME * t_ctrl.dt
            if stack[1] <= 0:
                self.time_eater_stacks.remove(stack)
                self.stats.remove_source(stack[0])

    def clear_time_eater(self):
        """The floor ends: every Time-eater stack goes."""
        for source, _ in self.time_eater_stacks:
            self.stats.remove_source(source)
        self.time_eater_stacks = []

    #Ward stone
    def raise_ward(self):
        """Using a ward stone: the bubble absorbs the next WARD_CHARGES hits (another stone refills it, never stacks)."""
        self.ward_charges = WARD_CHARGES
        self.ward_flash = 1.0

    def update_ward(self):
        if self.ward_flash > 0:
            self.ward_flash = max(self.ward_flash - SECONDS_PER_FRAME * t_ctrl.dt / WARD_FLASH_SECONDS, 0.0)

    #Invisibility elixir
    def is_cloaked(self):
        return self.cloak_timer > 0

    def start_cloak(self):
        """Drinking the elixir (entity_manager resets the monsters first): INVISIBILITY_SECONDS of cloak; another elixir
        restarts the timer."""
        self.cloak_timer = INVISIBILITY_SECONDS

    def break_cloak(self, silent=False):
        """End the cloak (an attack, pickup, contact, thunder stone, floor exit or the timer). Does nothing when not
        cloaked. Monsters keep searching until they see the hero again."""
        if self.cloak_timer <= 0:
            return
        self.cloak_timer = 0
        if not silent:
            sound_player.play_cloak_end_sound()

    def update_cloak(self):
        step = SECONDS_PER_FRAME * t_ctrl.dt
        if self.cloak_timer > 0 and not cutscene_manager.playing_cutscene:
            self.cloak_timer -= step
            if self.cloak_timer <= 0:
                self.cloak_timer = 0  #ran out
                sound_player.play_cloak_end_sound()
        target = 1.0 if self.is_cloaked() else 0.0
        fade = step / CLOAK_FADE_SECONDS
        if self.cloak_strength < target:
            self.cloak_strength = min(self.cloak_strength + fade, target)
        elif self.cloak_strength > target:
            self.cloak_strength = max(self.cloak_strength - fade, target)
        self.light_intensity = HERO_LIGHT_INTENSITY * (1 - CLOAK_LANTERN_DIM * self.cloak_strength)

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
        if self.body_direction == SECTOR_S or self.body_direction == SECTOR_SE or self.body_direction == SECTOR_SW or self.body_direction == SECTOR_E or self.body_direction == SECTOR_W:
            return True
        return False
    
    def facing_eastwards(self):
        if self.body_direction == SECTOR_E or self.body_direction == SECTOR_SE or self.body_direction == SECTOR_NE or self.body_direction == SECTOR_N or self.body_direction == SECTOR_S:
            return True
        return False
    
    def facing_northwards(self):
        if self.body_direction == SECTOR_N or self.body_direction == SECTOR_NE or self.body_direction == SECTOR_NW or self.body_direction == SECTOR_E or self.body_direction == SECTOR_W:
            return True
        return False

    def facing_westwards(self):
        if self.body_direction == SECTOR_W or self.body_direction == SECTOR_SW or self.body_direction == SECTOR_NW or self.body_direction == SECTOR_N or self.body_direction == SECTOR_S:
            return True
        return False
