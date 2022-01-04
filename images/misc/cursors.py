import pygame
from OpenGL.GL import glGenTextures
from utilities.texture_loader import get_texture

attack_cursor = pygame.image.load('images/misc/attack_cursor.png').convert_alpha()
texture = glGenTextures(1)
attack_cursor_texel = get_texture(attack_cursor, texture)