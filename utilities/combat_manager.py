from sounds import sound_player
from entities.projectiles.projectile import Projectile
from utilities import entity_manager
from utilities.constants import *
from utilities import util
from utilities import elites
from utilities import arena_manager

melee_hit_angle_margin = 30

def attack_monster_with_melee_attack(weapon, damage_modifer, heavy=False, arc_margin=melee_hit_angle_margin, reach=1.0):
    """Hit every monster within the hero's melee range (scaled by reach) and arc_margin degrees either side of the aim."""
    damage = max(0, weapon.damage + damage_modifer)  #a negative run-stat bonus never heals
    hit_monsters = []
    hero = entity_manager.hero
    hero.break_cloak()  #a swing that lands reveals the hero, also one started before drinking the elixir

    for character_sprite in entity_manager.far_proximity_character_list:
        if not (character_sprite.is_dead or character_sprite.is_overkilled or getattr(character_sprite, "is_sinking", False)
                or character_sprite.is_untargetable()  #Blinker vanished / Phasing intangible: the swing goes through
                or arena_manager.is_shut_out(character_sprite)):  #behind a sealed arena's field
            if is_in_melee_arc(character_sprite, arc_margin, reach):
                hit_monsters.append(character_sprite)

    #breakables (vases) in the swing break and fly off it
    for item in entity_manager.far_proximity_item_list:
        if item.is_destructible and not item.is_falling_apart and not item.is_destroyed and is_in_melee_arc(item, arc_margin, reach):
            direction = item.map_position[0] - hero.map_position[0], item.map_position[1] - hero.map_position[1]
            item.smash(direction, HEAVY_KNOCKBACK_PX if heavy else LIGHT_KNOCKBACK_PX)

    if hit_monsters:
        sound_player.play_melee_attack_sound(PLAYER, HIT)
        
        hero = entity_manager.hero
        for monster in hit_monsters:
            direction = monster.map_position[0] - hero.map_position[0], monster.map_position[1] - hero.map_position[1]
            monster.take_damage(damage, heavy=heavy, kind=DMG_MELEE, direction=direction)
            monster.apply_knockback(direction, HEAVY_KNOCKBACK_PX if heavy else LIGHT_KNOCKBACK_PX, heavy)
    else:
        sound_player.play_melee_attack_sound(PLAYER, MISS)

    entity_manager.wake_up_any_sleeping_monsters_in_far_proximity_matrix()

def is_in_melee_arc(target, arc_margin, reach):
    """Target (monster or item) within the hero's melee range (scaled by reach) and arc_margin degrees either side of the aim."""
    hero = entity_manager.hero
    mouse_pos = pygame.mouse.get_pos()
    target_angle = util.get_total_angle(hero.map_position, target.map_position)
    mouse_angle = util.get_total_angle((player_position[0], -player_position[1]),(mouse_pos[0], -mouse_pos[1]))
    left_margin_angle = target_angle + arc_margin
    right_margin_angle = target_angle - arc_margin

    if mouse_angle > 360 - arc_margin and target_angle < arc_margin:
        left_margin_angle += 360
        right_margin_angle += 360
    elif mouse_angle < arc_margin and target_angle > 360 - arc_margin:
        left_margin_angle -= 360
        right_margin_angle -= 360

    melee_range = hero.melee_range[0] * reach, hero.melee_range[1] * reach
    return left_margin_angle > mouse_angle > right_margin_angle and util.elipses_intersect(hero.map_position,target.map_position,melee_range,target.size)

def attack_monsters_with_ranged_weapon(weapon, damage_modifer):
    entity_manager.hero.break_cloak()  #a shot reveals the hero (before the wake-up below)
    cursor_location = pygame.mouse.get_pos()
    angle = util.get_total_angle(player_position, cursor_location)
    launch_projectile(entity_manager.hero.tile_index, entity_manager.hero.map_position, angle, weapon, PLAYER, damage_modifer)
    sound_player.play_ranged_attack_sound(weapon.NAME)
    entity_manager.wake_up_any_sleeping_monsters_in_far_proximity_matrix()

def launch_alt_projectile(projectile_name, weapon, damage_mult):
    """Hero alt attack: launch a named projectile at the cursor, damage (weapon + ranged modifier) x damage_mult."""
    hero = entity_manager.hero
    hero.break_cloak()  #the pierce shot (a charge released after drinking) and the black hole reveal the hero
    angle = util.get_total_angle(player_position, pygame.mouse.get_pos())
    damage = max(0, (weapon.damage + hero.ranged_damage_modifier) * damage_mult)
    new_projectile = Projectile(hero.tile_index, hero.map_position, damage, angle, projectile_name, PLAYER)
    entity_manager.put_projectile_in_matrices_and_lists(new_projectile)
    sound_player.play_ranged_attack_sound(weapon.NAME)
    entity_manager.wake_up_any_sleeping_monsters_in_far_proximity_matrix()
    return new_projectile

def attack_player_with_melee_attack(monster, weapon):
    hero = entity_manager.hero
    if (not arena_manager.is_shut_out(monster)  #no hit through a sealed arena's field
            and monster.facing_direction == util.get_facing_direction(monster.map_position,hero.map_position) and util.elipses_intersect(monster.map_position,hero.map_position,monster.melee_range,hero.size)):
        sound_player.play_melee_attack_sound(monster.NAME, HIT)
        health_before = hero.health
        hero.take_damage((weapon.damage + monster.base_damage) * monster.damage_mult)
        if hero.health < health_before and monster.has_affix(elites.TIME_EATER):
            hero.eat_time()  #the hit landed (not absorbed by the ward)
    else:
        sound_player.play_melee_attack_sound(monster.NAME, MISS)
    entity_manager.wake_up_any_sleeping_monsters_in_far_proximity_matrix()

def attack_player_with_ranged_attack(monster, weapon, fan=()):
    """fan: extra shots at these angle offsets (degrees) from the aimed one (elite Volley)."""
    monster.facing_direction = util.get_facing_direction(monster.map_position, entity_manager.hero.map_position)
    angle = util.get_total_angle([monster.map_position[0], entity_manager.hero.map_position[1]], 
                                 [entity_manager.hero.map_position[0],monster.map_position[1]])
    eats_time = monster.has_affix(elites.TIME_EATER)
    for offset in (0,) + tuple(fan):
        shot = launch_projectile(monster.tile_index, monster.map_position, angle + offset, weapon, MONSTER, monster.base_damage, monster.damage_mult)
        shot.eats_time = eats_time  #Time-eater: a hit lengthens the hero's cooldowns (collision_manager)
    sound_player.play_ranged_attack_sound(weapon.NAME)
    entity_manager.wake_up_any_sleeping_monsters_in_far_proximity_matrix()

def launch_projectile(launching_tile_index, launching_map_pos, angle, weapon, launching_entity_type, damage_modifer, damage_mult=1):
    """damage_mult: an elite monster's damage multiplier, on the whole shot (weapon + modifier)."""
    projectile_name = PROJECTILE_DICT[weapon.NAME]
    damage = max(0, (weapon.damage + damage_modifer) * damage_mult)
    new_projectile = Projectile(launching_tile_index, launching_map_pos, damage, angle, projectile_name, launching_entity_type)
    entity_manager.put_projectile_in_matrices_and_lists(new_projectile)
    return new_projectile