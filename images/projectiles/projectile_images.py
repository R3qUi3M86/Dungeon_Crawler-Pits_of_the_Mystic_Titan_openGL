import pygame
from utilities.constants import *

# Emerald crossbow bolt
emerald_crossbow_bolt_shot = 1
emerald_crossbow_bolt_destruct = 4

# Necrolight ball
necrolight_ball_shot = 2
necrolight_ball_destruct = 5

# Bishop magic missile
bishop_magic_missile_shot = 2
bishop_magic_missile_destruct = 6

# Whirlwind
whirlwind = 3
whirlwind_destruct = 4

#Spike ball
spike_ball = 3
spike_ball_destruct = 4

#Spike shard
spike_shard = 1
spike_shard_destruct = 1

#Red orb
red_orb = 5
red_orb_destruct = 9

projectile_sprite_sheet = pygame.image.load("images/projectiles/sprite_sheet.png").convert_alpha()
projectile_sheet_index_map = [5, 8, 7, 14, 7, 2, 7]
projectile_sheet_cell_size = [[31, 28], [43, 42], [90, 90], [64, 60], [80, 80], [24, 7], [59, 82]]
destruct_anim_texture_offset = {CROSSBOW_BOLT: 1, MAGIC_MISSILE: 2, NECRO_BALL: 2, RED_ORB: 5, SPIKE_BALL: 3, SPIKE_SHARD: 1, WHIRLWIND: 3}
projectile_tex_seq = [CROSSBOW_BOLT, MAGIC_MISSILE, NECRO_BALL, RED_ORB, SPIKE_BALL, SPIKE_SHARD, WHIRLWIND]
