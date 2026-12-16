import math
import random
from sounds import sound_player
from utilities import util
from utilities.constants import *
from utilities import level_painter
from utilities import spawn_planner
from utilities import arenas
from utilities import arena_manager
from utilities.level_painter import TILE_SIZE
from utilities import menu
from utilities import instance_renderer
from utilities import lighting
from utilities import run_state
from utilities.shop import GREED_GOLD_MULT
from utilities import feedback
from utilities import t_ctrl
import time
shadow_build_seconds = 0.0  #last frame's light collection + shadow buffer build time (smoke run reports it as shadow_ms)
from entities.level.level import *
from entities.characters.monster import Monster
from utilities import cutscene_manager  #after Monster: monster.py imports it first (circular with this module)
from entities.characters.player import Hero, WARD_CHARGES
from entities.effect import Effect, ThunderWave
from entities.items.item import Item
from utilities.gui_manager import GuiManager
from utilities.profile import profile

entities_id = []
usable_objects = []

##### Entities #####
### Whole level ###
hero = Hero()
all_monsters = []     #every monster in the game (corpses too); a vaporized one is taken out
all_items = []        #every item on the map
all_projectiles = []  #every projectile in flight or playing its impact
boss = None
gui_manager: GuiManager = None

level_matrix = [[]]
primary_wall_matrix = [[]]
secondary_wall_matrix = [[]]
all_entity_matrix = [[[]]]

### Near the hero ###
#The near lists hold what is within NEAR_RANGE of the hero, rebuilt every frame (rebuild_near_lists) from the lists
#above; the add and remove functions below keep both in step during a frame
NEAR_RANGE = 11, 17  #rows, cols each way from the hero's tile (the old 23 x 35 far proximity window)

#Lists
effect_list = []
thunder_waves = []  #thunder stone shockwaves playing (entities/effect.py ThunderWave)
pending_blasts = []  #elite Volatile corpses on their fuse (register_volatile_blast / update_pending_blasts)
VOLATILE_FLASH_INTERVAL = 0.2  #s between the corpse's white flashes during the fuse
far_proximity_character_list = [] #For faster collision type handling
far_proximity_item_list = [] #For faster collision type handling
far_proximity_projectile_list = [] #For faster collision type handling

#Initialization
def clear_all_lists():
    global entities_id
    global gui_manager
    global usable_objects
    global all_monsters
    global all_items
    global all_projectiles
    global boss
    global effect_list
    global thunder_waves
    global pending_blasts
    global far_proximity_character_list
    global far_proximity_item_list
    global far_proximity_projectile_list

    entities_id = []
    usable_objects = []
    all_monsters = []
    all_items = []
    all_projectiles = []
    effect_list = []
    thunder_waves = []
    pending_blasts = []
    far_proximity_character_list = []
    far_proximity_item_list = []
    far_proximity_projectile_list = []

    gui_manager = None
    boss = None
    arena_manager.reset()
    from utilities import far_manager  #late: far_manager imports this module
    far_manager.reset()

def create_new_player():
    global hero
    hero = Hero()

def initialize_game():
    initialize_level_matrices()
    level_painter.paint_level()
    lighting.set_static_lights(level_painter.get_lava_light_rows())
    initialize_player()
    initialize_all_entities_matrix()
    generate_items()
    generate_monsters()
    generate_random_spawns()
    rebuild_near_lists()
    finish_init()

