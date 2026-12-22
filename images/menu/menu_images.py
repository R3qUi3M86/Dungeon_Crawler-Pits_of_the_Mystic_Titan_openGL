import pygame
from utilities.constants import *
from utilities.texture_loader import get_texture

menu_background = pygame.image.load("images/menu/main.png").convert()
menu_background_texel = get_texture(menu_background)

#Slider
slider_pip = pygame.image.load("images/menu/slider/slider_pip.png").convert_alpha()
slider_bar = pygame.image.load("images/menu/slider/slider_bar.png").convert_alpha()
slider_fill = pygame.image.load("images/menu/slider/slider_fill.png").convert_alpha()
slider_mask = pygame.image.load("images/menu/slider/slider_mask.png").convert_alpha()
slider_pip_texel = get_texture(slider_pip)
slider_bar_texel = get_texture(slider_bar)

#Menu text and buttons are drawn as runic text (utilities/runic_text.py), not images
