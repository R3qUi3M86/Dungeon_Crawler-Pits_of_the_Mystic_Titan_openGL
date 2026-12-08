#Black hole art (necrolight alt): a top-down gas disc spun by the shader (utilities/shader.py blackHole) plus the opening and
#collapse sequences. All three are round, seen from directly above; the shader squashes them onto the floor. They go into
#their own texture array of BLACK_HOLE_LAYER_SIZE layers (utilities/texture_array_loader.get_black_hole_texture), with
#smooth filtering and mipmaps: the hole is drawn from about 80 px (unfed) to over 500 px wide.
#Layer order: BLACK_HOLE_DISC_LAYER, then the opening frames, then the collapse frames.
import pygame
import numpy as np

BLACK_HOLE_LAYER_SIZE = 512
BLACK_HOLE_DISC_LAYER = 0
BLACK_HOLE_OPEN_FRAMES = 8
BLACK_HOLE_COLLAPSE_FRAMES = 10
BLACK_HOLE_OPEN_LAYER = 1
BLACK_HOLE_COLLAPSE_LAYER = BLACK_HOLE_OPEN_LAYER + BLACK_HOLE_OPEN_FRAMES
BLACK_HOLE_LAYERS = BLACK_HOLE_COLLAPSE_LAYER + BLACK_HOLE_COLLAPSE_FRAMES

def content_rows(surface):
    """(top, bottom) of the rows holding visible pixels."""
    alpha = pygame.surfarray.pixels_alpha(surface)
    rows = np.where(alpha.max(axis=0) > 10)[0]
    return int(rows[0]), int(rows[-1]) + 1

def premultiplied(surface):
    """Colour times alpha, so smooth filtering never bleeds the colour of fully transparent pixels into the edges (the
    shader treats these layers as premultiplied)."""
    surface = surface.copy()
    rgb = pygame.surfarray.pixels3d(surface)
    alpha = pygame.surfarray.pixels_alpha(surface)
    rgb[...] = (rgb.astype(np.uint16) * alpha[..., None] // 255).astype(np.uint8)
    del rgb, alpha
    return surface

def to_layer(surface):
    #premultiply first: smoothscale on straight alpha would bleed transparent pixels' colour into the edges
    return pygame.transform.smoothscale(premultiplied(surface), (BLACK_HOLE_LAYER_SIZE, BLACK_HOLE_LAYER_SIZE))

def cut_sequence(path, frames):
    """A row of `frames` frames on an even pitch (the sheet width / frames), each frame centred in its cell. Every cell is
    cut as the same square around the band holding the effect, so frames keep their size relative to each other."""
    sheet = pygame.image.load(path).convert_alpha()
    pitch = sheet.get_width() / frames
    top, bottom = content_rows(sheet)
    side = int(max(pitch, bottom - top)) + 2
    middle_y = (top + bottom) / 2
    layers = []
    for frame in range(frames):
        cell_left = int(round(pitch * frame))
        cell_width = int(round(pitch * (frame + 1))) - cell_left
        canvas = pygame.Surface((side, side), pygame.SRCALPHA)
        source = pygame.Rect(cell_left, int(middle_y - side / 2), cell_width, side).clip(sheet.get_rect())
        canvas.blit(sheet, ((side - cell_width) // 2, source.top - int(middle_y - side / 2)), source)
        layers.append(to_layer(canvas))
    return layers

def load_black_hole_layers():
    disc = pygame.image.load("images/projectiles/black_hole/disc.png").convert_alpha()
    layers = [to_layer(disc)]
    layers += cut_sequence("images/projectiles/black_hole/open.png", BLACK_HOLE_OPEN_FRAMES)
    layers += cut_sequence("images/projectiles/black_hole/collapse.png", BLACK_HOLE_COLLAPSE_FRAMES)
    assert len(layers) == BLACK_HOLE_LAYERS
    return layers