def initialize_player():
    hero.tile_index = level_painter.player_starting_tile
    hero.prevous_tile_index = level_painter.player_starting_tile
    hero.map_position = int(hero.tile_index[1] * level_painter.TILE_SIZE[X]+TILE_SIZE[X]//2), int(((level_painter.level_y_size-1) - hero.tile_index[0]) * level_painter.TILE_SIZE[Y] + TILE_SIZE[Y]//2)
    if hero.weapons[SWORD] == None:
        give_item_to_player(Item((0,0),SWORD), notify=False)

def initialize_level_matrices():
    global level_matrix
    global primary_wall_matrix
    global secondary_wall_matrix

    level_matrix = empty_level_matrix()
    primary_wall_matrix = empty_level_matrix()
    secondary_wall_matrix = empty_level_matrix()

def empty_level_matrix():
    """A grid the size of the floor, 0 in every cell."""
    return [[0] * len(row) for row in level_painter.level_layout]

def initialize_all_entities_matrix():
    global all_entity_matrix
    
    all_entity_matrix = []
    x = len(level_painter.level_layout)
    y = len(level_painter.level_layout[0])
    
    for _ in range(x):
        row = []

        for _ in range (y):
            row.append([])
        all_entity_matrix.append(row)

def finish_init():
    hero.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(hero.tile_index)
    hero.direct_proximity_collision_tiles = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix)
    hero.direct_proximity_monsters = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, MONSTER)
    update_far_proximity_non_player_entities_position(far_proximity_character_list)
    update_far_proximity_non_player_entities_position(far_proximity_item_list)
    update_far_proximity_non_player_entities_position(far_proximity_projectile_list)
    init_static_GL_buffers()

def init_static_GL_buffers():
    instance_renderer.build_floor_tiles(level_matrix, primary_wall_matrix, secondary_wall_matrix)

#Getters   
def get_direct_proximity_objects_list(matrix, object_type = IMPASSABLE_TILES):
    if object_type == IMPASSABLE_TILES:
        direct_proximity_impassable_tiles = []
        for row in matrix:
            for tile_index in row:
                if level_matrix[tile_index[0]][tile_index[1]].passable == False:
                    direct_proximity_impassable_tiles.append(level_matrix[tile_index[0]][tile_index[1]])
        
        return direct_proximity_impassable_tiles

    elif object_type == WALL_LIKE:
        direct_proximity_wall_like_tiles = []
        for row in matrix:
            for tile_index in row:
                if level_matrix[tile_index[0]][tile_index[1]].TYPE in WALL_LIKE:
                    direct_proximity_wall_like_tiles.append(level_matrix[tile_index[0]][tile_index[1]])
                
        return direct_proximity_wall_like_tiles
    
    elif object_type == MONSTER:
        direct_proximity_monsters = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == MONSTER:
                        direct_proximity_monsters.append(entity)
        
        return direct_proximity_monsters

    elif object_type == ITEM:
        direct_proximity_items = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == ITEM:
                        direct_proximity_items.append(entity)
        
        return direct_proximity_items

    elif object_type == PROJECTILE:
        direct_proximity_projectiles = []
        for row in matrix:
            for tile_index in row:
                for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                    if entity.TYPE == PROJECTILE:
                        direct_proximity_projectiles.append(entity)
        
        return direct_proximity_projectiles

def get_entity_by_id(entity_id):
    for monster in all_monsters:
        if monster.id == entity_id:
            return monster

#Objects updates
def update_all_objects_in_far_proximity():
    rebuild_near_lists()  #the hero has moved (update_all_objects_position_in_far_proximity)
    hero.update()

    #Updates may remove entities (overkills, lava sinks, finished effects) or add them (summons, drops, spells):
    #iterate over snapshots and skip anything removed earlier in the same frame. New entities update next frame.
    #near monsters, plus far ones that are busy (Monster.is_busy: deaths, holds, knockbacks, the sealed arena finish
    #off-screen); only the near ones are drawn
    near_characters = set(far_proximity_character_list)
    far_busy = [monster for monster in all_monsters if monster not in near_characters and monster.is_busy()]
    render_char_list = []
    for character in list(far_proximity_character_list) + far_busy:
        if character in all_monsters:
            character.update()
            if character in near_characters and character in all_monsters:
                render_char_list.append(character)

    render_char_list.append(hero)

    for item in list(far_proximity_item_list):
        if item in far_proximity_item_list:
            item.update()

    for effect in list(effect_list):
        if effect in effect_list:
            effect.update()    

    for wave in list(thunder_waves):
        wave.update()
        if wave.is_done():
            thunder_waves.remove(wave)

    update_pending_blasts()

    # @profile
    def update_projectiles():
        #every projectile flies on wherever the hero is (SHOT_RANGE ends it); only the near ones are drawn
        near_projectiles = set(far_proximity_projectile_list)
        render_projectile_list = []
        for projectile in list(all_projectiles):
            if projectile in all_projectiles:
                projectile.update()
                if not projectile.is_destroyed and projectile in near_projectiles:
                    render_projectile_list.append(projectile)
        return render_projectile_list
    
    render_projectile_list = update_projectiles()

    global shadow_build_seconds
    shadow_build_start = time.perf_counter()
    lighting.collect(hero, render_char_list, far_proximity_item_list, render_projectile_list, effect_list + thunder_waves)
    instance_renderer.generate_shadow_instance_buffer(render_char_list, far_proximity_item_list)
    instance_renderer.generate_silhouette_instance_buffer(render_char_list)
    shadow_build_seconds = time.perf_counter() - shadow_build_start

    instance_renderer.generate_character_instance_buffer(render_char_list)
    instance_renderer.generate_ward_instance_buffer(hero, WARD_CHARGES, render_char_list)
    instance_renderer.generate_thunder_wave_instance_buffer(thunder_waves)
    instance_renderer.generate_item_instance_buffer(far_proximity_item_list)
    instance_renderer.generate_effect_instance_buffer(effect_list)
    instance_renderer.generate_projectile_instance_buffer(render_projectile_list)

