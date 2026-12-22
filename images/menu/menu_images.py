import numpy as np
import pygame
from utilities.constants import *
from utilities.texture_loader import get_texture

menu_background = pygame.image.load("images/menu/main.png").convert()
menu_background_texel = get_texture(menu_background)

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
