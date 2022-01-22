import pygame
from pygame.transform import flip

###################
###### Entity #####
###################
###Characters
entity_collider_tiny = flip(pygame.image.load("images/misc/colliders/entity_collider_omni_tiny.png").convert_alpha(), False, True)
entity_collider_small = flip(pygame.image.load("images/misc/colliders/entity_collider_omni_small.png").convert_alpha(), False, True)
entity_collider_medium = flip(pygame.image.load("images/misc/colliders/entity_collider_medium.png").convert_alpha(), False, True)
entity_collider_sector_nw = flip(pygame.image.load("images/misc/colliders/entity_collider_small_nw.png").convert_alpha(), False, True)
entity_collider_sector_ne = flip(pygame.image.load("images/misc/colliders/entity_collider_small_ne.png").convert_alpha(), False, True)
entity_collider_sector_sw = flip(pygame.image.load("images/misc/colliders/entity_collider_small_sw.png").convert_alpha(), False, True)
entity_collider_sector_se = flip(pygame.image.load("images/misc/colliders/entity_collider_small_se.png").convert_alpha(), False, True)

###Projectiles
projectile_collider = flip(pygame.image.load("images/misc/colliders/projectile_collider.png").convert_alpha(), False, True)

###Misc
wall_hider_coolider_primary = flip(pygame.image.load("images/misc/colliders/wall_hider_coolider_primary.png").convert(), False, True)
wall_hider_coolider_secondary = flip(pygame.image.load("images/misc/colliders/wall_hider_coolider_secondary.png").convert(), False, True)
wall_hider_coolider_tertiary = flip(pygame.image.load("images/misc/colliders/wall_hider_coolider_tertiary.png").convert(), False, True)
small_square_collider = flip(pygame.image.load("images/misc/colliders/small_square.png").convert_alpha(), False, True)
medium_square_collider = flip(pygame.image.load("images/misc/colliders/medium_square.png").convert_alpha(), False, True)

#################
##### Level #####
#################
level_tile_collider = flip(pygame.image.load("images/misc/colliders/level_tile_collider.png").convert_alpha(), False, True)

### Floor pit collider
floor_pit_collider = flip(pygame.image.load("images/level/cave/floors/pits/colliders/floor_pit_collider.png").convert_alpha(), False, True)

### Water colliders
liquid_border_bottom_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/colliders/blue_water_border_bottom_collider.png").convert_alpha(), False, True)
liquid_border_top_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/colliders/blue_water_border_top_collider.png").convert_alpha(), False, True)
liquid_border_left_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/colliders/blue_water_border_left_collider.png").convert_alpha(), False, True)
liquid_border_right_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/colliders/blue_water_border_right_collider.png").convert_alpha(), False, True)

liquid_border_top_left_convex_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/convex/colliders/blue_water_border_top_left_convex_collider.png").convert_alpha(), False, True)
liquid_border_top_right_convex_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/convex/colliders/blue_water_border_top_right_convex_collider.png").convert_alpha(), False, True)
liquid_border_bottom_left_convex_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/convex/colliders/blue_water_border_bottom_left_convex_collider.png").convert_alpha(), False, True)
liquid_border_bottom_right_convex_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/convex/colliders/blue_water_border_bottom_right_convex_collider.png").convert_alpha(), False, True)

liquid_border_convex_colliders = [[liquid_border_top_left_convex_collider,liquid_border_top_right_convex_collider],
                                      [liquid_border_bottom_left_convex_collider,liquid_border_bottom_right_convex_collider]]

liquid_border_top_left_concave_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/concave/colliders/blue_water_border_top_left_concave_collider.png").convert(), False, True)
liquid_border_top_right_concave_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/concave/colliders/blue_water_border_top_right_concave_collider.png").convert(), False, True)
liquid_border_bottom_left_concave_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/concave/colliders/blue_water_border_bottom_left_concave_collider.png").convert(), False, True)
liquid_border_bottom_right_concave_collider = flip(pygame.image.load("images/level/cave/blue_water/coastal/concave/colliders/blue_water_border_bottom_right_concave_collider.png").convert(), False, True)

liquid_border_concave_colliders = [[liquid_border_top_left_concave_collider,liquid_border_top_right_concave_collider],
                                      [liquid_border_bottom_left_concave_collider,liquid_border_bottom_right_concave_collider]]

### Wall colliders
#Bottom ending
wall_bottom_mid_floor_collider = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/wall_bottom_mid_floor_collider.png").convert_alpha(), False, True)
wall_corner_bottom_left_floor_collider = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/wall_corner_bottom_left_floor_collider.png").convert_alpha(), False, True)
wall_corner_bottom_right_floor_collider = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/wall_corner_bottom_right_floor_collider.png").convert_alpha(), False, True)
wall_corner_bottom_left_water_left_border_collider = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/wall_corner_bottom_left_water_left_border_collider.png").convert_alpha(), False, True)
wall_corner_bottom_right_water_right_border_collider = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/wall_corner_bottom_right_water_right_border_collider.png").convert_alpha(), False, True)
small_collider_top_left = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_collider_top_left.png").convert_alpha(), False, True)
small_collider_top_right = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_collider_top_right.png").convert_alpha(), False, True)
small_collider_bottom_left = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_collider_bottom_left.png").convert_alpha(), False, True)
small_collider_bottom_right = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_collider_bottom_right.png").convert_alpha(), False, True)
small_dual_collider_ne_sw = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_dual_collider_ne_sw.png").convert_alpha(), False, True)
small_dual_collider_nw_se = flip(pygame.image.load("images/level/cave/walls/bottom_ending/lower/hidden/colliders/small_dual_collider_nw_se.png").convert_alpha(), False, True)

#Side wall
wall_left_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/side/hidden/colliders/wall_left_collider.png").convert_alpha(), False, True)
wall_right_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/side/hidden/colliders/wall_right_collider.png").convert_alpha(), False, True)

#Top wall
wall_top_floor_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_floor_collider.png").convert_alpha(), False, True)
wall_top_left_convex_floor_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_left_convex_floor_collider.png").convert_alpha(), False, True)
wall_top_right_convex_floor_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_right_convex_floor_collider.png").convert_alpha(), False, True)
wall_top_left_convex_water_left_border_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_left_convex_water_left_border_collider.png").convert_alpha(), False, True)
wall_top_right_convex_water_right_border_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_right_convex_water_right_border_collider.png").convert_alpha(), False, True)
wall_top_small_left_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_small_left_collider.png").convert_alpha(), False, True)
wall_top_small_right_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_small_right_collider.png").convert_alpha(), False, True)
wall_top_left_convex_water_convex_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_left_convex_water_convex_collider.png").convert_alpha(), False, True)
wall_top_right_convex_water_convex_collider = flip(pygame.image.load("images/level/cave/walls/top_and_side/top/hidden/colliders/wall_top_right_convex_water_convex_collider.png").convert_alpha(), False, True)