def update_all_objects_position_in_far_proximity():
    hero.update_position(hero.speed_vector)
    # update_far_proximity_non_player_entities_position(far_proximity_character_list)
    # update_far_proximity_non_player_entities_position(far_proximity_projectile_list)

def update_far_proximity_non_player_entities_position(entities, vector=None):
    for entity in entities:
        if entity is not hero:
            entity.update_position(vector)

def update_all_nearby_monsters_and_self_direct_proximity_monsters_lists(direct_proximity_matrix):
    for row in direct_proximity_matrix:
        for tile_index in row:
            for entity in all_entity_matrix[tile_index[0]][tile_index[1]]:
                if entity.TYPE == MONSTER:
                    monster = entity
                    monster.direct_proximity_monsters = get_direct_proximity_objects_list(monster.direct_proximity_index_matrix, MONSTER)

#Entity matrix movement
def move_entity_in_all_matrices(entity, old_tile_index, new_tile_index):
    all_entity_matrix[old_tile_index[0]][old_tile_index[1]].remove(entity)
    all_entity_matrix[new_tile_index[0]][new_tile_index[1]].append(entity)

def teleport_hero(tile_index):
    """Debug (Shift+B): put the hero on a tile."""
    hero.reset_dash()
    hero.speed_scalar = 0,0
    hero.speed_vector = 0,0
    hero.tile_index = tuple(tile_index)
    hero.prevous_tile_index = hero.tile_index
    hero.map_position = level_matrix[tile_index[0]][tile_index[1]].map_position
    hero.update_colliders_position()
    hero.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(hero.tile_index)
    hero.direct_proximity_collision_tiles = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix)
    hero.direct_proximity_monsters = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, MONSTER)
    hero.direct_proximity_items = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, ITEM)
    hero.direct_proximity_projectiles = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, PROJECTILE)
    rebuild_near_lists()

#Monster entities
def generate_monsters():
    for monster_args in level_painter.current_floor.monsters:
        generate_monster(monster_args[0],monster_args[1],monster_args[2])

