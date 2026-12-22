#CPU half of the runic menu text: renders a ComicRunes string into an RGBA surface the gui shader's runic effect (3)
#lights and colours. Channels: A = glyph (1 px bolder than the font), R = blurred glyph used as a height map (rounded,
#tube-like strokes), G = soft drop shadow (blurred glyph shifted down-right), B = halo (a wide blur of the glyph, ~1 at
#the strokes, fading outward; the shader draws the crimson hover glow from it).
#Pure: pygame + numpy only, no GL and no window, so it can be rendered and compared offscreen.
import numpy as np
import pygame

FONT_PATH = "fonts/ComicRunes.ttf"
PADDING = 14            #>= halo blur reach (3 * HALO_SIGMA ~11) + 2: textures repeat, edge texels must stay empty
HEIGHT_SIGMA = 1.6      #blur of the height map: how round the strokes look
SHADOW_SIGMA = 1.3      #softness of the drop shadow
SHADOW_OFFSET = 3, 4    #px right, down (measured on new_game_01.png)
SHADOW_STRENGTH = 0.8
HALO_SIGMA = 3.5        #reach of the hover halo around the strokes
HALO_GAIN = 2.2         #a thin stroke blurred this wide drops to ~0.3-0.5; scaled so the halo is ~1 right at the strokes
fonts = {}

def get_font(size):
    if size not in fonts:
        if not pygame.font.get_init():
            pygame.font.init()
        fonts[size] = pygame.font.Font(FONT_PATH, size)
    return fonts[size]

def gaussian_blur(image, sigma):
    radius = int(sigma * 3 + 0.5)
    x = np.arange(-radius, radius + 1)
    kernel = np.exp(-x**2 / (2 * sigma**2))
    kernel /= kernel.sum()
    padded = np.pad(image, radius)
    blurred = np.apply_along_axis(lambda row: np.convolve(row, kernel, mode="valid"), 1, padded)
    return np.apply_along_axis(lambda col: np.convolve(col, kernel, mode="valid"), 0, blurred)

def embolden(mask):
    """~1 px bolder: average of the mask and its 3x3 maximum (half a pixel on each side)."""
    padded = np.pad(mask, 1)
    h, w = mask.shape
    neighbours = np.max([padded[dy:dy+h, dx:dx+w] for dy in range(3) for dx in range(3)], axis=0)
    return (mask + neighbours) / 2

def render_glyph_maps(text, size):
    """Text -> RGBA surface (see the module comment for the channels)."""
    glyphs = get_font(size).render(text, True, (255, 255, 255))
    w, h = glyphs.get_width() + 2*PADDING, glyphs.get_height() + 2*PADDING
    w, h = w + w % 2, h + h % 2  #even sizes: a quad centred on a whole pixel then has whole-pixel edges (1:1 texels)
    mask = np.zeros((w, h))  #surfarray layout: [x][y]
    if glyphs.get_width() > 0:
        mask[PADDING:PADDING + glyphs.get_width(), PADDING:PADDING + glyphs.get_height()] = pygame.surfarray.array_alpha(glyphs) / 255
    mask = embolden(mask)

    height = gaussian_blur(mask, HEIGHT_SIGMA)
    shifted = np.zeros_like(mask)
    dx, dy = SHADOW_OFFSET
    shifted[dx:, dy:] = mask[:w - dx, :h - dy]
    shadow = np.clip(gaussian_blur(shifted, SHADOW_SIGMA) * SHADOW_STRENGTH, 0, 1)
    halo = np.clip(gaussian_blur(mask, HALO_SIGMA) * HALO_GAIN, 0, 1)

    surface = pygame.Surface((w, h), pygame.SRCALPHA)
    rgb = pygame.surfarray.pixels3d(surface)
    rgb[:, :, 0] = np.clip(height * 255, 0, 255).astype(np.uint8)
    rgb[:, :, 1] = np.clip(shadow * 255, 0, 255).astype(np.uint8)
    rgb[:, :, 2] = np.clip(halo * 255, 0, 255).astype(np.uint8)
    del rgb
    alpha = pygame.surfarray.pixels_alpha(surface)
    alpha[:, :] = np.clip(mask * 255, 0, 255).astype(np.uint8)
    del alpha
    return surface
