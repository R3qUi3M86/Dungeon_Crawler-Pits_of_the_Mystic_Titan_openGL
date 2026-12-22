import os
import numpy as np
import pygame
from utilities.constants import *
from utilities.texture_loader import get_texture, get_texture_layers
from settings import screen_width, screen_height

#Background: layer 0 the painting, layer 1 its blood mask (R = how wet the blood is, G = how much the fire lights it),
#drawn with gui shader effect 4 (utilities/shader.py MenuBlood). The mask is built by tools/make_menu_blood_mask.py and
#then cleaned up by hand.
menu_background = pygame.image.load("images/menu/main.png").convert()
menu_blood_mask = pygame.image.load("images/menu/main_blood.png").convert()
menu_background_texel = get_texture_layers([menu_background, menu_blood_mask])

#Upgrade screen (between floors): the altar with three bowls, one per card; a still image. The picture fitted to the
#screen is zoomed in around a point above the middle, so the face fills the centre and the bowls move down and apart,
#leaving room for the cards above them. Both values are in screen px of the fitted (unzoomed) picture.
UPGRADE_BG_ZOOM = 1.3
UPGRADE_BG_ZOOM_CENTER_Y = 180          #stays in place; everything below moves down, everything beside moves out
UPGRADE_BG_BOWL_DX = round(293 * UPGRADE_BG_ZOOM)  #the side bowls' x from the screen centre (293 px unzoomed)

def zoomed_upgrade_background():
    picture = pygame.image.load("images/menu/between_levels.png").convert()
    fit = picture.get_width() / screen_width  #picture px per fitted screen px (the picture is 16:9 like the screen)
    left = screen_width / 2 * (1 - 1 / UPGRADE_BG_ZOOM)
    top = UPGRADE_BG_ZOOM_CENTER_Y * (1 - 1 / UPGRADE_BG_ZOOM)
    crop = pygame.Rect(round(left * fit), round(top * fit),
                       round(screen_width / UPGRADE_BG_ZOOM * fit), round(screen_height / UPGRADE_BG_ZOOM * fit))
    return pygame.transform.smoothscale(picture.subsurface(crop), (screen_width, screen_height))

upgrade_background = zoomed_upgrade_background()
upgrade_background_texel = get_texture(upgrade_background)

#Shop screen: the Tollkeeper at the head of a stair down (art-style.md brief S). Optional until the art exists: without
#the file the shop keeps the menu painting. Scaled to cover the screen (cropped evenly if it isn't 16:9).
SHOP_BACKGROUND_FILE = "images/menu/shop.png"

def cover_screen(picture):
    scale = max(screen_width / picture.get_width(), screen_height / picture.get_height())
    size = (max(screen_width, round(picture.get_width() * scale)), max(screen_height, round(picture.get_height() * scale)))
    scaled = pygame.transform.smoothscale(picture, size)
    return scaled.subsurface(pygame.Rect((size[0] - screen_width) // 2, (size[1] - screen_height) // 2,
                                         screen_width, screen_height)).copy()

if os.path.exists(SHOP_BACKGROUND_FILE):
    shop_background = cover_screen(pygame.image.load(SHOP_BACKGROUND_FILE).convert())
    shop_background_texel = get_texture(shop_background)
else:
    shop_background = shop_background_texel = None

#Slider: the art's blue parts (the fill bar, the pip's centre) are recoloured on load onto the menu text's blood ramp
#(old blood -> ruby -> crimson, like utilities/shader.py RUNIC_*), keeping their shading; the pip's gold frame stays.
SLIDER_DARK = np.array([61, 8, 6])      #the darkest blue maps to old blood...
SLIDER_LIT = np.array([204, 26, 26])    #...the bright blue to crimson (RUNIC_LIT)...
SLIDER_HOT = np.array([246, 92, 78])    #...and the brightest highlights to a hot red
SLIDER_RAMP_KNEE = 0.92                 #brightness where crimson is reached; below it the ramp eases in (power 1.6)

def blood_tint(surface):
    """Recolour the bluish pixels (blue clearly above red) of a surface in place onto the blood ramp; returns it."""
    rgb = pygame.surfarray.pixels3d(surface)
    src = rgb.astype(np.float32)
    blue = src[:, :, 2] > src[:, :, 0] + 15
    lum = (src.max(axis=2) / 242.0)[..., None]  #242 = the fill art's brightest channel
    ramp = np.where(lum < SLIDER_RAMP_KNEE,
                    SLIDER_DARK + (SLIDER_LIT - SLIDER_DARK) * (lum / SLIDER_RAMP_KNEE) ** 1.6,
                    SLIDER_LIT + (SLIDER_HOT - SLIDER_LIT) * np.clip((lum - SLIDER_RAMP_KNEE) / (1 - SLIDER_RAMP_KNEE), 0, 1))
    rgb[blue] = np.clip(ramp, 0, 255).astype(np.uint8)[blue]
    del rgb
    return surface

slider_pip = blood_tint(pygame.image.load("images/menu/slider/slider_pip.png").convert_alpha())
slider_bar = pygame.image.load("images/menu/slider/slider_bar.png").convert_alpha()
slider_fill = blood_tint(pygame.image.load("images/menu/slider/slider_fill.png").convert_alpha())
slider_mask = pygame.image.load("images/menu/slider/slider_mask.png").convert_alpha()
slider_pip_texel = get_texture(slider_pip)
slider_bar_texel = get_texture(slider_bar)

#Menu text and buttons are drawn as runic text (utilities/runic_text.py), not images