#Randomized monsters and loot (floors with a spawn table); runs after the fixed items and list monsters are placed
def generate_random_spawns():
    floor = level_painter.current_floor
    if floor.spawn_table is None:
        return

    if floor.seed is None:
        floor.seed = spawn_planner.FORCED_SEED if spawn_planner.FORCED_SEED is not None else spawn_planner.new_seed()
    taken_tiles = {tuple(hero.tile_index)}
    for row_index, row in enumerate(all_entity_matrix):
        for col_index, entities in enumerate(row):
            if entities:
                taken_tiles.add((row_index, col_index))

    depth = run_state.floor_index + 1  #elite chance and tiers grow with depth (utilities/elites.py)
    layout = floor.layout
    floor_arenas = [(arena, arenas.room_cells(layout, arena), arenas.gate_cells(arena)) for arena in floor.arenas]
    plan = spawn_planner.plan_floor(layout, floor.spawn_table, taken_tiles, random.Random(floor.seed), depth, floor_arenas)
    arena_plans = [(*floor_arena, waves) for floor_arena, waves in zip(floor_arenas, plan["arena_waves"])]
    arena_manager.setup_floor(arena_plans)
    for tile_index, monster_type, facing_dir, elite in plan["monsters"]:
        generate_monster(tile_index, monster_type, facing_dir, elite)
    for tile_index, item_name in plan["items"]:
        generate_item(tile_index, item_name)

    monster_counts = {}
    for _, monster_type, _, _ in plan["monsters"]:
        monster_counts[monster_type] = monster_counts.get(monster_type, 0) + 1
    item_counts = {}
    for _, item_name in plan["items"]:
        item_counts[item_name] = item_counts.get(item_name, 0) + 1
    monster_text = ", ".join(f"{count} {name}" for name, count in monster_counts.items())
    item_text = ", ".join(f"{count} {name}" for name, count in item_counts.items())
    print(f"[spawns] {floor.key} seed={floor.seed}: {len(plan['monsters'])} monsters ({monster_text}) in {len(plan['anchors'])} packs; items: {item_text}")
    elite_text = ", ".join(elite.describe(monster_type) for _, monster_type, _, elite in plan["monsters"] if elite)
    print(f"[spawns] elites: {elite_text or 'none'}")
    for arena, room, _, waves in arena_plans:
        sizes = [len(wave) for wave in waves]
        arena_elites = ", ".join(elite.describe(name) for wave in waves for name, elite in wave if elite)
        print(f"[arenas] {arena['name']}: {len(room)} cells, waves {' + '.join(map(str, sizes))} = {sum(sizes)} monsters; elites: {arena_elites or 'none'}")
    for warning in plan["warnings"]:
        print(f"[spawns] warning: {warning}")

def generate_monster(tile_index, monster_type, facing_dir, elite=None):
    global all_entity_matrix
    global all_monsters

    monster = Monster(tile_index, monster_type, facing_dir, elite)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(monster)
    all_monsters.append(monster)

def get_new_monster(monster_type):
    """A throwaway monster, only asked about its abilities (FLYING) when picking a summon tile."""
    return Monster((0,0), monster_type)  #never an elite

def summon_new_monster(monster_type, tile_index, summon_mode=SUMMON_MONSTER, elite=None, summoner=None):
    """summon_mode SUMMON_MONSTER: a summon (portal effect, summoned_by = summoner: no elite rewards, counts towards
    the summoner's cap); BOSS_ENTRY: the boss; anything else (the elite debug key): a plain arrival."""
    global all_entity_matrix
    global all_monsters
    global boss

    new_monster = Monster(tile_index, monster_type, elite=elite)
    new_monster.update_position()
    new_monster.facing_direction = util.get_facing_direction(new_monster.map_position, hero.map_position)
    
    if summon_mode == SUMMON_MONSTER:
        effect_list.append(Effect(tile_index, SUMMON_EFF))
        sound_player.portal_open_sound.play()
        new_monster.is_summoned = True
        new_monster.summoned_by = summoner
    
    elif summon_mode == BOSS_ENTRY:
        boss = new_monster

    all_entity_matrix[tile_index[0]][tile_index[1]].append(new_monster)
    all_monsters.append(new_monster)
    if is_in_near_range(tile_index):
        far_proximity_character_list.append(new_monster)
    arena_manager.on_monster_summoned(new_monster)
    return new_monster

def relocate_monster(monster, tile_index):
    """Put a monster down on another tile (an arena gate closing on it); update_tile_index keeps the cell grid right and
    the near list follows on the next frame."""
    monster.end_knockback()
    monster.monster_ai.end_pathfinding()
    monster.map_position = level_matrix[tile_index[0]][tile_index[1]].map_position
    monster.update_tile_index()
    monster.update_owned_sprites_position()

def remove_monster_from_the_game(monster):
    remove_from_game(monster, all_monsters, far_proximity_character_list)

