"""Per-frame light collection.

Builds the set of lights for the current frame once, before any instance
buffer is generated, so that the shader upload (and later the shadow maths)
all read from the same capped, ordered set.

No GL calls in here on purpose: this module is pure Python + numpy.

Light model (must stay in sync with calcPointLight in utilities/shader.py):
every light is a point light standing on the emitting entity's ground point
(map_position), raised `light_height` px above the floor, reaching
`light_radius` px in true ground distance (screen y distances are divided by
GROUND_SQUASH to undo the floor's foreshortening). A lit point's strength is
(intensity * max(1 - dist3d / radius, 0)) ** 2, where dist3d combines that
ground distance with the height difference.

An entity may additionally expose `extra_lights`: a list of ready-made light
rows ((x, y, radius, height), (r, g, b, intensity)) for lights it owns that are
not at its ground point (e.g. the Iron Lich's eyes while attacking).
"""
import numpy as np

MAX_LIGHTS = 100        # must match the uniform array size in utilities/shader.py
GROUND_SQUASH = 0.547   # must match GROUND_SQUASH in utilities/shader.py

count = 0
hero_light_index = -1   # index of the hero's lantern in the arrays, -1 if none
positions_radii_heights = np.zeros((0, 4), np.float32)   # ground x, ground y, radius, height
colors_intensities = np.zeros((0, 4), np.float32)   # r, g, b, intensity


def _emits_light(entity):
    return getattr(entity, "is_light_source", False) and not getattr(entity, "is_destroyed", False)


def _light_row(entity):
    x, y = entity.map_position
    r, g, bl = getattr(entity, "light_color", (1.0, 1.0, 1.0))
    return (x, y, entity.light_radius, getattr(entity, "light_height", 0.0)), (r, g, bl, entity.light_intensity)


def collect(hero, characters, items, projectiles=(), effects=()):
    """Rebuild this frame's light set.

    The hero's lantern (if lit) is always index 0. The remaining lights are
    capped at MAX_LIGHTS, keeping the ones nearest to the hero.
    """
    global count, hero_light_index, positions_radii_heights, colors_intensities

    emitters = []
    hero_light_index = -1
    if _emits_light(hero):
        emitters.append(hero)
        hero_light_index = 0

    rows = [_light_row(entity) for entity in emitters]
    others = []
    for group in (characters, items, projectiles, effects):
        for entity in group:
            if entity is hero:
                continue
            if _emits_light(entity):
                others.append(_light_row(entity))
            extra = getattr(entity, "extra_lights", None)
            if extra:
                others.extend(extra)

    room = MAX_LIGHTS - len(rows)
    if len(others) > room:
        hx, hy = hero.map_position
        others.sort(key=lambda row: (row[0][0] - hx) ** 2 + (row[0][1] - hy) ** 2)
        others = others[:room]
    rows.extend(others)

    count = len(rows)
    if count:
        positions_radii_heights = np.array([row[0] for row in rows], np.float32)
        colors_intensities = np.array([row[1] for row in rows], np.float32)
    else:
        positions_radii_heights = np.zeros((0, 4), np.float32)
        colors_intensities = np.zeros((0, 4), np.float32)
