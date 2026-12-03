"""Smoke-run autoplay (PITS_SMOKE_AUTOPLAY=1 together with PITS_SMOKE=<frames>).

A seeded scripted player that exercises the combat paths headless, so the smoke run catches exceptions in code the
plain smoke run never reaches (it presses no keys). It writes the same hero state the real input functions write
(speed_vector, is_attacking, the dash trigger) and aims through util.aim_override; it never fakes pygame events and
never moves the OS cursor. Seed: PITS_SMOKE_SEED (default 1). Extended phase by phase (pull, lava launch, combos).
"""
import math
import os
import random
from settings import player_position
from utilities import entity_manager
from utilities import util

GROUND_SQUASH_Y = 0.55
ATTACK_RANGE = 60      #ground px: closer than this the script stops and attacks
DASH_EVERY = 60        #frames between dash attempts
SWITCH_EVERY = 300     #frames between weapon switches

rng = random.Random(int(os.environ.get("PITS_SMOKE_SEED", "1")))
frame = 0


def nearest_target(hero):
    best = None
    best_distance = None
    for monster in entity_manager.far_proximity_character_list:
        if not monster.is_living or monster.is_summoned:
            continue
        dx = monster.map_position[0] - hero.map_position[0]
        dy = (monster.map_position[1] - hero.map_position[1]) / GROUND_SQUASH_Y
        distance = math.hypot(dx, dy)
        if best is None or distance < best_distance:
            best = monster
            best_distance = distance
    return best, best_distance

def step(switch_weapon, resurrect):
    """Once per frame, after the real input functions."""
    global frame
    frame += 1
    hero = entity_manager.hero

    if not hero.is_living:
        if hero.is_dead:
            resurrect()  #keep the run going for all its frames, as the P key does
        return

    target, distance = nearest_target(hero)
    if target is None:
        util.aim_override = None
        return

    dx = target.map_position[0] - hero.map_position[0]
    dy = target.map_position[1] - hero.map_position[1]
    util.aim_override = (player_position[0] + dx, player_position[1] - dy)  #screen y points down
    ground = (dx, dy / GROUND_SQUASH_Y)

    if frame % SWITCH_EVERY == 0:
        switch_weapon(rng.randrange(3))

    if frame % DASH_EVERY == 0 and (not hero.is_attacking or rng.random() < 0.5):
        #dash past the target at a slant, or straight at it; half the mid-swing attempts exercise the swing cancel
        angle = math.atan2(ground[1], ground[0]) + rng.choice((-0.6, 0.6, 0.0))
        hero.start_dash((math.cos(angle), math.sin(angle)))

    if hero.is_dashing:
        return

    if distance > ATTACK_RANGE:
        length = math.hypot(*ground)
        hero.speed_vector = ground[0] / length * hero.speed, ground[1] / length * hero.speed * GROUND_SQUASH_Y
    else:
        hero.speed_vector = 0, 0
        hero.is_in_pain = False
        hero.is_attacking = True