#Item entities
def generate_items():
    for item_args in level_painter.current_floor.items:
        generate_item(item_args[0], item_args[1])

def generate_item(tile_index, item_name):
    global all_entity_matrix
    global usable_objects

    item = Item(tile_index, item_name)

    all_entity_matrix[tile_index[0]][tile_index[1]].append(item)
    all_items.append(item)

    if item.can_collide and not item.is_destructible and not item.is_pickable:
        level_painter.pathfinding_matrix[tile_index[0]][tile_index[1]] = 0
        level_painter.pathfinding_flying_matrix[tile_index[0]][tile_index[1]] = 0

    if item.NAME is RUBY_PEDESTAL_EMPTY:
        usable_objects.append(item)

#Elite death affixes
def register_volatile_blast(monster, damage, radius, fuse):
    """An elite Volatile died: its corpse flashes for `fuse` s, then blows up (update_pending_blasts)."""
    pending_blasts.append({"source": monster, "pos": tuple(monster.map_position), "tile": monster.tile_index,
                           "timer": fuse, "flash_timer": 0, "damage": damage, "radius": radius})
    sound_player.play_monster_atk_prep_sound(monster.NAME)  #the fuse starts: its wind-up sound

def update_pending_blasts():
    seconds = SECONDS_PER_FRAME * t_ctrl.dt
    for blast in list(pending_blasts):
        blast["timer"] -= seconds
        blast["flash_timer"] -= seconds
        if blast["flash_timer"] <= 0:
            blast["flash_timer"] = VOLATILE_FLASH_INTERVAL
            feedback.flash(blast["source"], 0.85, 150)  #the corpse pulses white
        if blast["timer"] <= 0:
            pending_blasts.remove(blast)
            detonate_volatile_blast(blast)

def detonate_volatile_blast(blast):
    """A thunder wave and a slam blast at the corpse; damage to the hero (the ward absorbs it) and to every living
    monster within the radius (kind aoe: another Volatile it kills chains)."""
    x, y = blast["pos"]
    radius = blast["radius"]
    thunder_waves.append(ThunderWave((x, y), radius))
    effect_list.append(Effect(blast["tile"], SLAM_EFF, (x, y)))
    sound_player.play_slam_blast_sound()
    feedback.shake(feedback.SHAKE_KILL)
    def ground_distance(position):
        return math.hypot(position[0] - x, (position[1] - y) / lighting.GROUND_SQUASH)
    if hero.is_living and ground_distance(hero.map_position) <= radius:
        hero.take_damage(blast["damage"], from_monster=True)
    for monster in list(all_monsters):
        if monster is blast["source"] or not monster.is_living or monster.is_summoned or monster.is_sinking:
            continue
        if ground_distance(monster.map_position) <= radius:
            monster.take_damage(blast["damage"], kind=DMG_AOE, direction=(monster.map_position[0] - x, monster.map_position[1] - y))

def launch_shard_ring(map_pos, tile_index, count, launched_by, damage):
    """`count` spike shards flying out evenly from map_pos (the Lich's spike ball burst, an elite Splinter's death)."""
    from entities.projectiles.projectile import Projectile  #late: projectile imports this module
    for i in range(count):
        shard = Projectile(tile_index, tuple(map_pos), damage, i * 360 / count, SPIKE_SHARD, launched_by)
        put_projectile_in_matrices_and_lists(shard)

def drop_item(dropping_entity, dropped_item, quantity=None, offset=(0, 1)):
    """quantity: overrides the item's own (e.g. an elite's gold); offset: px from the dropping entity's position."""
    item = Item(dropping_entity.tile_index,dropped_item)
    if quantity is not None:
        item.quantity = quantity
    if dropped_item is GOLD_COINS and run_state.greed_active:  #greed idol (gold shop): only vases drop gold
        item.quantity *= GREED_GOLD_MULT
    item.map_position = dropping_entity.map_position[0] + offset[0], dropping_entity.map_position[1] + offset[1]
    item.update_position()
    put_item_in_matrices_and_lists(item)
    hero.direct_proximity_items = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, ITEM)

