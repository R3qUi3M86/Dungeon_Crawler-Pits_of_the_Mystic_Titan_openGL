"""Hit feedback: hit-stop, screen shake and the hit flash on characters (white on monsters, red on the hero).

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

# Hit flash: peak = how far towards the flash colour (1 = solid), ms = total visible time (hold included)
# hold = held at its peak this long, then eases out over the rest of its length. The monster holds match their
# hit-stop, so a heavy flash stays fully lit through the whole freeze while a light one is already fading
FLASH_HOLD_MS = 40         # hero
FLASH_LIGHT_PEAK = 0.35
FLASH_LIGHT_HOLD_MS = HITSTOP_HIT_MS
FLASH_LIGHT_MS = 150
FLASH_HEAVY_PEAK = 0.85
FLASH_HEAVY_HOLD_MS = HITSTOP_HEAVY_MS
FLASH_HEAVY_MS = 320
FLASH_KILL_PEAK = 0.95
FLASH_KILL_HOLD_MS = HITSTOP_KILL_MS
FLASH_KILL_MS = 380
FLASH_TICK_PEAK = 0.5      # damage over time (black hole bites): flash only
FLASH_TICK_MS = 200
HERO_FLASH_PEAK_MIN = 0.4  # hero (red): scaled by damage as a share of max health
HERO_FLASH_PEAK_MAX = 0.9
HERO_FLASH_MS_MIN = 220
HERO_FLASH_MS_MAX = 320
HERO_FLASH_FULL_SHARE = 0.25  # a hit worth this share of max health (or more) flashes at full strength

hitstop_until = 0
trauma = 0.0
last_update = time.get_ticks()
flashes = {}               # id(sprite) -> [sprite, start_ms, peak, length_ms, hold_ms]


def hit_stop(ms):
    global hitstop_until
    hitstop_until = max(hitstop_until, time.get_ticks() + ms)

def shake(strength):
    global trauma
    trauma = min(1.0, max(trauma, strength))

def flash_value(entry, now):
    """Current strength of a flash: its peak during the hold, then an ease-out fade to 0 at the end of its length."""
    _, start, peak, length_ms, hold_ms = entry
    elapsed = now - start
    if elapsed < hold_ms:
        return peak
    progress = (elapsed - hold_ms) / max(1, length_ms - hold_ms)
    if progress >= 1:
        return 0.0
    return peak * (1 - progress) * (1 - progress)

def flash(sprite, peak, length_ms, tint=0.0, hold_ms=FLASH_HOLD_MS):
    """Start a hit flash (color[0] = strength, color[2] = tint: 0 white, 1 hero red). A flash that is still
    stronger than the new peak keeps going; otherwise (a tie included) the new one replaces it."""
    now = time.get_ticks()
    entry = flashes.get(id(sprite))
    if entry is not None and flash_value(entry, now) > peak:
        return
    flashes[id(sprite)] = [sprite, now, peak, length_ms, hold_ms]
    sprite.color[0] = peak
    sprite.color[2] = tint

def monster_tick(sprite, killed=False):
    """A light damage-over-time hit (black hole bites): a flash only, no hit-stop and no shake. A killing tick gets the
    kill flash, as every other killing hit does."""
    if killed:
        flash(sprite, FLASH_KILL_PEAK, FLASH_KILL_MS, hold_ms=FLASH_KILL_HOLD_MS)
    else:
        flash(sprite, FLASH_TICK_PEAK, FLASH_TICK_MS)

def monster_hit(sprite, killed, heavy=False):
    if killed:
        flash(sprite, FLASH_KILL_PEAK, FLASH_KILL_MS, hold_ms=FLASH_KILL_HOLD_MS)
    elif heavy:
        flash(sprite, FLASH_HEAVY_PEAK, FLASH_HEAVY_MS, hold_ms=FLASH_HEAVY_HOLD_MS)
    else:
        flash(sprite, FLASH_LIGHT_PEAK, FLASH_LIGHT_MS, hold_ms=FLASH_LIGHT_HOLD_MS)
    if killed:
        hit_stop(HITSTOP_KILL_MS)
        shake(SHAKE_KILL)
    elif heavy:
        hit_stop(HITSTOP_HEAVY_MS)
        shake(SHAKE_HEAVY)
    else:
        hit_stop(HITSTOP_HIT_MS)
        shake(SHAKE_HIT)

def hero_hit(hero, damage):
    share = min(1.0, max(0, damage) / (HERO_FLASH_FULL_SHARE * hero.maxhealth))
    peak = HERO_FLASH_PEAK_MIN + (HERO_FLASH_PEAK_MAX - HERO_FLASH_PEAK_MIN) * share
    length_ms = HERO_FLASH_MS_MIN + (HERO_FLASH_MS_MAX - HERO_FLASH_MS_MIN) * share
    flash(hero, peak, length_ms, tint=1.0)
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
        sprite = flashes[key][0]
        value = flash_value(flashes[key], now)
        if value <= 0:
            sprite.color[0] = 0
            sprite.color[2] = 0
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
    for entry in flashes.values():
        entry[0].color[0] = 0
        entry[0].color[2] = 0
    flashes.clear()
    hitstop_until = 0
    trauma = 0.0
