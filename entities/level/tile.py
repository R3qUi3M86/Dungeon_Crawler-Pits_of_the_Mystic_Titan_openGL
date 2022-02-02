import pygame
import random
import math
import pyrr
from utilities import instance_renderer
from entities.level.level import *
from entities.colliders.collider import Collider
from images.level.cave_images import *
from images.misc.colliders import *
from utilities.constants import *
from utilities import level_painter
from utilities import entity_manager
from utilities import util
from utilities import t_ctrl

scale_matrix = pyrr.matrix44.create_from_scale(pyrr.Vector3([48, 48, 1]))

class Tile(pygame.sprite.Sprite):
    def __init__(self,type,tile_index,size,vicinity_matrix, wall_mode = HIDDEN):
        super().__init__()
        self.TYPE = type
        self.tile_index = tile_index
        self.map_position = int(self.tile_index[1] * level_painter.TILE_SIZE[X]+level_painter.TILE_SIZE[X]//2), int(((level_painter.level_y_size - 1) - self.tile_index[0]) * level_painter.TILE_SIZE[Y] + level_painter.TILE_SIZE[Y]//2)
        self.position = round(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0],2), round(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1],2)
        self.size = size
        self.vicinity_matrix = vicinity_matrix
        self.passable = self.get_passable()
        self.wall_mode = wall_mode

        self.animation_timer = 0
        self.animation_timer_limit = 0

        ###Graphics buffer variables###
        self.color = [1,1,1,1]
        self.texture_index = [4,17]
        self.z_offset = 10
        self.alpha_thresh = 0
        self.model = scale_matrix.flatten()
        
        ###Object ID###
        self.id = -1
        
        self.is_convex = False
        self.is_hiding_player_prim = False
        self.is_hiding_player_sec = False
        self.is_hiding_player_tert = False
        self.is_exit_tile = False
        self.is_animated = False
        self.image_unscaled = self.get_tile_image()
        self.image = pygame.transform.scale(self.image_unscaled, size)
        if self.wall_mode is SECONDARY_OVERLAY and self.image is not empty_tile_image:
            self.alpha_image1 = self.image.convert_alpha()
            self.alpha_image1.set_alpha(150)
            self.alpha_image2 = self.image.convert_alpha()
            self.alpha_image2.set_alpha(185)
            self.alpha_image3 = self.image.convert_alpha()
            self.alpha_image3.set_alpha(220)
        
        self.cluster_x_y = self.get_cluster_x_y()
        self.rect = self.image.get_rect(center = (self.map_position))
        self.disp_rect = self.image.get_rect(center = (self.position))

        if wall_mode == HIDDEN:
            self.tile_collider = Collider(self.map_position, self.id, self.TYPE, image=self.get_collider_img())

    # def update(self):
    #     if self.image_unscaled in blue_water_images or self.image_unscaled in lava_images:
    #         if self.animation_timer >= self.animation_timer_limit:
    #             if self.image_unscaled in blue_water_images:
    #                 self.texture_index = random.choice([[2,11],[2,12],[2,13],[2,14]])
    #                 instance_renderer.update_tile_temp_instance_buffer(self, instance_renderer.REMOVE)
    #                 instance_renderer.update_tile_temp_instance_buffer(self, instance_renderer.ADD)
    #                 instance_renderer.update_tile_instance_buffer(instance_renderer.BASE_TILES)
    #                 instance_renderer.merge_tile_buffers()
    #                 self.image_unscaled = random.choice(blue_water_images)
    #             elif self.image_unscaled in lava_images:
    #                 self.texture_index = random.choice([[4,0],[4,1],[4,2],[4,3],[4,4],[4,5],[4,6],[4,7],[4,8],[4,9],[4,10],[4,11]])
    #                 instance_renderer.update_tile_temp_instance_buffer(self, instance_renderer.REMOVE)
    #                 instance_renderer.update_tile_temp_instance_buffer(self, instance_renderer.ADD)
    #                 instance_renderer.update_tile_instance_buffer(instance_renderer.BASE_TILES)
    #                 instance_renderer.merge_tile_buffers()
    #                 self.image_unscaled = random.choice(lava_images)
                
    #             tile_size = self.image.get_size()
    #             self.image = pygame.transform.scale(self.image_unscaled, tile_size)
    #             self.animation_timer_limit = 1+random.choice([0.1,0.2,0.3,0.4])
    #             self.animation_timer = 0
    #         self.animation_timer += 0.02*t_ctrl.dt


    # def update_position(self):
    #     self.position = math.floor(self.map_position[0] - entity_manager.hero.map_position[0] + player_position[0]), math.floor(self.map_position[1] - entity_manager.hero.map_position[1] + player_position[1])
    #     self.disp_rect.center = self.position

    ###############
    ### Getters ###
    ###############
    #General
    def get_tile_image(self):
        if self.wall_mode is HIDDEN:
            if self.TYPE in PASSABLE_TILES:
                
                if self.TYPE is FLOOR:
                    if self.vicinity_matrix[0][1] != ENTRANCE:
                        if random.choice(range(10)) > 0:
                            self.texture_index = random.choice([[3,0],[3,1],[3,2],[3,3]])
                            return random.choice(floor_tile_images)
                        else:
                            self.texture_index = random.choice([[2,3],[2,4],[2,5],[2,6],[2,7],[2,8]])
                            return random.choice(debree_tile_images)
                    else:
                        if self.vicinity_matrix[0][0] != ENTRANCE:
                            self.texture_index = [2,0]
                            return floor_tile_entrance_images[0]
                        elif self.vicinity_matrix[0][2] != ENTRANCE:
                            self.texture_index = [2,2]
                            return floor_tile_entrance_images[2]
                        else:
                            self.texture_index = [2,1]
                            return floor_tile_entrance_images[1]
                
                elif self.TYPE is SIMPLE_CRACK:
                    self.texture_index = random.choice([[3,7],[3,8]])
                    return random.choice(simple_crack_images)

                elif self.TYPE is CORNER_CRACK:
                    if self.top_left_corner_crack():
                        self.texture_index = [2,9]
                        return corner_crack_images[0][0]
                    elif self.top_right_corner_crack():
                        self.texture_index = [2,10]
                        return corner_crack_images[0][1]
                    elif self.bottom_left_corner_crack():
                        self.texture_index = [3,9]
                        return corner_crack_images[1][0]
                    elif self.bottom_right_corner_crack():
                        self.texture_index = [3,10]
                        return corner_crack_images[1][1]
            
            elif self.TYPE in IMPASSABLE_TILES:
                
                if self.TYPE is FLOOR_PIT:
                    self.texture_index = random.choice([[3,4],[3,5],[3,6]])
                    return random.choice(pit_tile_images)
                
                elif self.TYPE in LIQUIDS:
                    if self.deep_liquid():
                        self.is_animated = True
                        if self.TYPE is WATER:
                            self.texture_index = random.choice([[2,11],[2,12],[2,13],[2,14]])
                            return random.choice(blue_water_images)
                        else:
                            self.texture_index = random.choice([[4,0],[4,1],[4,2],[4,3],[4,4],[4,5],[4,6],[4,7],[4,8],[4,9],[4,10],[4,11]])
                            return random.choice(lava_images)

                    if self.liquid_under_wall_middle():
                        if self.TYPE is WATER:
                            self.texture_index = random.choice([[3,12],[3,13]])
                            return random.choice(blue_water_under_wall_images)
                        else:
                            self.is_animated = True
                            self.texture_index = random.choice([[4,0],[4,1],[4,2],[4,3],[4,4],[4,5],[4,6],[4,7],[4,8],[4,9],[4,10],[4,11]])
                            return random.choice(lava_images)

                    elif self.liquid_under_wall_left():
                        if self.TYPE is WATER:
                            self.texture_index = [3,11]
                            return blue_water_under_wall_left
                        else:
                            self.is_animated = True
                            self.texture_index = random.choice([[4,0],[4,1],[4,2],[4,3],[4,4],[4,5],[4,6],[4,7],[4,8],[4,9],[4,10],[4,11]])
                            return random.choice(lava_images)

                    elif self.liquid_under_wall_right():
                        if self.TYPE is WATER:
                            self.texture_index = [3,14]
                            return blue_water_under_wall_right
                        else:
                            self.is_animated = True
                            self.texture_index = random.choice([[4,0],[4,1],[4,2],[4,3],[4,4],[4,5],[4,6],[4,7],[4,8],[4,9],[4,10],[4,11]])
                            return random.choice(lava_images)

                    elif self.liquid_top_left_convex():
                        self.is_convex = True
                        if self.TYPE is WATER:
                            self.texture_index = [0,14]
                            return blue_water_border_top_left_convex
                        else:
                            self.texture_index = [0,18]
                            return lava_border_top_left_convex

                    elif self.liquid_top_right_convex():
                        self.is_convex = True
                        if self.TYPE is WATER:
                            self.texture_index = [0,15]
                            return blue_water_border_top_right_convex
                        else:
                            self.texture_index = [0,19]
                            return lava_border_top_right_convex

                    elif self.liquid_bottom_left_convex():
                        self.is_convex = True
                        if self.TYPE is WATER:
                            self.texture_index = [1,14]
                            return blue_water_border_bottom_left_convex
                        else:
                            self.texture_index = [1,18]
                            return lava_border_bottom_left_convex

                    elif self.liquid_bottom_right_convex():
                        self.is_convex = True
                        if self.TYPE is WATER:
                            self.texture_index = [1,15]
                            return blue_water_border_bottom_right_convex
                        else:
                            self.texture_index = [1,19]
                            return lava_border_bottom_right_convex

                    elif self.left_liquid_border():
                        if self.TYPE is WATER:
                            self.texture_index = [3,19]
                            return blue_water_border_left
                        else:
                            self.texture_index = [4,14]
                            return lava_border_left                      

                    elif self.right_liquid_border():
                        if self.TYPE is WATER:
                            self.texture_index = [2,19]
                            return blue_water_border_right
                        else:
                            self.texture_index = [4,15]
                            return lava_border_right                       

                    elif self.top_liquid_border():
                        if self.TYPE is WATER:
                            self.texture_index = random.choice([[3,15],[3,16],[3,17],[3,18]])
                            return random.choice(blue_water_border_top_images)
                        else:
                            self.texture_index = [4,16]
                            return random.choice(lava_border_top_images)                          

                    elif self.bottom_liquid_border():
                        if self.TYPE is WATER:
                            self.texture_index = random.choice([[2,15],[2,16],[2,17],[2,18]])
                            return random.choice(blue_water_border_bottom_images)
                        else:
                            self.texture_index = random.choice([[4,12],[4,13]])
                            return random.choice(lava_border_bottom_images)                          

                    elif self.liquid_top_left_concave():
                        if self.TYPE is WATER:
                            self.texture_index = [0,12]
                            return blue_water_border_top_left_concave
                        else:
                            self.texture_index = [0,16]
                            return lava_border_top_left_concave                     

                    elif self.liquid_top_right_concave():
                        if self.TYPE is WATER:
                            self.texture_index = [0,13]
                            return blue_water_border_top_right_concave
                        else:
                            self.texture_index = [0,17]
                            return lava_border_top_right_concave                        

                    elif self.liquid_bottom_left_concave():
                        if self.TYPE is WATER:
                            self.texture_index = [1,12]
                            return blue_water_border_bottom_left_concave
                        else:
                            self.texture_index = [1,16]
                            return lava_border_bottom_left_concave                      

                    elif self.liquid_bottom_right_concave():
                        if self.TYPE is WATER:
                            self.texture_index = [1,13]
                            return blue_water_border_bottom_right_concave
                        else:
                            self.texture_index = [1,17]
                            return lava_border_bottom_right_concave                      

                    else:
                        return blank
                
                elif self.TYPE is WALL:
                    if self.bottom_lower_wall_section():
                        return self.get_bottom_lower_wall_hidden_section_image()
                    elif self.side_wall_hidden_section() and not self.wall_section_concave_hidden():
                        return self.get_side_wall_hidden_section_image()
                    elif self.top_wall_section():
                        return self.get_top_wall_hidden_section_image()
                    elif self.wall_section_concave_hidden():
                        return self.get_side_wall_hidden_concave_image()
                        
                    else:
                        return blank

                elif self.TYPE is ENTRANCE:
                    return self.get_level_entrance_hidden_image()

                elif self.TYPE is EXIT:
                    return self.get_level_exit_hidden_image()
                
                else:
                    return blank
        
        elif self.wall_mode is PRIMARY_OVERLAY:
            self.z_offset = 15
            if self.TYPE is WALL:
                if self.bottom_lower_wall_section():
                    if self.vicinity_matrix[1][0] not in WALL_LIKE:
                        self.texture_index = [4,18]
                        return wall_corner_bottom_left_lower_overlay
                    elif self.vicinity_matrix[1][2] not in WALL_LIKE:
                        self.texture_index = [4,19]
                        return wall_corner_bottom_right_lower_overlay
                    else:
                        self.texture_index = random.choice([[5,18],[5,19]])
                        return random.choice(wall_bottom_lower_overlay)
                
                elif self.bottom_middle_wall_section():
                    if self.vicinity_matrix[0][1] not in WALL_LIKE:
                        if self.vicinity_matrix[1][0] not in WALL_LIKE or self.vicinity_matrix[2][0] not in WALL_LIKE:
                            self.texture_index = [5,14]
                            return wall_bottom_middle_left_primary
                        elif self.vicinity_matrix[1][2] not in WALL_LIKE or self.vicinity_matrix[2][2] not in WALL_LIKE:
                            self.texture_index = [5,17]
                            return wall_bottom_middle_right_primary
                        else:
                            self.texture_index = random.choice([[5,15],[5,16]])
                            return random.choice(wall_bottom_middle_primary_overlay)
                    else:
                        if self.vicinity_matrix[1][0] not in WALL_LIKE or self.vicinity_matrix[2][0] not in WALL_LIKE: 
                            self.texture_index = [5,14]
                            return wall_bottom_middle_left_overlay
                        elif self.vicinity_matrix[1][2] not in WALL_LIKE or self.vicinity_matrix[2][2] not in WALL_LIKE:
                            self.texture_index = [5,17]
                            return wall_bottom_middle_right_overlay
                        else:
                            self.texture_index = random.choice([[5,15],[5,16]])
                            return random.choice(wall_bottom_middle_overlay)
                
                elif self.bottom_upper_wall_section():
                    if self.vicinity_matrix[2][1] in WALL_LIKE and self.TYPE is WALL:
                        if self.bottom_upper_left_corner_section():
                            if self.vicinity_matrix[0][1] not in WALL_LIKE:
                                self.texture_index = [6,4]
                                return wall_bottom_left_upper_primary
                            else:
                                self.texture_index = [6,4]
                                return wall_bottom_left_upper_overlay
                        elif self.bottom_upper_right_corner_section():
                            if self.vicinity_matrix[0][1] not in WALL_LIKE:
                                self.texture_index = [6,11]
                                return wall_bottom_right_upper_primary
                            else:
                                self.texture_index = [6,11]
                                return wall_bottom_right_upper_overlay
                        else:
                            self.texture_index = random.choice([[6,5],[6,6],[6,7],[6,8],[6,9],[6,10]])
                            return random.choice(wall_bottom_upper_primary)
                    else:
                        return empty_tile_image

                elif self.side_wall_primary_section():
                    return self.get_side_wall_primary_image()
                
                elif self.side_wall_concave_section():
                    return self.get_side_wall_concave_primary_image()

                else:
                    return empty_tile_image

            elif self.TYPE is ENTRANCE:
                return self.get_level_entrance_primary_image()

            elif self.TYPE is EXIT:
                return self.get_level_exit_primary_image()
            
            else:
                return empty_tile_image
        
        elif self.wall_mode is SECONDARY_OVERLAY:
            if self.bottom_middle_wall_section() and self.TYPE is not ENTRANCE and self.TYPE is not EXIT:
                self.z_offset = 20
                if self.vicinity_matrix[1][0] not in WALL_LIKE or self.vicinity_matrix[2][0] not in WALL_LIKE and self.vicinity_matrix[2][1] not in LIQUIDS:
                    self.texture_index = [5,14]
                    return wall_bottom_middle_left_secondary
                elif self.vicinity_matrix[1][2] not in WALL_LIKE or self.vicinity_matrix[2][2] not in WALL_LIKE and self.vicinity_matrix[2][1] not in LIQUIDS:
                    self.texture_index = [5,17]
                    return wall_bottom_middle_right_secondary
                else:
                    if entity_manager.primary_wall_sprites_matrix[self.tile_index[0]][self.tile_index[1]].image_unscaled is wall_bottom_middle_primary_01 or entity_manager.primary_wall_sprites_matrix[self.tile_index[0]][self.tile_index[1]].image_unscaled is wall_bottom_middle_overlay_01 and self.vicinity_matrix[2][1] not in LIQUIDS:
                        self.texture_index = [5,15]
                        return wall_bottom_middle_secondary_01
                    else:
                        self.texture_index = [5,16]
                        return wall_bottom_middle_secondary_02

            self.z_offset = 2500
            if self.bottom_upper_wall_section():
                if self.vicinity_matrix[2][1] in WALL_LIKE:
                    if self.bottom_upper_left_corner_section():
                        self.texture_index = [6,4]
                        return wall_bottom_left_upper_overlay
                    elif self.bottom_upper_right_corner_section():
                        self.texture_index = [6,11]
                        return wall_bottom_right_upper_overlay
                    else:
                        self.texture_index = random.choice([[6,5],[6,6],[6,7],[6,8],[6,9],[6,10]])
                        return random.choice(wall_bottom_upper_overlay)
                else:
                    return empty_tile_image
            
            elif self.top_wall_section_overlay():
                grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                if grid_two_squares_south_left not in WALL_LIKE:
                    self.texture_index = [5,0]
                    return wall_top_left_convex_overlay
                elif grid_two_squares_south_right not in WALL_LIKE:
                    self.texture_index = [5,3]
                    return wall_top_right_convex_overlay
                else:
                    self.texture_index = random.choice([[5,1],[5,2]])
                    return random.choice(wall_top_overlay)

            elif self.top_wall_bottom_concave_section_overlay():
                if self.vicinity_matrix[2][0] is not WALL:
                    self.texture_index = [6,13]
                    return wall_corner_lower_right_concave_overlay
                elif self.vicinity_matrix[2][2] is not WALL:
                    self.texture_index = [6,12]
                    return wall_corner_lower_left_concave_overlay

            elif self.upper_wall_top_concave_section_overlay():
                if self.tile_index[1] == 0:
                    grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                    if grid_three_squares_south_right not in WALL_LIKE:
                        self.texture_index = [5,12]
                        return wall_top_left_concave_hidden

                elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
                    grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                    if grid_three_squares_south_left not in WALL_LIKE:
                        self.texture_index = [5,13]
                        return wall_top_right_concave_hidden

                else:
                    grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                    grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                    if grid_three_squares_south_left not in WALL_LIKE:
                        self.texture_index = [5,13]
                        return wall_top_right_concave_hidden
                    elif grid_three_squares_south_right not in WALL_LIKE:
                        self.texture_index = [5,12]
                        return wall_top_left_concave_hidden
            
            elif self.side_wall_overlay() and (self.TYPE is WALL or self.TYPE in PASSABLE_TILES or self.TYPE in LIQUIDS):
                if self.tile_index[1] == 0:
                    grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                    grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                    if self.vicinity_matrix[2][2] not in WALL_LIKE or grid_two_squares_south_right not in WALL_LIKE or grid_three_squares_south_right not in WALL_LIKE:
                        self.texture_index = random.choice([[5,9],[5,10],[5,11]])
                        return random.choice(wall_right)
                    else:
                        self.texture_index = [4,17]
                        return blank

                elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
                    grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                    grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                    if self.vicinity_matrix[2][0] not in WALL_LIKE or grid_two_squares_south_left not in WALL_LIKE or grid_three_squares_south_left not in WALL_LIKE:
                        self.texture_index = random.choice([[5,4],[5,5],[5,6]])
                        return random.choice(wall_left)
                    else:
                        self.texture_index = [4,17]
                        return blank
                else:
                    grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                    grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                    grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                    grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                    
                    if self.vicinity_matrix[2][2] not in WALL_LIKE or grid_two_squares_south_right not in WALL_LIKE or grid_three_squares_south_right not in WALL_LIKE:
                        self.texture_index = random.choice([[5,9],[5,10],[5,11]])
                        return random.choice(wall_right)
                    elif self.vicinity_matrix[2][0] not in WALL_LIKE or grid_two_squares_south_left not in WALL_LIKE or grid_three_squares_south_left not in WALL_LIKE:
                        self.texture_index = random.choice([[5,4],[5,5],[5,6]])
                        return random.choice(wall_left)
                    else:
                        self.texture_index = [4,17]
                        return blank    
            
            elif self.full_wall_overlay():
                self.texture_index = [4,17]
                return blank

            else:
                return empty_tile_image
        
        else:
            self.texture_index = [4,17]
            return blank

    def get_collider_img(self):
        if self.passable == True:
            return empty_tile_image
        else:
            if self.TYPE in IMPASSABLE_TILES:
                if self.TYPE is FLOOR_PIT:
                    return floor_pit_collider
                
                elif self.TYPE in LIQUIDS:
                    if self.image_unscaled in [blue_water_border_right, lava_border_right]:
                        return liquid_border_right_collider
                    elif self.image_unscaled in [blue_water_border_left, lava_border_left]:
                        return liquid_border_left_collider
                    elif self.image_unscaled in blue_water_border_top_images or self.image_unscaled in lava_border_top_images:
                        return liquid_border_top_collider
                    elif self.image_unscaled in blue_water_border_bottom_images or self.image_unscaled in lava_border_bottom_images:
                        return liquid_border_bottom_collider
                    elif self.image_unscaled in blue_water_border_convex_images[0] or self.image_unscaled in blue_water_border_convex_images[1] or self.image_unscaled in lava_border_convex_images[0] or self.image_unscaled in lava_border_convex_images[1]:
                        return liquid_border_convex_colliders[self.cluster_x_y[0]][self.cluster_x_y[1]]
                    elif self.image_unscaled in blue_water_border_concave_images[0] or self.image_unscaled in blue_water_border_concave_images[1] or self.image_unscaled in lava_border_concave_images[0] or self.image_unscaled in lava_border_concave_images[1]:
                        return liquid_border_concave_colliders[self.cluster_x_y[0]][self.cluster_x_y[1]]
                    else:
                        return level_tile_collider
                
                elif self.TYPE is WALL:
                    if self.image_unscaled in wall_bottom_lower_hidden or self.image_unscaled in [wall_corner_bottom_lower_left_water_bottom_border_hidden, wall_corner_bottom_lower_right_water_bottom_border_hidden, wall_corner_bottom_lower_left_lava_bottom_border_hidden, wall_corner_bottom_lower_right_lava_bottom_border_hidden]:
                        return wall_bottom_mid_floor_collider
                    elif self.image_unscaled is wall_corner_bottom_lower_left_hidden:
                        return wall_corner_bottom_left_floor_collider
                    elif self.image_unscaled is wall_corner_bottom_lower_right_hidden:
                        return wall_corner_bottom_right_floor_collider
                    elif self.image_unscaled in [wall_corner_bottom_lower_left_water_left_border_hidden, wall_corner_bottom_lower_left_lava_left_border_hidden]:
                        return wall_corner_bottom_left_water_left_border_collider
                    elif self.image_unscaled in [wall_corner_bottom_lower_right_water_right_border_hidden, wall_corner_bottom_lower_right_lava_right_border_hidden]:
                        return wall_corner_bottom_right_water_right_border_collider
                    elif self.image_unscaled in [wall_corner_bottom_lower_left_water_top_border_hidden, wall_corner_bottom_lower_left_lava_top_border_hidden]:
                        return small_collider_top_left
                    elif self.image_unscaled in [wall_corner_bottom_lower_right_water_top_border_hidden, wall_corner_bottom_lower_right_lava_top_border_hidden]:
                        return small_collider_top_right
                    elif self.image_unscaled in [wall_corner_bottom_lower_left_floor_convex_hidden, wall_bottom_lower_left_water_border_hidden, wall_corner_bottom_lower_right_water_left_border_hidden, wall_corner_bottom_lower_left_lava_floor_convex_hidden, wall_bottom_lower_left_lava_border_hidden, wall_corner_bottom_lower_right_lava_left_border_hidden]:
                        return small_collider_bottom_left
                    elif self.image_unscaled in [wall_corner_bottom_lower_right_floor_convex_hidden, wall_corner_bottom_lower_left_water_right_border_hidden, wall_bottom_lower_right_water_border_hidden, wall_corner_bottom_lower_right_lava_floor_convex_hidden, wall_corner_bottom_lower_left_lava_right_border_hidden, wall_bottom_lower_right_lava_border_hidden]:
                        return small_collider_bottom_right
                    elif self.image_unscaled in [wall_corner_bottom_lower_right_water_convex_hidden, wall_corner_bottom_lower_right_lava_convex_hidden]:
                        return small_dual_collider_ne_sw
                    elif self.image_unscaled in [wall_corner_bottom_lower_left_water_convex_hidden, wall_corner_bottom_lower_left_lava_convex_hidden]:
                        return small_dual_collider_nw_se
                    elif self.image_unscaled in wall_left:
                        return wall_left_collider
                    elif self.image_unscaled in wall_right:
                        return wall_right_collider
                    elif self.image_unscaled in wall_top_floor or self.image_unscaled in [wall_top_left_convex_water_top_border, wall_top_right_convex_water_top_border, wall_top_left_convex_lava_top_border, wall_top_right_convex_lava_top_border]:
                        return wall_top_floor_collider
                    elif self.image_unscaled is wall_top_left_convex_floor:
                        return wall_top_left_convex_floor_collider
                    elif self.image_unscaled is wall_top_right_convex_floor:
                        return wall_top_right_convex_floor_collider
                    elif self.image_unscaled in [wall_top_left_convex_water_left_border, wall_top_left_convex_lava_left_border]:
                        return wall_top_left_convex_water_left_border_collider
                    elif self.image_unscaled in [wall_top_right_convex_water_right_border, wall_top_right_convex_lava_right_border]:
                        return wall_top_right_convex_water_right_border_collider
                    elif self.image_unscaled in [wall_top_left_convex_water_floor_convex, wall_top_right_convex_water_left_border, wall_top_water_left_border, wall_top_left_convex_lava_floor_convex, wall_top_right_convex_lava_left_border, wall_top_lava_left_border]:
                        return wall_top_small_left_collider
                    elif self.image_unscaled in [wall_top_left_convex_water_right_border, wall_top_right_convex_water_floor_convex, wall_top_water_right_border, wall_top_left_convex_lava_right_border, wall_top_right_convex_lava_floor_convex, wall_top_lava_right_border]:
                        return wall_top_small_right_collider
                    elif self.image_unscaled in [wall_top_left_convex_water_convex, wall_top_left_convex_lava_convex]:
                        return wall_top_left_convex_water_convex_collider
                    elif self.image_unscaled in [wall_top_right_convex_water_convex, wall_top_right_convex_lava_convex]:
                        return wall_top_right_convex_water_convex_collider
                    else:         
                        return level_tile_collider
                elif self.TYPE in [ENTRANCE, EXIT]:
                    return wall_bottom_mid_floor_collider
                else:         
                    return level_tile_collider

    #Wall image getters
    def get_bottom_lower_wall_hidden_section_image(self):
        ### Middle
        if self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            if self.vicinity_matrix[2][1] not in LIQUIDS:
                self.texture_index = random.choice([[11,18],[11,19]])
                return random.choice(wall_bottom_lower_hidden)
            else:
                if self.vicinity_matrix[2][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[2][1] is WATER:
                        self.texture_index = [10,7]
                        return wall_bottom_lower_left_water_border_hidden
                    else:
                        self.texture_index = [11,7]
                        return wall_bottom_lower_left_lava_border_hidden
                
                elif self.vicinity_matrix[2][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[2][1] is WATER:
                        self.texture_index = [10,10]
                        return wall_bottom_lower_right_water_border_hidden
                    else:
                        self.texture_index = [10,11]
                        return wall_bottom_lower_right_lava_border_hidden

                else:
                    if self.vicinity_matrix[2][1] is WATER:
                        self.texture_index = random.choice([[10,8],[10,9]])
                        return random.choice(wall_bottom_lower_water_hidden)
                    else:
                        self.texture_index = random.choice([[11,8],[11,9]])
                        return random.choice(wall_bottom_lower_lava_hidden)
        
        ### Corners
        #Normal
        elif self.vicinity_matrix[1][0] in FLOOR_LIKE and (self.vicinity_matrix[2][1] in FLOOR_LIKE or self.vicinity_matrix[2][2] in FLOOR_LIKE):
            self.texture_index = [10,18]
            return wall_corner_bottom_lower_left_hidden
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE and (self.vicinity_matrix[2][1] in FLOOR_LIKE or self.vicinity_matrix[2][0] in FLOOR_LIKE):
            self.texture_index = [10,19]
            return wall_corner_bottom_lower_right_hidden
        
        #Water
        #Lower left corner
        elif self.vicinity_matrix[1][0] is WATER and self.vicinity_matrix[2][1] is WATER:
            if self.vicinity_matrix[0][0] is WATER and (self.vicinity_matrix[2][2] is WATER or self.vicinity_matrix[2][2] in WALL_LIKE):
                if self.vicinity_matrix[2][0] is WATER or self.vicinity_matrix[2][0] is WALL:
                    self.texture_index = [10,0]
                    return wall_corner_bottom_lower_left_water_concave_hidden
                elif self.vicinity_matrix[2][0] in FLOOR_LIKE:
                    self.texture_index = [10,1]
                    return wall_corner_bottom_lower_left_floor_convex_hidden
            
            elif self.vicinity_matrix[0][0] is WATER and self.vicinity_matrix[2][2] in FLOOR_LIKE:
                self.texture_index = [10,5]
                return wall_corner_bottom_lower_left_water_right_border_hidden
            elif (self.vicinity_matrix[2][2] is WATER or self.vicinity_matrix[2][2] in WALL_LIKE) and self.vicinity_matrix[0][0] in FLOOR_LIKE:
                self.texture_index = [10,6]
                return wall_corner_bottom_lower_left_water_top_border_hidden

            elif self.vicinity_matrix[0][0] in FLOOR_LIKE and self.vicinity_matrix[2][2] in FLOOR_LIKE:
                self.texture_index = [10,2]
                return wall_corner_bottom_lower_left_water_convex_hidden
            elif self.vicinity_matrix[2][0] is WATER and (self.vicinity_matrix[0][0] in WALL_LIKE or self.vicinity_matrix[0][0] is WATER) and (self.vicinity_matrix[2][2] in WALL_LIKE or self.vicinity_matrix[2][2] is WATER):
                self.texture_index = [10,0]
                return wall_corner_bottom_lower_left_water_concave_hidden

        elif self.vicinity_matrix[2][0] in FLOOR_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            if self.vicinity_matrix[1][0] is WATER:
                self.texture_index = [10,3]
                return wall_corner_bottom_lower_left_water_bottom_border_hidden
            elif self.vicinity_matrix[2][1] is WATER:
                self.texture_index = [10,4]
                return wall_corner_bottom_lower_left_water_left_border_hidden
        elif self.vicinity_matrix[1][0] in FLOOR_LIKE:
            if self.vicinity_matrix[2][2] is WATER or self.vicinity_matrix[2][2] in WALL_LIKE:
                self.texture_index = [10,4]
                return wall_corner_bottom_lower_left_water_left_border_hidden
            elif self.vicinity_matrix[2][0] is WATER:
                self.texture_index = [10,5]
                return wall_corner_bottom_lower_left_water_right_border_hidden
        elif self.vicinity_matrix[1][0] is WATER and self.vicinity_matrix[2][0] is WATER and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            if self.vicinity_matrix[0][0] not in FLOOR_LIKE:
                self.texture_index = [10,3]
                return wall_corner_bottom_lower_left_water_bottom_border_hidden
            else:
                self.texture_index = [10,18]
                return wall_corner_bottom_lower_left_hidden

        #Lower right corner
        elif self.vicinity_matrix[1][2] is WATER and self.vicinity_matrix[2][1] is WATER:
            if self.vicinity_matrix[0][2] is WATER and (self.vicinity_matrix[2][0] is WATER or self.vicinity_matrix[2][0] in WALL_LIKE):
                if self.vicinity_matrix[2][2] is WATER or self.vicinity_matrix[2][2] is WALL:
                    self.texture_index = [10,17]
                    return wall_corner_bottom_lower_right_water_concave_hidden
                elif self.vicinity_matrix[2][2] in FLOOR_LIKE:
                    self.texture_index = [10,16]
                    return wall_corner_bottom_lower_right_floor_convex_hidden
            
            elif self.vicinity_matrix[0][2] is WATER and self.vicinity_matrix[2][0] in FLOOR_LIKE:
                self.texture_index = [10,12]
                return wall_corner_bottom_lower_right_water_left_border_hidden
            elif (self.vicinity_matrix[2][0] is WATER or self.vicinity_matrix[2][0] in WALL_LIKE) and self.vicinity_matrix[0][2] in FLOOR_LIKE:
                self.texture_index = [10,11]
                return wall_corner_bottom_lower_right_water_top_border_hidden

            elif self.vicinity_matrix[0][2] in FLOOR_LIKE and self.vicinity_matrix[2][0] in FLOOR_LIKE:
                self.texture_index = [10,15]
                return wall_corner_bottom_lower_right_water_convex_hidden
            elif self.vicinity_matrix[2][2] is WATER and (self.vicinity_matrix[0][2] in WALL_LIKE or self.vicinity_matrix[0][2] is WATER) and (self.vicinity_matrix[2][0] in WALL_LIKE or self.vicinity_matrix[2][0] is WATER):
                self.texture_index = [10,17]
                return wall_corner_bottom_lower_right_water_concave_hidden

        elif self.vicinity_matrix[2][2] in FLOOR_LIKE and self.vicinity_matrix[1][0] in WALL_LIKE:
            if self.vicinity_matrix[1][2] is WATER:
                self.texture_index = [10,14]
                return wall_corner_bottom_lower_right_water_bottom_border_hidden
            elif self.vicinity_matrix[2][1] is WATER:
                self.texture_index = [10,13]
                return wall_corner_bottom_lower_right_water_right_border_hidden
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE:
            if self.vicinity_matrix[2][2] is WATER:
                self.texture_index = [10,13]
                return wall_corner_bottom_lower_right_water_right_border_hidden
            elif self.vicinity_matrix[2][0] is WATER or self.vicinity_matrix[2][0] in WALL_LIKE:
                self.texture_index = [10,12]
                return wall_corner_bottom_lower_right_water_left_border_hidden
        elif self.vicinity_matrix[1][2] is WATER and self.vicinity_matrix[2][2] is WATER and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            if self.vicinity_matrix[0][2] not in FLOOR_LIKE:
                self.texture_index = [10,14]
                return wall_corner_bottom_lower_right_water_bottom_border_hidden
            else: 
                self.texture_index = [10,19]
                return wall_corner_bottom_lower_right_hidden

        #Lava
        #Lower left corner
        elif self.vicinity_matrix[1][0] is LAVA and self.vicinity_matrix[2][1] is LAVA:
            if self.vicinity_matrix[0][0] is LAVA and (self.vicinity_matrix[2][2] is LAVA or self.vicinity_matrix[2][2] in WALL_LIKE):
                if self.vicinity_matrix[2][0] is LAVA or self.vicinity_matrix[2][0] is WALL:
                    self.texture_index = [11,0]
                    return wall_corner_bottom_lower_left_lava_concave_hidden
                elif self.vicinity_matrix[2][0] in FLOOR_LIKE:
                    self.texture_index = [11,1]
                    return wall_corner_bottom_lower_left_floor_convex_hidden
            
            elif self.vicinity_matrix[0][0] is LAVA and self.vicinity_matrix[2][2] in FLOOR_LIKE:
                self.texture_index = [11,5]
                return wall_corner_bottom_lower_left_lava_right_border_hidden
            elif (self.vicinity_matrix[2][2] is LAVA or self.vicinity_matrix[2][2] in WALL_LIKE) and self.vicinity_matrix[0][0] in FLOOR_LIKE:
                self.texture_index = [11,6]
                return wall_corner_bottom_lower_left_lava_top_border_hidden

            elif self.vicinity_matrix[0][0] in FLOOR_LIKE and self.vicinity_matrix[2][2] in FLOOR_LIKE:
                self.texture_index = [11,2]
                return wall_corner_bottom_lower_left_lava_convex_hidden
            elif self.vicinity_matrix[2][0] is LAVA and (self.vicinity_matrix[0][0] in WALL_LIKE or self.vicinity_matrix[0][0] is LAVA) and (self.vicinity_matrix[2][2] in WALL_LIKE or self.vicinity_matrix[2][2] is LAVA):
                self.texture_index = [11,0]
                return wall_corner_bottom_lower_left_lava_concave_hidden

        elif self.vicinity_matrix[2][0] in FLOOR_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            if self.vicinity_matrix[1][0] is LAVA:
                self.texture_index = [11,3]
                return wall_corner_bottom_lower_left_lava_bottom_border_hidden
            elif self.vicinity_matrix[2][1] is LAVA:
                self.texture_index = [11,4]
                return wall_corner_bottom_lower_left_lava_left_border_hidden
        elif self.vicinity_matrix[1][0] in FLOOR_LIKE:
            if self.vicinity_matrix[2][2] is LAVA or self.vicinity_matrix[2][2] in WALL_LIKE:
                self.texture_index = [11,4]
                return wall_corner_bottom_lower_left_lava_left_border_hidden
            elif self.vicinity_matrix[2][0] is LAVA:
                self.texture_index = [11,5]
                return wall_corner_bottom_lower_left_lava_right_border_hidden
        elif self.vicinity_matrix[1][0] is LAVA and self.vicinity_matrix[2][0] is LAVA and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            if self.vicinity_matrix[0][0] not in FLOOR_LIKE:
                self.texture_index = [11,3]
                return wall_corner_bottom_lower_left_lava_bottom_border_hidden
            else: 
                self.texture_index = [10,18]
                return wall_corner_bottom_lower_left_hidden

        #Lower right corner
        elif self.vicinity_matrix[1][2] is LAVA and self.vicinity_matrix[2][1] is LAVA:
            if self.vicinity_matrix[0][2] is LAVA and (self.vicinity_matrix[2][0] is LAVA or self.vicinity_matrix[2][0] in WALL_LIKE):
                if self.vicinity_matrix[2][2] is LAVA or self.vicinity_matrix[2][2] is WALL:
                    self.texture_index = [11,17]
                    return wall_corner_bottom_lower_right_lava_concave_hidden
                elif self.vicinity_matrix[2][2] in FLOOR_LIKE:
                    self.texture_index = [11,16]
                    return wall_corner_bottom_lower_right_floor_convex_hidden
            
            elif self.vicinity_matrix[0][2] is LAVA and self.vicinity_matrix[2][0] in FLOOR_LIKE:
                self.texture_index = [11,12]
                return wall_corner_bottom_lower_right_lava_left_border_hidden
            elif (self.vicinity_matrix[2][0] is LAVA or self.vicinity_matrix[2][0] in WALL_LIKE) and self.vicinity_matrix[0][2] in FLOOR_LIKE:
                self.texture_index = [11,11]
                return wall_corner_bottom_lower_right_lava_top_border_hidden

            elif self.vicinity_matrix[0][2] in FLOOR_LIKE and self.vicinity_matrix[2][0] in FLOOR_LIKE:
                self.texture_index = [11,15]
                return wall_corner_bottom_lower_right_lava_convex_hidden
            elif self.vicinity_matrix[2][2] is LAVA and (self.vicinity_matrix[0][2] in WALL_LIKE or self.vicinity_matrix[0][2] is LAVA) and (self.vicinity_matrix[2][0] in WALL_LIKE or self.vicinity_matrix[2][0] is LAVA):
                self.texture_index = [11,17]
                return wall_corner_bottom_lower_right_lava_concave_hidden

        elif self.vicinity_matrix[2][2] in FLOOR_LIKE and self.vicinity_matrix[1][0] in WALL_LIKE:
            if self.vicinity_matrix[1][2] is LAVA:
                self.texture_index = [11,14]
                return wall_corner_bottom_lower_right_lava_bottom_border_hidden
            elif self.vicinity_matrix[2][1] is LAVA:
                self.texture_index = [11,13]
                return wall_corner_bottom_lower_right_lava_right_border_hidden
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE:
            if self.vicinity_matrix[2][2] is LAVA:
                self.texture_index = [11,13]
                return wall_corner_bottom_lower_right_lava_right_border_hidden
            elif self.vicinity_matrix[2][0] is LAVA or self.vicinity_matrix[2][0] in WALL_LIKE:
                self.texture_index = [11,12]
                return wall_corner_bottom_lower_right_lava_left_border_hidden
        elif self.vicinity_matrix[1][2] is LAVA and self.vicinity_matrix[2][2] is LAVA and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            if self.vicinity_matrix[0][2] not in FLOOR_LIKE:
                self.texture_index = [11,14]
                return wall_corner_bottom_lower_right_lava_bottom_border_hidden
            else: 
                self.texture_index = [10,19]
                return wall_corner_bottom_lower_right_hidden

    def get_side_wall_hidden_section_image(self):
        if self.vicinity_matrix[1][0] in FLOOR_LIKE:
            self.texture_index = random.choice([[9,0],[9,1]])
            return random.choice(wall_left)
       
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE:
            self.texture_index = random.choice([[9,2],[9,3]])
            return random.choice(wall_right)
        
        elif self.vicinity_matrix[1][0] in LIQUIDS:
            if self.vicinity_matrix[0][0] in FLOOR_LIKE:
                if self.vicinity_matrix[1][0] is WATER:
                    self.texture_index = [9,7]
                    return wall_left_water_border_top
                else:
                    self.texture_index = [9,15]
                    return wall_left_lava_border_top

            elif self.vicinity_matrix[2][0] in FLOOR_LIKE:
                if self.vicinity_matrix[1][0] is WATER:
                    self.texture_index = [9,6]
                    return wall_left_water_border_bottom
                else:
                    self.texture_index = [9,14]
                    return wall_left_lava_border_bottom

            else:
                if self.vicinity_matrix[1][0] is WATER:
                    self.texture_index = random.choice([[9,4],[9,5]])
                    return random.choice(wall_left_water)
                else:
                    self.texture_index = random.choice([[9,12],[9,13]])
                    return random.choice(wall_left_lava)

        elif self.vicinity_matrix[1][2] in LIQUIDS:
            if self.vicinity_matrix[0][2] in FLOOR_LIKE:
                if self.vicinity_matrix[1][2] is WATER:
                    self.texture_index = [9,8]
                    return wall_right_water_border_top
                else:
                    self.texture_index = [9,16]
                    return wall_right_lava_border_top

            elif self.vicinity_matrix[2][2] in FLOOR_LIKE:
                if self.vicinity_matrix[1][2] is WATER:
                    self.texture_index = [9,9]
                    return wall_right_water_border_bottom
                else:
                    self.texture_index = [9,17]
                    return wall_right_lava_border_bottom

            else:
                if self.vicinity_matrix[1][2] is WATER:
                    self.texture_index = random.choice([[9,10],[9,11]])
                    return random.choice(wall_right_water)
                else:
                    self.texture_index = random.choice([[9,18],[9,19]])
                    return random.choice(wall_right_lava)

        else:
            self.texture_index = [4,17]
            return blank

    def get_top_wall_hidden_section_image(self):
        #Top left wall convex
        self.is_convex = True
        if self.vicinity_matrix[1][0] not in WALL_LIKE:
            if self.vicinity_matrix[1][0] in FLOOR_LIKE and (self.vicinity_matrix[0][1] in FLOOR_LIKE or self.vicinity_matrix[0][2] in FLOOR_LIKE):
                self.texture_index = [6,0]
                return wall_top_left_convex_floor
            elif self.vicinity_matrix[1][0] in LIQUIDS and self.vicinity_matrix[0][1] in LIQUIDS:
                if self.vicinity_matrix[0][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,1]
                        return wall_top_left_convex_water_floor_convex
                    else:
                        self.texture_index = [8,1]
                        return wall_top_left_convex_lava_floor_convex

                elif self.vicinity_matrix[2][0] in IMPASSABLE_TILES and self.vicinity_matrix[0][2] in IMPASSABLE_TILES:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,0]
                        return wall_top_left_convex_water_concave
                    else:
                        self.texture_index = [8,0]
                        return wall_top_left_convex_lava_concave

                elif self.vicinity_matrix[2][0] in FLOOR_LIKE and self.vicinity_matrix[0][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,2]
                        return wall_top_left_convex_water_convex
                    else:
                        self.texture_index = [8,2]
                        return wall_top_left_convex_lava_convex

                elif self.vicinity_matrix[2][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,6]
                        return wall_top_left_convex_water_bottom_border
                    else:
                        self.texture_index = [8,6]
                        return wall_top_left_convex_lava_bottom_border

                elif self.vicinity_matrix[0][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,5]
                        return wall_top_left_convex_water_right_border
                    else:
                        self.texture_index = [8,5]
                        return wall_top_left_convex_lava_right_border

            elif self.vicinity_matrix[0][1] in FLOOR_LIKE and self.vicinity_matrix[1][0] in LIQUIDS:
                if self.vicinity_matrix[2][0] not in FLOOR_LIKE:
                    if self.vicinity_matrix[1][0] is WATER:
                        self.texture_index = [7,3]
                        return wall_top_left_convex_water_top_border
                    else:
                        self.texture_index = [8,3]
                        return wall_top_left_convex_lava_top_border              
                else:
                    self.texture_index = [6,0]
                    return wall_top_left_convex_floor

            elif self.vicinity_matrix[1][0] in FLOOR_LIKE and self.vicinity_matrix[0][1] in LIQUIDS:
                if self.vicinity_matrix[0][1] is WATER:
                    self.texture_index = [7,4]
                    return wall_top_left_convex_water_left_border
                else:
                    self.texture_index = [8,4]
                    return wall_top_left_convex_lava_left_border 
        
        #Top right wall convex
        if self.vicinity_matrix[1][2] not in WALL_LIKE:
            if self.vicinity_matrix[1][2] in FLOOR_LIKE and (self.vicinity_matrix[0][1] in FLOOR_LIKE or self.vicinity_matrix[0][0] in FLOOR_LIKE):
                self.texture_index = [6,3]
                return wall_top_right_convex_floor

            elif self.vicinity_matrix[1][2] in LIQUIDS and self.vicinity_matrix[0][1] in LIQUIDS:
                if self.vicinity_matrix[0][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,18]
                        return wall_top_right_convex_water_floor_convex
                    else:
                        self.texture_index = [8,18]
                        return wall_top_right_convex_lava_floor_convex 

                elif self.vicinity_matrix[2][2] in IMPASSABLE_TILES and self.vicinity_matrix[0][0] in IMPASSABLE_TILES:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,19]
                        return wall_top_right_convex_water_concave
                    else:
                        self.texture_index = [8,19]
                        return wall_top_right_convex_lava_concave 

                elif self.vicinity_matrix[2][2] in FLOOR_LIKE and self.vicinity_matrix[0][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,17]
                        return wall_top_right_convex_water_convex
                    else:
                        self.texture_index = [8,17]
                        return wall_top_right_convex_lava_convex

                elif self.vicinity_matrix[2][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,13]
                        return wall_top_right_convex_water_bottom_border
                    else:
                        self.texture_index = [8,13]
                        return wall_top_right_convex_lava_bottom_border                    

                elif self.vicinity_matrix[0][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,14]
                        return wall_top_right_convex_water_left_border
                    else:
                        self.texture_index = [8,14]
                        return wall_top_right_convex_lava_left_border                      

            elif self.vicinity_matrix[0][1] in FLOOR_LIKE and self.vicinity_matrix[1][2] in LIQUIDS:
                if self.vicinity_matrix[2][2] not in FLOOR_LIKE:
                    if self.vicinity_matrix[1][2] is WATER:
                        self.texture_index = [7,16]
                        return wall_top_right_convex_water_top_border
                    else:
                        self.texture_index = [8,16]
                        return wall_top_right_convex_lava_top_border                      
                else:
                    self.texture_index = [6,3]
                    return wall_top_right_convex_floor

            elif self.vicinity_matrix[1][2] in FLOOR_LIKE and self.vicinity_matrix[0][1] in LIQUIDS:
                if self.vicinity_matrix[0][1] is WATER:
                    self.texture_index = [7,15]
                    return wall_top_right_convex_water_right_border
                else:
                    self.texture_index = [8,15]
                    return wall_top_right_convex_lava_right_border 

        #Top middle wall
        if self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            if self.vicinity_matrix[0][1] in FLOOR_LIKE:
                self.texture_index = random.choice([[6,1],[6,2]])
                return random.choice(wall_top_floor)
            elif self.vicinity_matrix[0][1] in LIQUIDS:
                if self.vicinity_matrix[0][0] in IMPASSABLE_TILES and self.vicinity_matrix[0][2] in IMPASSABLE_TILES:
                    if self.vicinity_matrix[0][1] is WATER:
                        self.texture_index = random.choice([[7,9],[7,10]])
                        return random.choice(wall_top_water)
                    else:
                        self.texture_index = random.choice([[8,9],[8,10]])
                        return random.choice(wall_top_lava)

                elif self.vicinity_matrix[0][0] in FLOOR_LIKE:
                    if self.vicinity_matrix[0][1] is WATER:
                        self.texture_index = random.choice([[7,7],[7,8]])
                        return random.choice(wall_top_water_left_border)
                    else:
                        self.texture_index = random.choice([[8,7],[8,8]])
                        return random.choice(wall_top_lava_left_border)

                elif self.vicinity_matrix[0][2] in FLOOR_LIKE:
                    if self.vicinity_matrix[0][1] is WATER:
                        self.texture_index = random.choice([[7,11],[7,12]])
                        return random.choice(wall_top_water_right_border)
                    else:
                        self.texture_index = random.choice([[8,11],[8,12]])
                        return random.choice(wall_top_lava_right_border)

    def get_side_wall_hidden_concave_image(self):
        if self.vicinity_matrix[2][0] not in WALL_LIKE and self.vicinity_matrix[1][0] in WALL_LIKE:
            self.texture_index = [5,7]
            return wall_left_primary_01
        elif self.vicinity_matrix[2][2] not in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            self.texture_index = [5,8]
            return wall_right_primary_01
        elif self.vicinity_matrix[0][0] not in WALL_LIKE:
            if self.vicinity_matrix[0][0] in FLOOR_LIKE:
                self.texture_index = [6,15]
                return wall_bottom_right_concave_floor_hidden
            elif self.vicinity_matrix[0][0] is WATER:
                self.texture_index = [6,17]
                return wall_bottom_right_concave_water_hidden
            elif self.vicinity_matrix[0][0] is LAVA:
                self.texture_index = [6,19]
                return wall_bottom_right_concave_lava_hidden
        elif self.vicinity_matrix[0][2] not in WALL_LIKE:
            if self.vicinity_matrix[0][2] in FLOOR_LIKE:
                self.texture_index = [6,14]
                return wall_bottom_left_concave_floor_hidden
            elif self.vicinity_matrix[0][2] is WATER:
                self.texture_index = [6,16]
                return wall_bottom_left_concave_water_hidden
            elif self.vicinity_matrix[0][2] is LAVA:
                self.texture_index = [6,18]
                return wall_bottom_left_concave_lava_hidden

    def get_side_wall_primary_image(self):
        if self.vicinity_matrix[2][0] not in WALL_LIKE:
            self.texture_index = random.choice([[5,4],[5,5],[5,6]])
            if self.vicinity_matrix[0][1] in WALL_LIKE: 
                return random.choice(wall_left)
            else:
                return wall_left_primary_01
        
        elif self.vicinity_matrix[2][2] not in WALL_LIKE:
            self.texture_index = random.choice([[5,9],[5,10],[5,11]])
            if self.vicinity_matrix[0][1] in WALL_LIKE:
                return random.choice(wall_right)
            else:
                return wall_right_primary_01

        elif self.tile_index[1] == 0:
            grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
            self.texture_index = random.choice([[5,9],[5,10],[5,11]])
            if grid_two_squares_south_right not in WALL_LIKE:
                if self.vicinity_matrix[0][1] in WALL_LIKE:
                    return random.choice(wall_right)
                else:
                    return wall_right_primary_01
        
        elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
            grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
            self.texture_index = random.choice([[5,4],[5,5],[5,6]])
            if grid_two_squares_south_left not in WALL_LIKE:
                if self.vicinity_matrix[0][1] in WALL_LIKE:
                    return random.choice(wall_left)
                else:
                    return wall_left_primary_01
        else:
            grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
            grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
            if grid_two_squares_south_left not in WALL_LIKE:
                self.texture_index = random.choice([[5,4],[5,5],[5,6]])
                if self.vicinity_matrix[0][1] in WALL_LIKE:
                    return random.choice(wall_left)
                else:
                    return wall_left_primary_01
            
            elif grid_two_squares_south_right not in WALL_LIKE:
                self.texture_index = random.choice([[5,9],[5,10],[5,11]])
                if self.vicinity_matrix[0][1] in WALL_LIKE:
                    return random.choice(wall_right)
                else:
                    return wall_right_primary_01

    def get_side_wall_concave_primary_image(self):
        if self.tile_index[1] == 0:
            grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
            if grid_three_squares_south_right not in WALL_LIKE:
                self.texture_index = [5,12]
                return wall_top_left_concave_hidden
        
        elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
            grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
            if grid_three_squares_south_left not in WALL_LIKE:
                self.texture_index = [5,13]
                return wall_top_right_concave_hidden
        else:
            grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
            grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
            if grid_three_squares_south_left not in WALL_LIKE:
                self.texture_index = [5,13]
                return wall_top_right_concave_hidden
            elif grid_three_squares_south_right not in WALL_LIKE:
                self.texture_index = [5,12]
                return wall_top_left_concave_hidden

    def get_level_entrance_hidden_image(self):
        if self.vicinity_matrix[1][0] is not ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 0]
                return level_entrance_images_hidden[0][0]
            else:
                self.texture_index = [1, 0]
                return level_entrance_images_hidden[1][0]
        elif self.vicinity_matrix[1][0] is ENTRANCE and self.vicinity_matrix[1][2] is ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 1]
                return level_entrance_images_hidden[0][1]
            else:
                self.texture_index = [1, 1]
                return level_entrance_images_hidden[1][1]
        elif self.vicinity_matrix[1][2] is not ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 2]
                return level_entrance_images_hidden[0][2]
            else:
                self.texture_index = [1, 2]
                return level_entrance_images_hidden[1][2]

    def get_level_exit_hidden_image(self):
        if self.vicinity_matrix[1][0] is not EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 3]
                return level_exit_images_hidden[0][0]
            else:
                self.texture_index = [1, 3]
                return level_exit_images_hidden[1][0]
        elif self.vicinity_matrix[1][0] is EXIT and self.vicinity_matrix[1][2] is EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 4]
                return level_exit_images_hidden[0][1]
            else:
                self.is_exit_tile = True
                self.texture_index = [1, 4]
                return level_exit_images_hidden[1][1]
        elif self.vicinity_matrix[1][2] is not EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 5]
                return level_exit_images_hidden[0][2]
            else:
                self.texture_index = [1, 5]
                return level_exit_images_hidden[1][2]     

    def get_level_entrance_primary_image(self):
        if self.vicinity_matrix[1][0] is not ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 6]
                return level_entrance_images_overlay[0][0]
            else:
                self.texture_index = [1, 6]
                return level_entrance_images_overlay[1][0]
        elif self.vicinity_matrix[1][0] is ENTRANCE and self.vicinity_matrix[1][2] is ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 7]
                return level_entrance_images_overlay[0][1]
            else:
                self.texture_index = [1, 7]
                return level_entrance_images_overlay[1][1]
        elif self.vicinity_matrix[1][2] is not ENTRANCE:
            if self.vicinity_matrix[0][1] is not ENTRANCE:
                self.texture_index = [0, 8]
                return level_entrance_images_overlay[0][2]
            else:
                self.texture_index = [1, 8]
                return level_entrance_images_overlay[1][2]

    def get_level_exit_primary_image(self):
        if self.vicinity_matrix[1][0] is not EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 9]
                return level_exit_images_overlay[0][0]
            else:
                self.texture_index = [1, 9]
                return level_exit_images_overlay[1][0]
        elif self.vicinity_matrix[1][0] is EXIT and self.vicinity_matrix[1][2] is EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 10]
                return level_exit_images_overlay[0][1]
            else:
                self.texture_index = [1, 10]
                return level_exit_images_overlay[1][1]
        elif self.vicinity_matrix[1][2] is not EXIT:
            if self.vicinity_matrix[0][1] is not EXIT:
                self.texture_index = [0, 11]
                return level_exit_images_overlay[0][2]
            else:
                self.texture_index = [1, 11]
                return level_exit_images_overlay[1][2]    

    #Other
    def get_cluster_x_y(self):
        if self.TYPE is WATER:
            if self.image_unscaled in blue_water_border_convex_images[0] or self.image_unscaled in blue_water_border_convex_images[1]:
                for i in range(2):
                    for j in range(2):
                        if blue_water_border_convex_images[i][j] == self.image_unscaled:
                            return i,j
            
            elif self.image_unscaled in blue_water_border_concave_images[0] or self.image_unscaled in blue_water_border_concave_images[1]:
                for i in range(2):
                    for j in range(2):
                        if blue_water_border_concave_images[i][j] == self.image_unscaled:
                            return i,j
        
        if self.TYPE is LAVA:
            if self.image_unscaled in lava_border_convex_images[0] or self.image_unscaled in lava_border_convex_images[1]:
                for i in range(2):
                    for j in range(2):
                        if lava_border_convex_images[i][j] == self.image_unscaled:
                            return i,j
            
            elif self.image_unscaled in lava_border_concave_images[0] or self.image_unscaled in lava_border_concave_images[1]:
                for i in range(2):
                    for j in range(2):
                        if lava_border_concave_images[i][j] == self.image_unscaled:
                            return i,j

        elif self.TYPE is CORNER_CRACK:
            if self.image_unscaled in corner_crack_images[0] or self.image_unscaled in corner_crack_images[1]:
                for i in range(2):
                    for j in range(2):
                        if corner_crack_images[i][j] == self.image_unscaled:
                            return i,j

    def get_passable(self):
        if self.TYPE in IMPASSABLE_TILES:
            return False
        return True

    ##################
    ### CONDITIONS ###
    ##################
    ### Corner cracks
    def top_left_corner_crack(self):
        if self.vicinity_matrix[1][0] is not CORNER_CRACK and self.vicinity_matrix[0][1] is not CORNER_CRACK:
            return corner_crack_images[0][0]

    def top_right_corner_crack(self):
        if self.vicinity_matrix[1][2] is not CORNER_CRACK and self.vicinity_matrix[0][1] is not CORNER_CRACK:
            return corner_crack_images[0][1]
                
    def bottom_left_corner_crack(self):
        if self.vicinity_matrix[1][0] is not CORNER_CRACK and self.vicinity_matrix[2][1] is not CORNER_CRACK:
            return corner_crack_images[1][0]

    def bottom_right_corner_crack(self):
        if self.vicinity_matrix[1][2] is not CORNER_CRACK and self.vicinity_matrix[2][1] is not CORNER_CRACK:
            return corner_crack_images[1][1]

    ### Liquid tiles
    def deep_liquid(self):
        for row in self.vicinity_matrix:
            for cell in row:
                if cell not in IMPASSABLE_TILES:
                    return False
        if self.vicinity_matrix[0][1] in WALL_LIKE:
            return False
        return True

    def liquid_under_wall_middle(self):
        if (entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_water_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_lava_hidden) and self.vicinity_matrix[2][0] not in FLOOR_LIKE and self.vicinity_matrix[2][2] not in FLOOR_LIKE and self.vicinity_matrix[2][2] not in FLOOR_LIKE:
            return True
        return False

    def liquid_under_wall_left(self):
        if (entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_corner_bottom_lower_left_gushing_water_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_corner_bottom_lower_left_gushing_lava_hidden) and self.vicinity_matrix[2][0] not in FLOOR_LIKE:
            return True
        return False
    
    def liquid_under_wall_right(self):
        if (entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_corner_bottom_lower_right_gushing_water_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_corner_bottom_lower_right_gushing_lava_hidden) and self.vicinity_matrix[2][2] not in FLOOR_LIKE:
            return True
        return False

    def left_liquid_border(self):
        if self.vicinity_matrix[1][0] in FLOOR_LIKE:
            if (self.vicinity_matrix[0][1] in LIQUIDS or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_left_water_borders_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_left_lava_borders_hidden) and (self.vicinity_matrix[2][1] in LIQUIDS or (self.vicinity_matrix[2][1] is WALL and (self.vicinity_matrix[2][2] is WALL or self.vicinity_matrix[2][2] in LIQUIDS))):
                return True
        return False

    def right_liquid_border(self):
        if self.vicinity_matrix[1][2] in FLOOR_LIKE:
            if (self.vicinity_matrix[0][1] in LIQUIDS or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_right_water_borders_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_right_lava_borders_hidden) and (self.vicinity_matrix[2][1] in LIQUIDS or (self.vicinity_matrix[2][1] is WALL and (self.vicinity_matrix[2][0] is WALL or self.vicinity_matrix[2][0] in LIQUIDS))):
                return True
        return False
    
    def top_liquid_border(self):
        if self.vicinity_matrix[0][1] in FLOOR_LIKE or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_water_hidden or entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_bottom_lower_lava_hidden or (entity_manager.level_sprites_matrix[self.tile_index[0]-1][self.tile_index[1]].image_unscaled in wall_corner_bottom_hidden and self.vicinity_matrix[0][0] not in FLOOR_LIKE and self.vicinity_matrix[0][2] not in FLOOR_LIKE):
            if (self.vicinity_matrix[1][0] in LIQUIDS or self.vicinity_matrix[1][0] is WALL) and (self.vicinity_matrix[1][2] in LIQUIDS or self.vicinity_matrix[1][2] is WALL) and self.vicinity_matrix[2][1] not in FLOOR_LIKE:
                return True
        return False
    
    def bottom_liquid_border(self):
        if self.vicinity_matrix[2][1] in FLOOR_LIKE:
            if (self.vicinity_matrix[1][0] in LIQUIDS or self.vicinity_matrix[1][0] is WALL) and (self.vicinity_matrix[1][2] in LIQUIDS or self.vicinity_matrix[1][2] is WALL):
                return True
        return False

    def liquid_top_left_convex(self):
        if self.vicinity_matrix[1][0] in FLOOR_LIKE and self.vicinity_matrix[0][1] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][0] in FLOOR_LIKE and self.vicinity_matrix[0][1] in WALL_LIKE and self.vicinity_matrix[0][2] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[0][1] in FLOOR_LIKE and self.vicinity_matrix[2][0] in FLOOR_LIKE:
            return True
        return False

    def liquid_top_right_convex(self):
        if self.vicinity_matrix[1][2] in FLOOR_LIKE and self.vicinity_matrix[0][1] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE and self.vicinity_matrix[0][1] in WALL_LIKE and self.vicinity_matrix[0][0] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][2] in WALL_LIKE and self.vicinity_matrix[0][1] in FLOOR_LIKE and self.vicinity_matrix[2][2] in FLOOR_LIKE:
            return True
        return False
    
    def liquid_bottom_right_convex(self):
        if self.vicinity_matrix[1][2] in FLOOR_LIKE and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][2] in FLOOR_LIKE and self.vicinity_matrix[2][1] in WALL_LIKE and self.vicinity_matrix[2][0] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][2] in WALL_LIKE and self.vicinity_matrix[2][1] in FLOOR_LIKE and self.vicinity_matrix[0][2] in FLOOR_LIKE:
            return True
        return False

    def liquid_bottom_left_convex(self):
        if self.vicinity_matrix[1][0] in FLOOR_LIKE and self.vicinity_matrix[2][1] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][0] in FLOOR_LIKE and self.vicinity_matrix[2][1] in WALL_LIKE and self.vicinity_matrix[2][2] in FLOOR_LIKE:
            return True
        elif self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[2][1] in FLOOR_LIKE and self.vicinity_matrix[0][0] in FLOOR_LIKE:
            return True
        return False

    def liquid_top_left_concave(self):
        if self.vicinity_matrix[0][0] in FLOOR_LIKE :
            if self.vicinity_matrix[1][0] in IMPASSABLE_TILES and self.vicinity_matrix[0][1] in IMPASSABLE_TILES:
                return True

    def liquid_top_right_concave(self):
        if self.vicinity_matrix[0][2] in FLOOR_LIKE :
            if self.vicinity_matrix[0][1] in IMPASSABLE_TILES and self.vicinity_matrix[1][2] in IMPASSABLE_TILES:
                return True
    
    def liquid_bottom_right_concave(self):
        if self.vicinity_matrix[2][2] in FLOOR_LIKE :
            if self.vicinity_matrix[1][2] in IMPASSABLE_TILES and self.vicinity_matrix[2][1] in IMPASSABLE_TILES:
                return True

    def liquid_bottom_left_concave(self):
        if self.vicinity_matrix[2][0] in FLOOR_LIKE :
            if self.vicinity_matrix[1][0] in IMPASSABLE_TILES and self.vicinity_matrix[2][1] in IMPASSABLE_TILES:
                return True

    ### Walls
    def bottom_lower_wall_section(self):
        if self.vicinity_matrix[2][1] not in WALL_LIKE:
            return True
        return False

    def bottom_middle_wall_section(self):
        if self.tile_index[0]+2 < len(level_painter.level_layout):
            grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
            if self.vicinity_matrix[2][1] in WALL_LIKE and grid_two_squares_south not in WALL_LIKE:
                return True
        return False

    def bottom_upper_wall_section(self):
        if self.tile_index[0]+2 < len(level_painter.level_layout) and self.tile_index[0]+3 < len(level_painter.level_layout):
            grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
            grid_three_squares_south = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]]
            if self.vicinity_matrix[2][1] in WALL_LIKE and grid_two_squares_south in WALL_LIKE and grid_three_squares_south not in WALL_LIKE:
                return True
        return False

    def bottom_upper_left_corner_section(self):
        if 0 < self.tile_index[1]-1:
            grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
            if grid_two_squares_south_left not in WALL_LIKE:
                return True

    def bottom_upper_right_corner_section(self):
        if self.tile_index[1]+1 < (len(level_painter.level_layout[0])-1):
            grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
            if grid_two_squares_south_right not in WALL_LIKE:
                return True

    def top_wall_section(self):
        if self.vicinity_matrix[0][1] in FLOOR_LIKE or self.vicinity_matrix[0][1] in LIQUIDS:
            return True
        return False

    def top_wall_section_overlay(self):
        if self.vicinity_matrix[2][1] not in WALL_LIKE and level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]] in WALL_LIKE:
            return True
        return False

    def side_wall_hidden_section(self):
        if self.vicinity_matrix[0][1] in WALL_LIKE and self.vicinity_matrix[2][1] in WALL_LIKE:
            return True
        return False

    def side_wall_primary_section(self):
        if self.tile_index[0]+2 < len(level_painter.level_layout) and self.tile_index[0]+3 < len(level_painter.level_layout):
            grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
            grid_three_squares_south = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]]
            
            if self.vicinity_matrix[2][1] in WALL_LIKE and grid_two_squares_south in WALL_LIKE and grid_three_squares_south in WALL_LIKE:
                if self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
                    if (self.vicinity_matrix[2][0] not in WALL_LIKE or self.vicinity_matrix[2][2] not in WALL_LIKE):
                        return True
                    
                    elif self.tile_index[1] == 0:
                        grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                        if grid_two_squares_south_right not in WALL_LIKE:
                                return True
                    
                    elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
                        grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                        if grid_two_squares_south_left not in WALL_LIKE:
                            return True
                    else:
                        grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                        grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                        if grid_two_squares_south_left not in WALL_LIKE or grid_two_squares_south_right not in WALL_LIKE:
                            return True
            return False

    def wall_section_concave_hidden(self):
        if self.vicinity_matrix[2][0] not in WALL_LIKE and self.vicinity_matrix[1][0] in WALL_LIKE:
            return True
        elif self.vicinity_matrix[2][2] not in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
            return True
        elif self.vicinity_matrix[0][1] in WALL_LIKE and self.vicinity_matrix[2][1] in WALL_LIKE and self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE and self.vicinity_matrix[2][0] in WALL_LIKE and self.vicinity_matrix[2][2] in WALL_LIKE:
            if (self.vicinity_matrix[0][0] not in WALL_LIKE and self.vicinity_matrix[0][2] in WALL_LIKE) or (self.vicinity_matrix[0][2] not in WALL_LIKE and self.vicinity_matrix[0][0] in WALL_LIKE):
                return True
        return False

    def side_wall_concave_section(self):
        if self.tile_index[0]+2 < len(level_painter.level_layout) and self.tile_index[0]+3 < len(level_painter.level_layout):
            grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
            grid_three_squares_south = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]]
            
            if self.vicinity_matrix[0][1] in WALL_LIKE and self.vicinity_matrix[2][1] in WALL_LIKE and grid_two_squares_south in WALL_LIKE and grid_three_squares_south in WALL_LIKE:
                if self.vicinity_matrix[1][0] in WALL_LIKE and self.vicinity_matrix[1][2] in WALL_LIKE:
                    if self.tile_index[1] == 0:
                        grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                        if grid_three_squares_south_right not in WALL_LIKE:
                                return True
                    
                    elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
                        grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                        if grid_three_squares_south_left not in WALL_LIKE:
                            return True
                    else:
                        grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                        grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                        if grid_three_squares_south_left not in WALL_LIKE or grid_three_squares_south_right not in WALL_LIKE:
                            return True
    
    def top_wall_bottom_concave_section_overlay(self):
        if self.vicinity_matrix[2][1] is WALL:
            if self.vicinity_matrix[2][0] is not WALL and level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1] is WALL:
                return True
            elif self.vicinity_matrix[2][2] is not WALL and level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1] is WALL:
                return True
        return False

    def upper_wall_top_concave_section_overlay(self):
        if self.tile_index[0]+3 < len(level_painter.level_layout) and self.vicinity_matrix[2][1] is WALL:
            if self.tile_index[1] == 0:
                grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                if grid_three_squares_south_right not in WALL_LIKE and grid_two_squares_south_right in WALL_LIKE and self.vicinity_matrix[2][2] in WALL_LIKE:
                    return True

            elif self.tile_index[1] == len(level_painter.level_layout[0])-1:
                grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                if grid_three_squares_south_left not in WALL_LIKE and grid_two_squares_south_left in WALL_LIKE  and self.vicinity_matrix[2][0] in WALL_LIKE:
                    return True

            else:
                grid_three_squares_south_right = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]+1]
                grid_two_squares_south_right = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]+1]
                grid_three_squares_south_left = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]-1]
                grid_two_squares_south_left = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]-1]
                if (grid_three_squares_south_left not in WALL_LIKE and self.vicinity_matrix[2][0] in WALL_LIKE and grid_two_squares_south_left in WALL_LIKE) or (grid_three_squares_south_right not in WALL_LIKE and self.vicinity_matrix[2][2] in WALL_LIKE and grid_two_squares_south_right in WALL_LIKE):
                    return True
        return False

    def side_wall_overlay(self):
        if self.tile_index[0]+3 < len(level_painter.level_layout) and self.vicinity_matrix[2][1] is WALL:
            grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
            grid_three_squares_south = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]]
            if self.vicinity_matrix[2][1] is WALL and grid_two_squares_south is WALL and grid_three_squares_south is WALL:
                return True

    def full_wall_overlay(self):
        if self.vicinity_matrix[2][0] is WALL and self.vicinity_matrix[2][1] is WALL and self.vicinity_matrix[2][2] is WALL:
            if self.tile_index[0]+3 < len(level_painter.level_layout)-1:
                grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
                grid_three_squares_south = level_painter.level_layout[self.tile_index[0]+3][self.tile_index[1]]
                if grid_two_squares_south in WALL_LIKE and grid_three_squares_south in WALL_LIKE:
                    return True
            elif self.tile_index[0]+3 == len(level_painter.level_layout)-1:
                # grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
                # if grid_two_squares_south in WALL_LIKE:
                    return True
            elif self.tile_index[0]+2 == len(level_painter.level_layout)-1:
                # grid_two_squares_south = level_painter.level_layout[self.tile_index[0]+2][self.tile_index[1]]
                # if grid_two_squares_south in WALL_LIKE:
                    return True
            elif self.tile_index[0]+1 == len(level_painter.level_layout)-1:
                return True
            elif self.tile_index[0] == len(level_painter.level_layout)-1:
                return True

        return False