def put_item_in_matrices_and_lists(new_item):
    put_in_game(new_item, all_items, far_proximity_item_list)

def remove_item_from_the_map(item):
    remove_from_game(item, all_items, far_proximity_item_list)

def give_item_to_player(item, notify=True):
    if notify:
        gui_manager.append_pickup_items_queue(item)
        hero.break_cloak()  #picking something up from the floor (notify=False: granted by the shop or at the start)

    if item.is_weapon:
        hero.ammo[item.NAME] += item.ammo
        if hero.ammo[item.NAME] > AMMO_CAP:
            hero.ammo[item.NAME] = AMMO_CAP
        if not hero.weapons[item.NAME]:
            hero.weapons[item.NAME] = item
            hero.apply_stats()  #run-stat modifiers taken before the pickup apply to the new weapon
    
    elif item.is_ammo:
        hero.ammo[item.ammo_type] += item.ammo
        if hero.ammo[item.ammo_type] > AMMO_CAP:
            hero.ammo[item.ammo_type] = AMMO_CAP

    elif item.is_consumable:
        if hero.selected_consumable == None:
            hero.selected_consumable = item.NAME
        if item.NAME not in hero.consumables:
            hero.consumables[item.NAME] = item
        else:
            hero.consumables[item.NAME].quantity += item.quantity

    elif item.is_currency:
        hero.currency[item.NAME] += item.quantity
        if item.NAME == GOLD_COINS:
            run_state.add_gold(item.quantity)  #the score counts gold collected, not gold held

    elif item.NAME is LICH_EYE:
        hero.items.append(item)


def use_consumable_item():
    selected_consumable_name = hero.selected_consumable
    item = hero.consumables[selected_consumable_name]
    apply_consumable_effect(item)
    sound_player.play_consumable_use_sound(item.NAME)
    item.is_ready_to_use = False
    item.quantity -= 1
    if item.quantity == 0:
        del hero.consumables[item.NAME]
        hero.selected_consumable = None
        select_next_consumable(1, start=item.NAME)  #the selection moves on to the next owned type (or stays None)

def select_next_consumable(step, start=None):
    """Select the next owned consumable type in CONSUMABLES order, `step` = 1 forwards or -1 backwards, wrapping
    around (the mouse wheel). start: the name to count from (default: the selected one). None if nothing is owned."""
    owned = [name for name in CONSUMABLES if name in hero.consumables]
    if not owned:
        hero.selected_consumable = None
        return
    current = start if start is not None else hero.selected_consumable
    if current is None:
        hero.selected_consumable = owned[0]
        return
    index = CONSUMABLES.index(current)
    for offset in range(1, len(CONSUMABLES) + 1):
        name = CONSUMABLES[(index + offset * step) % len(CONSUMABLES)]
        if name in hero.consumables:
            hero.selected_consumable = name
            return

def can_use_selected_consumable():
    name = hero.selected_consumable
    #not during the boss cutscene: attacks are blocked there too
    return (name is not None and name in hero.consumables and hero.consumables[name].is_ready_to_use and hero.is_living
            and not cutscene_manager.playing_cutscene)

def use_consumable_of(name):
    """A consumable hotkey: select that type and use it if owned and ready; otherwise nothing happens."""
    if name not in hero.consumables:
        return
    hero.selected_consumable = name
    if can_use_selected_consumable():
        use_consumable_item()

def fill_ruby_pedestal(pedestal):
    """The lich eye is placed: the full pedestal (ruby sprite and its red light) takes the empty one's place."""
    usable_objects.remove(pedestal)
    remove_item_from_the_map(pedestal)
    put_item_in_matrices_and_lists(Item(pedestal.tile_index, RUBY_PEDESTAL_FULL))
    hero.direct_proximity_items = get_direct_proximity_objects_list(hero.direct_proximity_index_matrix, ITEM)

