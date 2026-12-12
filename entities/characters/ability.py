import random
import numpy as np

from pygame.constants import SRCALPHA
from utilities import util
from utilities import entity_manager
from utilities import arena_manager
from utilities.constants import *
from sounds import sound_player
from utilities import t_ctrl
from utilities import elites

SUMMONER_CAP = 3  #live summons of one summoner, elite or the Iron Lich (monster imports this module)
LICH_ELITE_SUMMON_CHANCE = 0.5  #an Iron Lich summon is an elite, its tier from elites.boss_summon_tier_range(phase)
USABLE_ABILITIES_DICT = {FLYING:False, TELEPORT_BLUR: True, SUMMON_MONSTER: True}
SHADER_EFFECT_ENUM = {FLYING: 0, TELEPORT_BLUR: 1, SUMMON_MONSTER: 0}


class Ability():
    def __init__(self, owner, name):
        ABILITIES_COOLDOWN_DICT = {FLYING:0, TELEPORT_BLUR: 4 + random.choice(np.arange(0,1,0.05)), SUMMON_MONSTER: 9}

        self.monster = owner
        self.NAME = name
        self.TYPE = ABILITY

        self.use_speed = 0.5
        self.use_speed_timer = 0

        self.cooldown = ABILITIES_COOLDOWN_DICT[self.NAME]
        self.cooldown_timer = 0

        self.is_usable = USABLE_ABILITIES_DICT[self.NAME]
        self.is_ready_to_use = True
        self.is_being_used = False

        self.shader_effect = [0, 0, 0, SHADER_EFFECT_ENUM[self.NAME]]
        self.monster_current_pos = owner.map_position
        self.travel_speed = None

    #Updates
    def update(self):
        if self.is_usable:
            if self.is_being_used:
                if self.is_ready_to_use:
                    self.apply_ability_effects()
                    self.is_ready_to_use = False
                if self.NAME is TELEPORT_BLUR:
                    self.apply_blur_visual_effect()

                self.increment_use_speed_timer()
            
            elif not self.is_ready_to_use:
                self.increment_cooldown_timer()
        
    #Abilities effects
    def apply_ability_effects(self):
        if self.NAME is TELEPORT_BLUR:
            self.use_teleport_blur_ability()
            pass
        elif self.NAME is SUMMON_MONSTER:
            self.use_summon_monster_ability()

    def apply_blur_visual_effect(self):
        if self.use_speed_timer <= (self.use_speed / 2):
            self.shader_effect[0] = (int)(self.shader_effect[1]*(self.use_speed_timer / (self.use_speed / 2)))
        else:
            self.shader_effect[0] = (int)(self.shader_effect[1]*(self.use_speed - self.use_speed_timer) / (self.use_speed / 2))
        if self.shader_effect[0] == 0:
            self.shader_effect[0] = 1
        self.monster.shader_effect = list(self.shader_effect)  #a copy: the monster's slot must not alias the ability's list

    def use_teleport_blur_ability(self):
        self.monster.can_collide_with_player = False
        
        random_angle = 0
        
        distance_to_player = util.get_absolute_distance(self.monster.map_position, entity_manager.hero.map_position)
        angle_to_player = util.get_total_angle([self.monster_current_pos[0], entity_manager.hero.map_position[1]], 
                                               [entity_manager.hero.map_position[0], self.monster_current_pos[1]])
        if 300 >= distance_to_player >= 48: 
            random_angle = random.choice(range(90,271)) + angle_to_player
        elif 300 < distance_to_player or distance_to_player < 48:
            random_angle = random.choice(range(-45,46)) + angle_to_player
        self.shader_effect[2] = random_angle + 270
        self.shader_effect[1] = 30
        movement_speed = 7
        travel_speed = util.get_travel_speed(random_angle, movement_speed)
        self.travel_speed = travel_speed
        self.monster.speed_vector = travel_speed
        
        sound_player.play_ability_use_sound(self.NAME)

    def can_start(self):
        """A summoner already at SUMMONER_CAP doesn't start a summon: it teleports or attacks instead."""
        return self.NAME is not SUMMON_MONSTER or self.monster.live_summon_count() < SUMMONER_CAP

    def use_summon_monster_ability(self):
        self.summon_one()

    def summon_one(self):
        """Summon one monster unless the owner already has SUMMONER_CAP alive (the cooldown runs either way). An
        Iron Lich summon may be an elite. True if something was summoned."""
        owner = self.monster
        if owner.live_summon_count() >= SUMMONER_CAP:
            return False
        summon_name = random.choice([ETTIN,DARK_BISHOP])
        summon_monster = entity_manager.get_new_monster(summon_name)
        summon_tile = self.get_summon_tile(summon_monster)
        if not summon_tile:
            return False
        elite = None
        if owner.NAME is IRON_LICH and random.random() < LICH_ELITE_SUMMON_CHANCE:
            elite = elites.roll_elite(random.randint(*elites.boss_summon_tier_range(owner.phase)), summon_name, random)
        entity_manager.summon_new_monster(summon_name, summon_tile, summoner=owner, elite=elite)
        return True

    #Getters
    def get_summon_tile(self, summon_monster):
        idices_matrix = self.monster.direct_proximity_index_matrix
        possible_summon_tiles = []
        for row in idices_matrix:
            for cell in row:
                legal_tile = arena_manager.tile_allowed_for(self.monster, cell)  #not through a sealed arena's field
                
                for entity in entity_manager.all_entity_matrix[cell[0]][cell[1]]:
                    if entity.TYPE is ITEM and entity.NAME in [FLAME_PEDESTAL1, SCULPTURE1, STALAG_S, STALAG_L, RUBY_PEDESTAL_EMPTY]:
                        legal_tile = False
                        break
                
                if legal_tile:
                    if FLYING in summon_monster.abilities and entity_manager.level_matrix[cell[0]][cell[1]].TYPE not in WALL_LIKE:
                        possible_summon_tiles.append(cell)
                
                    elif entity_manager.level_matrix[cell[0]][cell[1]].TYPE not in IMPASSABLE_TILES:
                        possible_summon_tiles.append(cell)

        if self.monster.tile_index in possible_summon_tiles:
            possible_summon_tiles.remove(self.monster.tile_index)
        
        if not possible_summon_tiles:
            return None
        return random.choice(possible_summon_tiles)


    #Timers
    def increment_use_speed_timer(self):
        if self.use_speed_timer >= self.use_speed:
            self.is_being_used = False
            self.monster.monster_ai.is_using_ability = False
            self.use_speed_timer = 0
            if self.NAME is TELEPORT_BLUR:
                self.monster.shader_effect = [0, 0, 0, 0]
                self.monster.can_collide_with_player = True
        self.use_speed_timer += 0.02 * t_ctrl.dt

    def increment_cooldown_timer(self):
        if self.cooldown_timer >= self.cooldown:
            self.is_ready_to_use = True
            self.cooldown_timer = 0
        self.cooldown_timer += 0.02 * t_ctrl.dt