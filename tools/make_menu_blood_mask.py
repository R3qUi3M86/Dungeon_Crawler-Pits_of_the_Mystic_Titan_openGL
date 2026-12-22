#Builds the menu background's blood mask (images/menu/main_blood.png) from the painting (images/menu/main.png), without
#opening the game window. The mask is layer 1 of the background's texture array; gui shader effect 4 (utilities/shader.py
#MenuBlood) lights the blood with it:
#  R = how wet the blood is (red-dominant pixels, soft edged)
#  G = how much the fire on the right lights it (R times the fire's reach)
#  B = 0, reserved
#The auto pass is a starting point: it still catches some skin and misses dark floor pools, so the file is meant to be
#cleaned up by hand afterwards. That is why the tool refuses to overwrite an existing mask without --force.
#Run from the repo root:
#  ./venv/Scripts/python.exe tools/make_menu_blood_mask.py [--force] [--preview <path>]
#--preview writes the painting with the mask in bright green (keep it out of images/, the build copies every .png there).
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame

PAINTING = "images/menu/main.png"
MASK = "images/menu/main_blood.png"

#Blood = red clearly above green and blue, with green and blue about equal (skin, fire and gold are orange: green well
#above blue), and not too dark to tell. Each test is a soft ramp (low, high).
REDNESS_RAMP = (0.38, 0.55)     #(r - max(g, b)) / r
MIN_RED_RAMP = (22, 42)         #r
GREEN_BLUE_GAP_RAMP = (0.45, 0.25)  #|g - b| / r: near 0 for blood, large for orange (the ramp falls)
BLUR_PASSES = 2                 #3x3 box blur passes for a soft edge

#Rectangles (x0, y0, x1, y1) that are never blood: the hero's skin (chest, belly, face under the helmet, thighs, knees).
#His bloody hands and the sword stay outside them.
EXCLUDE_BOXES = [
    (1005, 160, 1140, 530),     #the hero from the helmet down to the greaves
]

#The fire's reach for G: full inside the core box, falling off over FIRE_FALLOFF px around it, FIRE_FLOOR elsewhere
FIRE_CORE = (930, 380, 1330, 580)   #(x0, y0, x1, y1): the flames and glow behind and right of the hero
FIRE_FALLOFF = 260.0
FIRE_FLOOR = 0.08                   #the cold left side still gets a trace of warmth


def ramp(value, low, high):
    return np.clip((value - low) / (high - low), 0.0, 1.0)


def box_blur(m):
    padded = np.pad(m, 1, mode="edge")
    w, h = m.shape
    return sum(padded[dx:dx + w, dy:dy + h] for dx in range(3) for dy in range(3)) / 9.0


def build_mask(painting):
    """painting: pygame Surface. Returns the mask as a float array [x, y, 3] in 0..1."""
    rgb = pygame.surfarray.array3d(painting).astype(np.float32)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    safe_r = np.maximum(r, 1.0)
    wet = (ramp((r - np.maximum(g, b)) / safe_r, *REDNESS_RAMP)
           * ramp(r, *MIN_RED_RAMP)
           * ramp(np.abs(g - b) / safe_r, *GREEN_BLUE_GAP_RAMP))
    for x0, y0, x1, y1 in EXCLUDE_BOXES:
        wet[x0:x1, y0:y1] = 0.0
    for _ in range(BLUR_PASSES):
        wet = box_blur(wet)

    w, h = wet.shape
    xs = np.arange(w, dtype=np.float32)[:, None]
    ys = np.arange(h, dtype=np.float32)[None, :]
    x0, y0, x1, y1 = FIRE_CORE
    dx = np.maximum(np.maximum(x0 - xs, xs - x1), 0.0)
    dy = np.maximum(np.maximum(y0 - ys, ys - y1), 0.0)
    reach = np.clip(1.0 - np.sqrt(dx * dx + dy * dy) / FIRE_FALLOFF, 0.0, 1.0)
    reach = FIRE_FLOOR + (1.0 - FIRE_FLOOR) * reach * reach * (3.0 - 2.0 * reach)  #smoothstep

    mask = np.zeros((w, h, 3), dtype=np.float32)
    mask[..., 0] = wet
    mask[..., 1] = wet * reach
    return mask


def main():
    parser = argparse.ArgumentParser(description="Build the menu background's blood mask")
    parser.add_argument("--force", action="store_true", help="overwrite an existing (maybe hand-edited) mask")
    parser.add_argument("--preview", help="also write the painting with the mask overlaid in green to this path")
    args = parser.parse_args()

    if os.path.exists(MASK) and not args.force:
        print(f"{MASK} already exists (it may be hand-edited); not overwriting. Use --force to rebuild it.")
        return 1

    pygame.init()
    painting = pygame.image.load(PAINTING)
    mask = build_mask(painting)
    pygame.image.save(pygame.surfarray.make_surface((mask * 255.0 + 0.5).astype(np.uint8)), MASK)
    print(f"wrote {MASK} ({painting.get_width()}x{painting.get_height()}, "
          f"{int((mask[..., 0] > 0.5).sum())} px of blood)")

    if args.preview:
        rgb = pygame.surfarray.array3d(painting).astype(np.float32)
        rgb[..., 1] = np.maximum(rgb[..., 1], mask[..., 0] * 255.0)
        pygame.image.save(pygame.surfarray.make_surface(rgb.astype(np.uint8)), args.preview)
        print(f"wrote the preview {args.preview}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