def use_puzzle():
    puzzle_object = None

    for usable_object in usable_objects:
        if usable_object.NAME is RUBY_PEDESTAL_EMPTY:
            puzzle_object = usable_object
    
    if puzzle_object and hero.is_living and util.elipses_intersect(hero.map_position,puzzle_object.map_position, (hero.x_melee_range, hero.y_melee_range), puzzle_object.size):
        puzzle_key = None
        for item in hero.items:
            if item.NAME is LICH_EYE:
                puzzle_key = item
        
        if puzzle_key:
            fill_ruby_pedestal(puzzle_object)
            sound_player.puzzle_solved_sound.play()
            menu.game_won = True
        else:
            sound_player.hmm_sound.play()

def apply_consumable_effect(item):
    if item.NAME is QUARTZ_FLASK:
        hero.health += math.floor(hero.maxhealth * hero.stats.get("flask_heal"))
        if hero.health > hero.maxhealth:
            hero.health = hero.maxhealth
    elif item.NAME is THUNDER_STONE:
        hero.break_cloak()  #before the blast, so its flash and wake-ups work as usual
        thunder_stone()
    elif item.NAME is WARD_STONE:
        hero.raise_ward()
    elif item.NAME is INVISIBILITY_ELIXIR:
        drop_all_aggro()  #first the monsters forget the hero, then the cloak starts
        hero.start_cloak()

def drop_all_aggro():
    """Invisibility elixir: every monster on the floor (in update range or not) loses track of the hero."""
    for monster in all_monsters:
        if monster.is_living and not monster.is_sinking and not monster.is_dead:
            monster.drop_aggro()

#The thunder flash's sight range (map px along x and y): a whole screen each way, past the half screen monsters use to
#spot the hero, so every updated monster that has a clear line to the hero sees it. Kept here, not in constants:
#constants must import without the window (screen size) for the headless checks
THUNDER_FLASH_SIGHT = (screen_width, screen_height)

def thunder_stone():
    """A shockwave from the hero: every monster in the THUNDER_RADIUS ground ellipse takes THUNDER_DAMAGE and is launched
    heavily away from the hero to the ring's edge plus THUNDER_OVERSHOOT_PX (so the near ones fly further, catch up with
    the ones further out and hit them), carrying THUNDER_CHAIN links. The flash stuns every monster with line of sight
    to the hero for THUNDER_FLASH_STUN_SECONDS (the Iron Lich can't be stunned) and wakes the idle ones (a chained flier that hits another monster launches it
    heavily too, see collision_manager.knocked_back_monster_vs_monster). Enemy projectiles in flight in the ring are
    turned to fly away from the hero. Vases in the ring smash. Never the hero."""
    thunder_waves.append(ThunderWave(hero.map_position, THUNDER_RADIUS[0]))
    sound_player.play_thunder_stone_sound()
    feedback.shake(feedback.SHAKE_KILL)
    rx, ry = THUNDER_RADIUS
    for monster in list(far_proximity_character_list):
        if not monster.is_living or monster.is_dead or monster.is_summoned or monster.is_sinking:
            continue
        offset_x = monster.map_position[0] - hero.map_position[0]
        offset_y = monster.map_position[1] - hero.map_position[1]
        if (offset_x / rx) ** 2 + (offset_y / ry) ** 2 > 1:
            continue
        if offset_x == 0 and offset_y == 0:
            angle = random.uniform(0, 2 * math.pi)  #dead centre: apply_knockback ignores a zero direction
            offset_x, offset_y = math.cos(angle), math.sin(angle) * lighting.GROUND_SQUASH
        #ground distance to the hero and to the ring's edge along the same line (the ellipse norm scales linearly)
        ground_distance = math.hypot(offset_x, offset_y / lighting.GROUND_SQUASH)
        edge_distance = ground_distance / math.sqrt((offset_x / rx) ** 2 + (offset_y / ry) ** 2)
        launch_px = max(edge_distance - ground_distance, 0) + THUNDER_OVERSHOOT_PX
        monster.take_damage(THUNDER_DAMAGE, heavy=True, kind=DMG_THUNDER, direction=(offset_x, offset_y))
        monster.apply_knockback((offset_x, offset_y), launch_px, True, chain=THUNDER_CHAIN)  #a killed body flies too
    for monster in list(far_proximity_character_list):
        if not monster.is_living or monster.is_dead or monster.is_summoned or monster.is_sinking:
            continue
        if util.monster_has_line_of_sight(monster.map_position, max_travel_x=THUNDER_FLASH_SIGHT[0], max_travel_y=THUNDER_FLASH_SIGHT[1]):
            if monster.monster_ai.is_idle or monster.monster_ai.is_searching:  #the flash shows them the hero
                monster.monster_ai.is_waking_up = True
            monster.stun(THUNDER_FLASH_STUN_SECONDS)  #a longer stun already running is kept (stun takes the max)
    for projectile in far_proximity_projectile_list:
        if (projectile.launched_by == PLAYER or projectile.has_impacted or projectile.is_disintegrating
                or projectile.is_destroyed or projectile.is_black_hole):
            continue
        offset_x = projectile.map_position[0] - hero.map_position[0]
        offset_y = projectile.map_position[1] - hero.map_position[1]
        if (offset_x / rx) ** 2 + (offset_y / ry) ** 2 <= 1:
            projectile.repel((offset_x, offset_y))
    for item in far_proximity_item_list:
        if getattr(item, "is_destructible", False) and not item.is_falling_apart and not item.is_destroyed:
            offset_x = item.map_position[0] - hero.map_position[0]
            offset_y = item.map_position[1] - hero.map_position[1]
            if (offset_x / rx) ** 2 + (offset_y / ry) ** 2 <= 1:
                item.smash((offset_x, offset_y), HEAVY_KNOCKBACK_PX)


