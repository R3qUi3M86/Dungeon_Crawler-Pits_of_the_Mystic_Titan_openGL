#Headless check of the runic menu text (utilities/runic_glyphs.py), without opening the game window: every string the
#menus draw renders, its glyph maps (A glyph, R height, G shadow, B halo) stay inside the texture padding (textures
#repeat, so the outer texels must be empty in every channel), the halo is there, sizes are even, and the hover boxes
#(the glyph box, RunicText.hit_rect) of buttons stacked above each other don't overlap.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_menu_text.py
#Exits 1 on the first broken rule.
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame
from utilities.runic_glyphs import render_glyph_maps, PADDING

#(text, size) for everything the menus draw; dynamic texts use their longest realistic form
MENU_STRINGS = [
    #main / pause / settings / yes-no
    ("Gorefall", 110),
    ("New game", 62), ("Settings", 62), ("Quit", 62), ("Resume", 62), ("Leave game", 62),
    ("Effects", 62), ("Music", 62), ("Back", 62), ("Yes", 62), ("No", 62),
    ("Settings", 64), ("Game paused", 64), ("Sound volume", 56),
    ("Do you want to leave", 52), ("the current game?", 52),
    ("Are you sure you want", 52), ("to quit the game?", 52),
    #victory
    ("You have defeated", 44), ("the Iron Lich and placed", 44), ("his eye back in its place.", 44),
    ("The gate to the underworld", 44), ("is now closed for good.", 44),
    #results / map select
    ("You have fallen", 78), ("on Floor 5", 52), ("Score  123456", 66), ("Gold collected  9999", 38),
    ("Best runs", 52), ("1.  123456   Victory   59:59", 36), ("Practice run - not saved", 36),
    ("New run", 62), ("Main menu", 62), ("Choose your descent", 66), ("Only Floor 1 runs are ranked", 32),
    ("Old level 3", 56), ("Boss floor", 56),
    #upgrade / shop
    ("Floor 5 cleared", 66), ("Choose an upgrade", 44), ("Click a card, or use the arrows and Enter", 30),
    ("Card", 44), ("+25% damage  (2 -> 3)", 28),
    ("The Tollkeeper", 66), ("Gold  9999", 44), ("Click a ware to pay for it, Esc or Descend to go on", 30),
    ("Thunder stone", 44), ("120 gold  (owned 3)", 28), ("Descend", 56),
]

#Buttons stacked above each other: (size, [(text, centre y), ...]) in screen order
STACKS = [
    (62, [("New game", 310), ("Settings", 400), ("Quit", 490)]),
    (62, [("Resume", 310), ("Settings", 400), ("Leave game", 490)]),
    (62, [("Effects", 380), ("Music", 470)]),
    (44, [("Thunder stone", 300), ("Ettin heart", 358)]),  #shop rows (menu.SHOP_ROW_STEP 58)
    (56, [("Floor 1", 210), ("Boss floor", 278)]),         #map select (menu.MAP_BUTTON_STEP 68)
]

def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)

def hit_box(text, size, center_y):
    """The glyph box like RunicText.hit_rect: the rendered surface without PADDING."""
    w, h = render_glyph_maps(text, size).get_size()
    return pygame.Rect(0, 0, w - 2*PADDING, h - 2*PADDING).move(-(w - 2*PADDING)//2, center_y - (h - 2*PADDING)//2)

def main():
    pygame.font.init()
    for text, size in MENU_STRINGS:
        surface = render_glyph_maps(text, size)
        w, h = surface.get_size()
        if w % 2 or h % 2:
            fail(f"'{text}' @{size}: odd size {w}x{h}")
        rgb = pygame.surfarray.array3d(surface)
        alpha = pygame.surfarray.array_alpha(surface)
        maps = np.dstack([rgb, alpha])
        border = np.concatenate([maps[0], maps[-1], maps[:, 0], maps[:, -1]])
        if border.any():
            channel = "RGBA"[int(np.nonzero(border)[1][0])]
            fail(f"'{text}' @{size}: channel {channel} reaches the texture edge (raise PADDING)")
        if not maps[:, :, 2].any():
            fail(f"'{text}' @{size}: no halo in channel B")
        if maps[:, :, 2].max() < 200:
            fail(f"'{text}' @{size}: halo peak {maps[:, :, 2].max()} < 200 (raise HALO_GAIN)")

    for size, buttons in STACKS:
        boxes = [(text, hit_box(text, size, y)) for text, y in buttons]
        for (upper, a), (lower, b) in zip(boxes, boxes[1:]):
            if a.colliderect(b):
                fail(f"hover boxes of '{upper}' and '{lower}' @{size} overlap ({a.bottom - b.top} px)")

    print(f"OK: {len(MENU_STRINGS)} strings, {len(STACKS)} button stacks, PADDING {PADDING}")

if __name__ == "__main__":
    main()
