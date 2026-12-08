import pygame
from utilities.constants import *

portal_sprite_sheet = pygame.image.load("images/effects/portal/sprite_sheet.png").convert_alpha()
portal_sheet_index_map = [7, 7, 7]
portal_sheet_cell_size = [[121,162], [121,162], [121,162]]

effects_sprite_sheet = pygame.image.load("images/effects/effects_sprite_sheet.png").convert_alpha()
effects_sheet_index_map = [9]
effects_sheet_cell_size = [[91,75]]

#Slam blast ground shockwave (images/effects/slam/ground-slam.png): 8 frames about 221.75 px apart in a 1774x887
#image, the effect in a band around y 386-496. Re-cut here into a row of whole-pixel cells, each frame centred.
SLAM_FRAMES = 8
SLAM_CELL = (222, 126)
def build_slam_sheet():
    source = pygame.image.load("images/effects/slam/ground-slam.png").convert_alpha()
    pitch = source.get_width() / SLAM_FRAMES
    top = source.get_height() // 2 - SLAM_CELL[1] // 2
    sheet = pygame.Surface((SLAM_CELL[0] * SLAM_FRAMES, SLAM_CELL[1]), pygame.SRCALPHA)
    for frame in range(SLAM_FRAMES):
        left = int(round(pitch * (frame + 0.5) - SLAM_CELL[0] / 2))
        left = max(0, min(left, source.get_width() - SLAM_CELL[0]))
        sheet.blit(source, (frame * SLAM_CELL[0], 0), (left, top, SLAM_CELL[0], SLAM_CELL[1]))
    return sheet
slam_sprite_sheet = build_slam_sheet()
slam_sheet_index_map = [SLAM_FRAMES]
slam_sheet_cell_size = [list(SLAM_CELL)]