#Projectiles
def put_projectile_in_matrices_and_lists(new_projectile):
    put_in_game(new_projectile, all_projectiles, far_proximity_projectile_list)

def remove_projectile_from_from_matrices_and_lists(projectile):
    projectile.is_destroyed = True  #out of the game: it never hits anything again
    remove_from_game(projectile, all_projectiles, far_proximity_projectile_list)

#In the game / near the hero
def put_in_game(entity, game_list, near_list):
    tile_index = entity.tile_index
    all_entity_matrix[tile_index[0]][tile_index[1]].append(entity)
    game_list.append(entity)
    if is_in_near_range(tile_index):
        near_list.append(entity)

def remove_from_game(entity, game_list, near_list):
    """Out of the cell grid, the in-game list and the near list; removing something already gone does nothing."""
    cell = all_entity_matrix[entity.tile_index[0]][entity.tile_index[1]]
    if entity in cell:
        cell.remove(entity)
    if entity in game_list:
        game_list.remove(entity)
    if entity in near_list:
        near_list.remove(entity)

def rebuild_near_lists():
    """Refill the near lists in place (other modules read them through this module) from everything in the game."""
    far_proximity_character_list[:] = [monster for monster in all_monsters if is_in_near_range(monster.tile_index)]
    far_proximity_item_list[:] = [item for item in all_items if is_in_near_range(item.tile_index)]
    far_proximity_projectile_list[:] = [projectile for projectile in all_projectiles if is_in_near_range(projectile.tile_index)]

#Misc
def wake_up_any_sleeping_monsters_in_far_proximity_matrix():
    if hero.is_cloaked():
        return  #nothing to wake up for: the hero's own attacks break the cloak first, monsters don't attack
    for monster in far_proximity_character_list:
        if monster.monster_ai.is_idle:
            monster.monster_ai.is_waking_up = True

def fix_all_dead_objects_to_pixel_accuracy():
    for character in far_proximity_character_list:
        if character.is_living == False:
            character.map_position = math.ceil(character.map_position[0]), math.ceil(character.map_position[1])
    
    for item in far_proximity_item_list:
        if item.is_destroyed:
            item.map_position = math.ceil(item.map_position[0]), math.ceil(item.map_position[1])

def fix_player_position_to_pixel_accuracy():
    hero.map_position = math.ceil(hero.map_position[0]), math.ceil(hero.map_position[1])

#Conditions
def is_in_near_range(tile_index):
    return abs(tile_index[0] - hero.tile_index[0]) <= NEAR_RANGE[0] and abs(tile_index[1] - hero.tile_index[1]) <= NEAR_RANGE[1]