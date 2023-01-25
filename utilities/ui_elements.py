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

# central_light = gui_images.central_light6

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