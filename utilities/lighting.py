"""Per-frame light collection.

Builds the set of lights for the current frame once, before any instance
buffer is generated, so that the shader upload (and later the shadow maths)
all read from the same capped, ordered set.

No GL calls in here on purpose: this module is pure Python + numpy.

Light model (must stay in sync with calcPointLight in utilities/shader.py):
every light is an ellipse on the floor with semi-axes (a, b) in world px,
centred on the emitting entity's ground point (map_position), optionally
raised by `light_offset_y`, with intensity `light_intensity`.
"""
import numpy as np

MAX_LIGHTS = 100  # must match the uniform array size in utilities/shader.py

count = 0
hero_light_index = -1   # index of the hero's lantern in the arrays, -1 if none
positions_shapes = np.zeros((0, 4), np.float32)     # x, y, a, b
colors_intensities = np.zeros((0, 4), np.float32)   # r, g, b, intensity


def _emits_light(entity):
    return getattr(entity, "is_light_source", False) and not getattr(entity, "is_destroyed", False)


def _light_row(entity):
    x, y = entity.map_position
    y += getattr(entity, "light_offset_y", 0)
    a, b = entity.light_shape
    r, g, bl = getattr(entity, "light_color", (1.0, 1.0, 1.0))
    return (x, y, a, b), (r, g, bl, entity.light_intensity)


def collect(hero, characters, items, projectiles=(), effects=()):
    """Rebuild this frame's light set.

    The hero's lantern (if lit) is always index 0. The remaining lights are
    capped at MAX_LIGHTS, keeping the ones nearest to the hero.
    """
    global count, hero_light_index, positions_shapes, colors_intensities

    emitters = []
    hero_light_index = -1
    if _emits_light(hero):
        emitters.append(hero)
        hero_light_index = 0

    others = [entity
              for group in (characters, items, projectiles, effects)
              for entity in group
              if entity is not hero and _emits_light(entity)]

    room = MAX_LIGHTS - len(emitters)
    if len(others) > room:
        hx, hy = hero.map_position
        others.sort(key=lambda e: (e.map_position[0] - hx) ** 2 + (e.map_position[1] - hy) ** 2)
        others = others[:room]
    emitters.extend(others)

    count = len(emitters)
    if count:
        rows = [_light_row(entity) for entity in emitters]
        positions_shapes = np.array([row[0] for row in rows], np.float32)
        colors_intensities = np.array([row[1] for row in rows], np.float32)
    else:
        positions_shapes = np.zeros((0, 4), np.float32)
        colors_intensities = np.zeros((0, 4), np.float32)
