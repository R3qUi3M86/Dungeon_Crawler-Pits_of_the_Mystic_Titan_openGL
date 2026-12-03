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

Static level lights (lava) are set once per level with set_static_lights and
join the per-frame set when they are within reach of the screen. They only
light their surroundings: they cast no silhouette shadows (casts_shadow).
"""
import itertools
import math
import time
import numpy as np

MAX_LIGHTS = 100        # must match the uniform array size in utilities/shader.py
GROUND_SQUASH = 0.547   # single source: injected into the GLSL in utilities/shader.py, imported by monster.py

count = 0
hero_light_index = -1   # index of the hero's lantern in the arrays, -1 if none
positions_radii_heights = np.zeros((0, 4), np.float32)   # ground x, ground y, radius, height
colors_intensities = np.zeros((0, 4), np.float32)   # r, g, b, intensity
casts_shadow = np.zeros(0, bool)                     # per light: may it cast character silhouettes

# Static level lights (lava): rows like the per-frame arrays plus a pulse phase per light
STATIC_REACH_X = 640 + 64   # half the screen width plus a margin: static lights farther than this
STATIC_REACH_Y = 360 + 64   # (plus their radius) from the hero cannot light anything on screen
STATIC_PULSE_DEPTH = 0.15   # static lights pulse slowly by +-15% of their intensity
STATIC_PULSE_SPEED = 1.3    # radians per second
static_positions = np.zeros((0, 4))
static_colors = np.zeros((0, 4))
static_phases = np.zeros(0)


def set_static_lights(rows):
    """Replace the level's static lights; rows are ((x, y, radius, height), (r, g, b, intensity))."""
    global static_positions, static_colors, static_phases
    static_positions = np.array([row[0] for row in rows], np.float64).reshape(-1, 4)
    static_colors = np.array([row[1] for row in rows], np.float64).reshape(-1, 4)
    static_phases = np.random.uniform(0.0, 2.0 * math.pi, len(rows))


def _static_rows_near(hero_x, hero_y):
    if len(static_positions) == 0:
        return []
    reach = static_positions[:, 2]
    near = np.flatnonzero((np.abs(static_positions[:, 0] - hero_x) < STATIC_REACH_X + reach)
                          & (np.abs(static_positions[:, 1] - hero_y) < STATIC_REACH_Y + reach * GROUND_SQUASH))
    if len(near) == 0:
        return []
    colors = static_colors[near].copy()
    colors[:, 3] *= 1.0 + STATIC_PULSE_DEPTH * np.sin(time.perf_counter() * STATIC_PULSE_SPEED + static_phases[near])
    return [(position, color, False) for position, color in zip(static_positions[near].tolist(), colors.tolist())]


def _emits_light(entity):
    return getattr(entity, "is_light_source", False) and not getattr(entity, "is_destroyed", False)


def _light_row(entity):
    x, y = entity.map_position
    r, g, bl = getattr(entity, "light_color", (1.0, 1.0, 1.0))
    return (x, y, entity.light_radius, getattr(entity, "light_height", 0.0)), (r, g, bl, entity.light_intensity), True


def collect(hero, characters, items, projectiles=(), effects=()):
    """Rebuild this frame's light set.

    The hero's lantern (if lit) is always index 0. The remaining lights are
    capped at MAX_LIGHTS, keeping the ones nearest to the hero.
    """
    global count, hero_light_index, positions_radii_heights, colors_intensities, casts_shadow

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
                others.extend((position, color, True) for position, color in extra)
    others.extend(_static_rows_near(*hero.map_position))

    room = MAX_LIGHTS - len(rows)
    if len(others) > room:
        hx, hy = hero.map_position
        others.sort(key=lambda row: (row[0][0] - hx) ** 2 + ((row[0][1] - hy) / GROUND_SQUASH) ** 2)  #true ground distance
        others = others[:room]
    rows.extend(others)

    count = len(rows)
    if count:
        positions_radii_heights = np.array([row[0] for row in rows], np.float32)
        colors_intensities = np.array([row[1] for row in rows], np.float32)
        casts_shadow = np.array([row[2] for row in rows], bool)
    else:
        positions_radii_heights = np.zeros((0, 4), np.float32)
        colors_intensities = np.zeros((0, 4), np.float32)
        casts_shadow = np.zeros(0, bool)


### Silhouette shadows: per-caster light selection ###
K = 3                   # silhouettes per character (its K strongest lights)
SHADOW_MAX = 0.5       # silhouette opacity under a fully bright light
LIGHT_SOFTNESS = 2.0    # single source: uploaded as the lightSoftness uniform by utilities/shader.py; darkness follows the light's on-screen brightness
HANDOFF_WIDTH = 0.06    # strength margin over the (K+1)-th light across which a silhouette fades in
MIN_STRENGTH = 0.004    # weaker lights cast no silhouette
NEAR_FADE = 24.0        # px of ground distance over which a light right at the caster fades its silhouette out
LEN_MIN = 1.1           # shadow length / sprite height right next to the light (torches sit at about head height)
LEN_MAX = 2.8           # ... at the edge of the light's radius
CASTER_HEIGHT = 40.0    # height (px) at which a caster's received light is measured: mid-body


