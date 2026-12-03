"""Hit feedback: hit-stop, screen shake and the white hit flash on characters.

GL-free. Everything here is timed in real milliseconds (pygame ticks), never in t_ctrl.dt, because a hit-stop
scales dt down and a dt-timed hit-stop would never end. Requests keep the strongest active value (no stacking), so
one sword swing hitting three monsters gives one hit-stop and one shake.
"""
import math
import random
from pygame import time

HITSTOP_TIME_SCALE = 0.05  # near-freeze, never 0: collision_manager.bump_entity_back divides by t_ctrl.dt
HITSTOP_HIT_MS = 50
HITSTOP_HEAVY_MS = 90
HITSTOP_KILL_MS = 110

SHAKE_HIT = 0.3            # trauma 0..1; the offset grows with trauma squared
SHAKE_HEAVY = 0.55
SHAKE_KILL = 0.6
SHAKE_HERO_HIT = 0.4
SHAKE_MAX_PX = 8.0
SHAKE_DECAY_PER_S = 2.5    # trauma lost per second

FLASH_MS = 120             # white flash fades from full to nothing over this time

hitstop_until = 0
trauma = 0.0
last_update = time.get_ticks()
flashes = {}               # id(sprite) -> [sprite, start_ms]
hit_count = 0              # monsters damaged with feedback (reported by the smoke run)


def hit_stop(ms):
    global hitstop_until
    hitstop_until = max(hitstop_until, time.get_ticks() + ms)

def shake(strength):
    global trauma
    trauma = min(1.0, max(trauma, strength))

def flash(sprite):
    flashes[id(sprite)] = [sprite, time.get_ticks()]
    sprite.color[0] = 1.0

def monster_hit(sprite, killed, heavy=False):
    global hit_count
    hit_count += 1
    flash(sprite)
    if killed:
        hit_stop(HITSTOP_KILL_MS)
        shake(SHAKE_KILL)
    elif heavy:
        hit_stop(HITSTOP_HEAVY_MS)
        shake(SHAKE_HEAVY)
    else:
        hit_stop(HITSTOP_HIT_MS)
        shake(SHAKE_HIT)

def hero_hit(hero):
    flash(hero)
    shake(SHAKE_HERO_HIT)

def update():
    """Once per frame: decay the shake and fade the flashes (real time)."""
    global trauma
    global last_update

    now = time.get_ticks()
    elapsed_s = (now - last_update) / 1000
    last_update = now
    trauma = max(0.0, trauma - SHAKE_DECAY_PER_S * elapsed_s)

    for key in list(flashes):
        sprite, start = flashes[key]
        value = 1.0 - (now - start) / FLASH_MS
        if value <= 0:
            sprite.color[0] = 0
            del flashes[key]
        else:
            sprite.color[0] = value

def time_scale():
    """Multiplier for t_ctrl.dt: HITSTOP_TIME_SCALE during a hit-stop, else 1. Never 0."""
    if time.get_ticks() < hitstop_until:
        return HITSTOP_TIME_SCALE
    return 1.0

def camera_offset():
    """Screen shake offset in px for the camera."""
    if trauma <= 0:
        return 0.0, 0.0
    amount = SHAKE_MAX_PX * trauma * trauma
    angle = random.uniform(0, 2 * math.pi)
    return amount * math.cos(angle), amount * math.sin(angle)

def reset():
    global hitstop_until
    global trauma
    for sprite, _ in flashes.values():
        sprite.color[0] = 0
    flashes.clear()
    hitstop_until = 0
    trauma = 0.0
