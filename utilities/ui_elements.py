import pygame
from settings import *
from utilities.constants import *
from utilities import entity_manager
from utilities.text_printer import *
from utilities import t_ctrl
from utilities.opengl_menu_wraper import GL_wraper
from utilities import texture_loader

fading_in = False
fading_out = False
fade_alpha = 0
fade_overlay = pygame.Surface((screen_width, screen_height))
fade_overlay.fill((0,0,0))
fade_overlay_rect = fade_overlay.get_rect()
fade_overlay_rect.center = (0, 0)
fade_overlay_texel = texture_loader.get_texture(fade_overlay)
fade_overlay_w: GL_wraper = None

PALE_WHITE_COLOR = (180,200,200)
PALE_ORANGE_COLOR = (210,200,150)

# PICKUP_TEXT_POS = screen_width//2, HEALTH_BAR_POS[1] - 40
PICKUP_TEXT = "You have found "

# DARK_COLOR = (30,30,30)
# fog = pygame.Surface((screen_width,screen_height))
# fog.fill(DARK_COLOR)
# light_mask = ui.central_light5
# light_rect = light_mask.get_rect()
# fog.blit(light_mask,light_rect)

# light_surface = pygame.Surface((screen_width,screen_height), pygame.SRCALPHA)
# light_surface.blit(ui.central_light6,(0,0))

# wall_hider_surf = pygame.Surface((296,288), pygame.SRCALPHA, 16)
# wall_hider_surf.fill((0,0,0))
# wall_hider_mask = ui.wall_hider_mask
# wall_hider_mask2 = ui.wall_hider_mask2
# wall_hider_mask_rect = wall_hider_mask.get_rect(center = WALL_HIDER_POSITION)
# wall_hider_surf.blit(wall_hider_mask,(0,0))

# central_light = gui_images.central_light6
# damage_overlay = gui_images.damage_overaly

def draw_damage_overlay():
    if entity_manager.hero.has_taken_damage == True:
        index = int(entity_manager.hero.damage_timer/(entity_manager.hero.damage_timer_limit/4))
        screen.blit(damage_overlay[index],(0,0))
        entity_manager.hero.damage_timer += 0.02 * t_ctrl.dt
    if entity_manager.hero.damage_timer >= entity_manager.hero.damage_timer_limit:
        entity_manager.hero.damage_timer = 0
        entity_manager.hero.has_taken_damage = False 

def fade_in():
    global fading_in
    global fade_overlay
    global fade_alpha

    if fade_alpha == 0:
        fading_in = False
    else:
        fade_alpha = fade_alpha - int(5*t_ctrl.dt)
        if fade_alpha < 0:
            fade_alpha = 0
    
    alpha = fade_alpha/255
    fade_overlay_w.draw_object(9995, alpha, switcher=0)

def fade_out():
    global fading_out
    global fading_in
    global fade_alpha

    if fade_alpha == 255:
        fading_out = False
        fading_in = True
    else:
        fade_alpha = fade_alpha + int(5*t_ctrl.dt)
        if fade_alpha > 255:
            fade_alpha = 255

    alpha = fade_alpha/255
    fade_overlay_w.draw_object(9995, alpha, switcher=0)

def GL_wrap_fade_overlay():
    global fade_overlay_w
    
    fade_overlay_w = GL_wraper(fade_overlay_rect, fade_overlay_texel, None)
    fade_overlay_w.update_position([0,0])