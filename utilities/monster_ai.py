import random
from utilities import util
from utilities import pathfinder
from utilities import level_painter
from utilities import entity_manager
from utilities import arena_manager
from utilities import t_ctrl
from utilities.constants import *

#Chasing (is_roaming with the hero in sight): it walks a held direction, so it re-aims at the hero often; a long hold
#walked it far past a hero who had moved (Ettin 2.4 px/frame: 10 s is ~30 tiles)
ROAM_REAIM_INTERVAL = (0.6, 1.8)  #timer units (0.02 per frame at 60 fps: 1.2 per second)
ROAM_MAX_OFF_SECTORS = 2          #facing more than 90 degrees away from the hero: re-aim at once
PATH_TARGET_DRIFT = 3             #tiles: the hero this far from where its path ends drops the path

class Ai:
    def __init__(self,owner, pathfinding_matrix, tile_index):
        self.monster = owner

        self.direction_change_decision_timer = 0
        self.direction_change_decision_timer_limit = 5
        
        self.monster_path_follow_dir_change_timer = 0
        self.monster_path_follow_dir_change_timer_limit = 0.5

        self.pathfinding_prepare_timer = 0
        self.pathfinding_prepare_timer_limit = 4

        self.attack_decision_timer = 0

        self.los_emision_timer = 0
        self.los_emision_timer_limit = 1

        self.waking_up_timer = 0
        self.waking_up_timer_limit = 0.5

        self.pathfinder = pathfinder.Pathfinder(pathfinding_matrix, tile_index)
        self.next_tile_pos_x = 0
        self.next_tile_pos_y = 0
        self.is_idle = True
        self.is_waking_up = False
        self.is_roaming = False
        self.is_path_finding = False
        self.is_following_path = False
        self.is_avoiding_obstacle = False
        self.is_doing_diagonal_avoidance = False
        self.is_on_final_approach = False
        self.is_using_ability = False
        self.is_searching = False  #lost the hero (invisibility elixir): wanders until it sees the hero again
        self.path_finding_is_ready = True
        self.obstacle_sector = None
        self.avoidance_direction_sector = None
    
    #Movement directional change timer
    def increment_direction_change_decision_timer(self):
        self.direction_change_decision_timer += 0.02 * t_ctrl.dt
        if self.direction_change_decision_timer >= self.direction_change_decision_timer_limit:
            self.direction_change()
            self.direction_change_decision_timer = 0
            if self.is_roaming:
                self.direction_change_decision_timer_limit = random.uniform(*ROAM_REAIM_INTERVAL)

    def keep_chase_on_hero(self):
        """Chasing a visible hero: a held direction pointing away from the hero (it moved past, or a sidestep) is
        dropped at once instead of walked to the end of its hold."""
        if self.is_idle or not self.is_roaming or self.is_following_path or self.is_path_finding or self.hero_is_hidden():
            return
        to_hero = util.get_facing_direction(self.monster.map_position, entity_manager.hero.map_position)
        off = abs(self.monster.facing_direction - to_hero) % 8
        if min(off, 8 - off) > ROAM_MAX_OFF_SECTORS:
            self.monster.facing_direction = to_hero
            self.direction_change_decision_timer = 0
            self.direction_change_decision_timer_limit = random.uniform(*ROAM_REAIM_INTERVAL)

    def path_target_drifted(self):
        """The path leads to where the hero was when it was found; the hero has since moved well away from there."""
        if not self.pathfinder.path or self.hero_is_hidden():
            return False
        end_col, end_row = self.pathfinder.path[-1][0], self.pathfinder.path[-1][1]
        hero_row, hero_col = entity_manager.hero.tile_index
        return max(abs(hero_row - end_row), abs(hero_col - end_col)) > PATH_TARGET_DRIFT

    def increment_path_follow_dir_change_timer(self):
        if len(self.pathfinder.path) > 0:
            if self.monster_path_follow_dir_change_timer >= self.monster_path_follow_dir_change_timer_limit:
                self.monster_path_follow_dir_change_timer = 0
                self.monster.facing_direction = util.get_facing_direction(self.monster.map_position,(self.next_tile_pos_x,self.next_tile_pos_y))
                self.monster.set_speed_vector()
            else:
                self.monster_path_follow_dir_change_timer += 0.02 * t_ctrl.dt
        else:
            self.end_pathfinding()

    def increment_pathfinding_prepare_timer(self):
        if not self.path_finding_is_ready:
            self.pathfinding_prepare_timer += 0.02 * t_ctrl.dt
        if self.pathfinding_prepare_timer >= self.pathfinding_prepare_timer_limit:
            self.path_finding_is_ready = True
            self.pathfinding_prepare_timer = 0

    def hero_is_hidden(self):
        """Searching, or the hero is cloaked: nothing hero-aware (facing, pathfinding, avoidance sides, attacks)."""
        return self.is_searching or entity_manager.hero.is_cloaked()

    def direction_change(self):
        if self.is_idle:
            decision = random.choice(range(8))
            self.monster.facing_direction = SECTORS[decision]

        elif self.hero_is_hidden():
            #wandering: a random direction, never the hero's; an obstacle being avoided is forgotten (is_roaming again,
            #so the next change comes after a random while)
            self.monster.facing_direction = SECTORS[random.choice(range(8))]
            self.reset_obstacle_avoidance_flags()

        elif self.is_roaming:
            decision = random.choice(range(8))
            if decision == 0:
                if self.monster.facing_direction+2 == 8:
                    self.monster.facing_direction = SECTORS[0]
                elif self.monster.facing_direction+2 == 9:
                    self.monster.facing_direction = SECTORS[1]
                else:
                    self.monster.facing_direction = SECTORS[self.monster.facing_direction+random.choice([-2,2])]
            
            elif decision == 1:
                self.monster.facing_direction = SECTORS[self.monster.facing_direction-2]
            else:
                self.monster.facing_direction = util.get_facing_direction(self.monster.map_position,entity_manager.hero.map_position)
        
        elif self.is_avoiding_obstacle == True and self.avoidance_direction_sector == None:
            self.change_to_parallel_direction()
        
        elif self.is_doing_diagonal_avoidance == False:
            self.change_to_diagonal_direction()
            self.is_doing_diagonal_avoidance = True

        elif self.is_on_final_approach == False:
            self.monster.facing_direction = util.get_facing_direction(self.monster.map_position,entity_manager.hero.map_position)
            self.is_on_final_approach = True
        else:
            self.reset_obstacle_avoidance_flags()

    #Obstacle avoidance logic
    def avoid_obstacle(self,sector):
        self.end_pathfinding()
        self.reset_obstacle_avoidance_flags()
        self.is_roaming = False
        self.direction_change_decision_timer_limit = 1
        self.direction_change_decision_timer = 0
        self.is_avoiding_obstacle = True
        self.obstacle_sector = sector
        if sector == SECTOR_N:
            self.monster.facing_direction = SECTOR_S
        elif sector == SECTOR_S:
            self.monster.facing_direction = SECTOR_N
        elif sector == SECTOR_E:
            self.monster.facing_direction = SECTOR_W
        elif sector == SECTOR_W:
            self.monster.facing_direction = SECTOR_E
        elif sector == SECTOR_NE:
            self.monster.facing_direction = SECTOR_SW
        elif sector == SECTOR_SW:
            self.monster.facing_direction = SECTOR_NE
        elif sector == SECTOR_SE:
            self.monster.facing_direction = SECTOR_NW
        elif sector == SECTOR_NW:
            self.monster.facing_direction = SECTOR_SE

    def change_to_parallel_direction(self):
            if self.obstacle_sector == SECTOR_N or self.obstacle_sector == SECTOR_S:
                self.set_avoidance_direction_sector(vertical=True)
            elif self.obstacle_sector == SECTOR_E or self.obstacle_sector == SECTOR_W:
                self.set_avoidance_direction_sector(horizontal=True)
            elif self.obstacle_sector == SECTOR_NE or self.obstacle_sector == SECTOR_SW:
                self.set_avoidance_direction_sector(diagonal_sw_ne=True)
            elif self.obstacle_sector == SECTOR_NW or self.obstacle_sector == SECTOR_SE:
                self.set_avoidance_direction_sector(diagonal_se_nw=True)

            self.monster.facing_direction = self.avoidance_direction_sector
            self.direction_change_decision_timer_limit = 1

    def set_avoidance_direction_sector(self, horizontal = False, vertical = False, diagonal_sw_ne = False, diagonal_se_nw = False):
        player_direction_angle = util.get_total_angle(self.monster.map_position, entity_manager.hero.map_position)
        if self.hero_is_hidden():
            player_direction_angle = random.uniform(0, 360)  #wandering: either side, not the hero's
        if horizontal:
            if 180 > int(player_direction_angle) >= 0:
                self.avoidance_direction_sector = SECTOR_N
            else:
                self.avoidance_direction_sector = SECTOR_S
        elif vertical:
            if 90 > int(player_direction_angle) or 270 <= player_direction_angle:
                self.avoidance_direction_sector = SECTOR_E
            else:
                self.avoidance_direction_sector = SECTOR_W
        elif diagonal_sw_ne:
            if 34.25 < int(player_direction_angle) <= 214.25:
                self.avoidance_direction_sector = SECTOR_NW
            else:
                self.avoidance_direction_sector = SECTOR_SE
        elif diagonal_se_nw:
            if 325.75 < int(player_direction_angle) or 145.75 >= player_direction_angle:
                self.avoidance_direction_sector = SECTOR_NE
            else:
                self.avoidance_direction_sector = SECTOR_SW

    def change_to_diagonal_direction(self):
            if self.obstacle_sector == SECTOR_N and self.avoidance_direction_sector == SECTOR_E:
                self.monster.facing_direction = SECTOR_NE
            elif self.obstacle_sector == SECTOR_N and self.avoidance_direction_sector == SECTOR_W:
                self.monster.facing_direction = SECTOR_NW
            elif self.obstacle_sector == SECTOR_S and self.avoidance_direction_sector == SECTOR_E:
                self.monster.facing_direction = SECTOR_SE
            elif self.obstacle_sector == SECTOR_S and self.avoidance_direction_sector == SECTOR_W:
                self.monster.facing_direction = SECTOR_SW
            elif self.obstacle_sector == SECTOR_E and self.avoidance_direction_sector == SECTOR_N:
                self.monster.facing_direction = SECTOR_NE
            elif self.obstacle_sector == SECTOR_E and self.avoidance_direction_sector == SECTOR_S:
                self.monster.facing_direction = SECTOR_SE
            elif self.obstacle_sector == SECTOR_W and self.avoidance_direction_sector == SECTOR_N:
                self.monster.facing_direction = SECTOR_NW
            elif self.obstacle_sector == SECTOR_W and self.avoidance_direction_sector == SECTOR_S:
                self.monster.facing_direction = SECTOR_SW
    
    def initialize_monster_path_finding(self):
        self.reset_obstacle_avoidance_flags()
        self.is_path_finding = True
        self.path_finding_is_ready = False
        self.monster_path_follow_dir_change_timer = 0

    def change_to_next_point_direction(self):
        if self.path_target_drifted():
            self.end_pathfinding()  #walks at the hero again; a wall in the way finds a fresh path
            return
        if self.monster_reached_point_destination():
            self.pathfinder.path.remove(self.pathfinder.path[0])
            if self.pathfinder.path:
                self.next_tile_pos_x = entity_manager.level_matrix[self.pathfinder.path[0][1]][self.pathfinder.path[0][0]].map_position[0]
                self.next_tile_pos_y = entity_manager.level_matrix[self.pathfinder.path[0][1]][self.pathfinder.path[0][0]].map_position[1]
        self.increment_path_follow_dir_change_timer()

    def reset_obstacle_avoidance_flags(self):
        self.is_avoiding_obstacle = False
        self.obstacle_sector = None
        self.avoidance_direction_sector = None
        self.is_doing_diagonal_avoidance = False
        self.is_on_final_approach = False
        self.is_roaming = True

    def end_pathfinding(self):
        self.is_path_finding = False
        self.is_following_path = False
        self.is_roaming = True

    def monster_reached_point_destination(self):
        if self.next_tile_pos_x-level_painter.TILE_SIZE[X]//2 <= self.monster.map_position[0] <= self.next_tile_pos_x+level_painter.TILE_SIZE[X]//2 and self.next_tile_pos_y-level_painter.TILE_SIZE[Y]//2 < self.monster.map_position[1] <= self.next_tile_pos_y+level_painter.TILE_SIZE[Y]//2:
            return True
        return False

    #Combat decisions
    def monster_can_melee_attack_player(self):
        if entity_manager.hero.is_cloaked():
            return False
        if entity_manager.hero.is_living == True and self.monster.weapons[self.monster.selected_weapon].attack_type is MELEE:
            
            if self.monster.is_preparing_attack or self.monster.is_attacking:
                return True

            elif arena_manager.is_shut_out(self.monster):
                return False  #the hero is behind a sealed arena's field
            
            else:
                monster_map_pos = self.monster.map_position
                hero_map_pos = entity_manager.hero.map_position
                melee_range = self.monster.melee_range
                hero_size = entity_manager.hero.size
            
                if util.elipses_intersect(monster_map_pos,hero_map_pos,melee_range,hero_size):
                        return True
        return False

    def monster_can_range_attack_player(self):
        if entity_manager.hero.is_cloaked():
            return False
        if entity_manager.hero.is_living == True and self.monster.weapons[self.monster.selected_weapon].attack_type is RANGED:
            
            if self.monster.is_preparing_attack or self.monster.is_attacking:
                return True
            
            else:
                if util.monster_has_line_of_sight(self.monster.map_position):
                    return True
        return False

    def use_ability_if_able(self):
        abilities = self.monster.abilities

        if not self.is_using_ability:
            for ability in abilities:
                if abilities[ability] and abilities[ability].is_usable and abilities[ability].is_ready_to_use and abilities[ability].can_start():
                    self.is_using_ability = True
                    abilities[ability].is_being_used = True
                    break

    #Combat decisions timer
    def increment_attack_decision_timer(self):
        #the wind-up (telegraph): seconds per monster (monster.WINDUP_DICT), shown by its tell before the strike
        if self.monster.guard_is_turning():
            return  #Bulwark: it turns to face the hero first, so it never strikes with its sprite turned away
        self.attack_decision_timer += 0.01667 * t_ctrl.dt
        if self.attack_decision_timer >= self.monster.windup:
            self.monster.is_preparing_attack = False
            self.monster.is_attacking = True
            self.monster.attack_can_be_interrupted = True
            self.attack_decision_timer = 0

    def increment_los_emmision_timer(self):
        self.los_emision_timer += 0.02 * t_ctrl.dt
        if self.los_emision_timer >= self.los_emision_timer_limit:
            self.monster.emit_los_particle_and_wake_up_if_player_is_seen()
            self.los_emision_timer = 0

    def increment_waking_up_timer(self):
        self.waking_up_timer += 0.02 * t_ctrl.dt
        if self.waking_up_timer >= self.waking_up_timer_limit:
            self.waking_up_timer = 0  #a searching monster can wake again later (it used to wake only once)
            self.is_waking_up = False
            self.is_idle = False
            self.is_roaming = True
            #seen the hero: no longer searching. A wake-up that ends under the cloak (e.g. a bolt fired before drinking
            #hit it) can't have seen the hero: it searches instead
            self.is_searching = entity_manager.hero.is_cloaked()
            if not self.is_searching:
                self.monster.facing_direction = util.get_facing_direction(self.monster.map_position, entity_manager.hero.map_position)
            self.direction_change_decision_timer = 0