def _smoothstep01(x):
    """smoothstep(0, 1, x); np.minimum/np.maximum because np.clip is several times slower on small arrays"""
    t = np.minimum(np.maximum(x, 0.0), 1.0)
    return t * t * (3.0 - 2.0 * t)


def shadow_casts(caster_ground_xy, exclude_index_per_caster):
    """Pick each caster's K strongest lights and turn them into silhouette shadow parameters.

    caster_ground_xy: C x 2 ground points; exclude_index_per_caster: (C,) light index the caster ignores
    (the hero passes its own lantern), -1 for none.
    Returns six C x K float arrays: opacity, g (gx, gy), w (wx, wy), view_angle.
      g: screen-space direction the sprite's height is laid along (ground direction away from the light,
         times the shadow length ratio, y squashed); w: screen-space direction the sprite's width is laid
         along (ground perpendicular (u.y, -u.x), y squashed); view_angle: the light's view direction in
         degrees in true ground space (0 = looking east, 90 = north). Opacity 0 means no silhouette.
    Strength maths is calcPointLight in utilities/shader.py (keep in sync), evaluated at the caster's
    ground point, CASTER_HEIGHT above the floor. Vectorised: no Python loop over lights.
    """
    caster_count = len(caster_ground_xy)
    casters = np.fromiter(itertools.chain.from_iterable(caster_ground_xy), np.float64, caster_count * 2)  # x0 y0 x1 y1...
    results = np.zeros((6, caster_count, K))  # opacity, gx, gy, wx, wy, view_angle
    if caster_count == 0 or count == 0:
        return tuple(results)

    lights = positions_radii_heights.astype(np.float64)  # float64: python-float scalar maths on float32 is slower
    intensities = np.where(casts_shadow, colors_intensities[:, 3], 0.0)  # glow-only lights (lava) pick no silhouettes
    if count < K + 1:  # pad with dead lights so there is always a (K+1)-th strength to compare against
        pad = K + 1 - count
        lights = np.vstack([lights, np.tile([0.0, 0.0, 1.0, 0.0], (pad, 1))])
        intensities = np.concatenate([intensities, np.zeros(pad)])

    # light -> caster deltas in true ground space (screen y divided by GROUND_SQUASH), C x N
    dx = casters[0::2, None] - lights[:, 0]
    dy = (casters[1::2, None] - lights[:, 1]) * (1.0 / GROUND_SQUASH)
    ground_sq = dx * dx + dy * dy
    falloff = intensities * np.maximum(1.0 - np.sqrt(ground_sq + (CASTER_HEIGHT - lights[:, 3]) ** 2) / lights[:, 2], 0.0)
    strength = falloff * falloff

    exclude = np.asarray(exclude_index_per_caster).reshape(-1)
    excluded = np.flatnonzero(exclude >= 0)
    strength[excluded, exclude[excluded]] = 0.0

    # most casters stand in the dark: only the ones with a usable light go through the sort
    lit = np.flatnonzero(strength.max(axis=1) >= MIN_STRENGTH)
    if len(lit) == 0:
        return tuple(results)
    strength = strength[lit]

    order = np.argsort(-strength, axis=1)[:, :K + 1]
    rows = np.arange(len(lit))[:, None]
    sorted_strength = strength[rows, order]
    top = order[:, :K]
    top_strength = sorted_strength[:, :K]
    lit_rows = lit[:, None]
    top_dx = dx[lit_rows, top]
    top_dy = dy[lit_rows, top]
    top_ground = np.sqrt(ground_sq[lit_rows, top])

    # darkness follows how bright the light looks (the shader's soft ceiling), not the steeper raw strength,
    # so long shadows at middle distances stay visible and still fade out at the light's edge
    opacity = (SHADOW_MAX * (1.0 - np.exp(-LIGHT_SOFTNESS * top_strength))
               * _smoothstep01((top_strength - sorted_strength[:, K:K + 1]) * (1.0 / HANDOFF_WIDTH))
               * _smoothstep01(top_ground * (1.0 / NEAR_FADE)))
    opacity[top_strength < MIN_STRENGTH] = 0.0

    # unit light->caster direction; a light right on the caster gives |u| <= 1 (never NaN) and opacity 0
    inv_ground = 1.0 / np.maximum(top_ground, 1e-6)
    ux = top_dx * inv_ground
    uy = top_dy * inv_ground
    length = LEN_MIN + (LEN_MAX - LEN_MIN) * np.minimum(top_ground / lights[top, 2], 1.0)

    results[0, lit] = opacity
    results[1, lit] = ux * length                    # g: along the ground away from the light, screen y squashed
    results[2, lit] = uy * (length * GROUND_SQUASH)
    results[3, lit] = uy                             # w: ground perpendicular (u.y, -u.x), screen y squashed
    results[4, lit] = ux * -GROUND_SQUASH
    results[5, lit] = np.degrees(np.arctan2(uy, ux))
    return tuple(results)
