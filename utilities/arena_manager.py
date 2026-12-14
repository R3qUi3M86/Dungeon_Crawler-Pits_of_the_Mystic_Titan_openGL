#The current floor's arena rooms at runtime (S-06): idle -> sealed (waves) -> cleared. The rules (room cells, trigger, wave
#plans and arrival cells) are in utilities/arenas.py; this module owns the state and the field that blocks the gates.
#The field never touches a tile: characters (collision_manager.character_vs_arena_field), projectiles, line of sight and
#landing tiles ask this module, and the pathfinding matrices are changed on seal and restored on clear.
#Circular imports (like the other managers): the imported modules are only used inside functions.
import math
import random
from types import SimpleNamespace
from utilities.constants import *
from utilities import arenas
from utilities import entity_manager
from utilities import level_painter
from utilities import t_ctrl
from utilities import util
from utilities import run_state
from sounds import sound_player

IDLE, SEALED, CLEARED = "idle", "sealed", "cleared"

WAVE_DELAY = 0.8        #s from the seal, or from a wave's last death, to the next wave
WAVE_STAGGER = 0.3      #s between two arrivals of one wave...
WAVE_ARRIVAL_TIME = 4   #...closer together in a big wave, so it is all there within this many s
FIELD_INSET = 11        #px: how far behind the gate's edge the field stands, in line with the wall colliders beside it
FIELD_RISE_TIME = 0.4   #s: the curtain grows up from the ground (it blocks from the first frame)
FIELD_SINK_TIME = 0.6   #s: and sinks back on clear (it no longer blocks)
FIELD_FLASH_TIME = 0.5  #s: the flash on both moments wears off
REWARD_RING = (40, 22)  #px: the clear loot lies on this ellipse around the reward cell's centre
SEAL_TEXT = "The way is sealed"
CLEAR_TEXT = "Arena cleared"

class Arena:
    def __init__(self, data, room, gates, waves):
        self.name = data["name"]
        self.data = data
        self.room = room            #set of (row, col)
        self.gates = gates          #set of (row, col)
        self.waves = waves          #[[(monster name, elite or None)] per wave]
        self.spawn_cells = arenas.spawn_cells(level_painter.level_layout, room, data)
        #the cells a character can touch the field from: the gates and the 8 cells around each
        self.field_zone = {(row + d_row, col + d_col) for row, col in gates for d_row in (-1, 0, 1) for d_col in (-1, 0, 1)}
        self.field_rects = [field_rect(gate) for gate in data["gates"]]
        self.field_spans = [field_span(gate) for gate in data["gates"]]
        self.field_rise = 0         #0-1: how much of the curtain is up (only the look, see active_fields)
        self.field_flash = 0        #0-1
        self.state = IDLE
        self.members = set()        #monsters that must die before the room opens (the dead stay in it)
        self.wave_index = 0         #the next wave to start
        self.wave_timer = 0
        self.arrivals = []          #the started wave's members still to come: (name, elite, tile)
        self.arrival_timer = 0
        self.open_gate_values = {}  #gate cell -> (walking, flying) pathfinding values from before the seal
        self.clear_positions = {}   #character -> its last position next to the field without touching it

floor_arenas = []
sealed_arena = None  #the one the hero is locked in; at most one at a time

#Floor setup
def reset():
    global floor_arenas
    global sealed_arena
    floor_arenas = []
    sealed_arena = None

def setup_floor(arena_plans):
    """arena_plans: (arena data, room cells, gate cells, waves) per arena, from entity_manager.generate_random_spawns."""
    reset()
    for plan in arena_plans:
        floor_arenas.append(Arena(*plan))

def field_rect(gate):
    """(left, right, bottom, top) in map px of a gate's field: the whole run along the gate, inset across it."""
    rows, cols = [row for row, _ in gate], [col for _, col in gate]
    width, height = level_painter.TILE_SIZE
    left, right = min(cols) * width, (max(cols) + 1) * width
    bottom = (level_painter.level_y_size - 1 - max(rows)) * height
    top = (level_painter.level_y_size - min(rows)) * height
    if min(rows) == max(rows):
        return left, right, bottom + FIELD_INSET, top - FIELD_INSET
    return left + FIELD_INSET, right - FIELD_INSET, bottom, top

def field_span(gate):
    """(x centre, ground y, length px, is_column) of a gate's curtain. A gate in one row stands on the row's middle line;
    one in one column is seen edge-on and starts at its south end."""
    rows, cols = [row for row, _ in gate], [col for _, col in gate]
    width, height = level_painter.TILE_SIZE
    x = (min(cols) + max(cols) + 1) * width / 2
    if min(rows) == max(rows):
        return x, (level_painter.level_y_size - 0.5 - rows[0]) * height, len(gate) * width, False
    return x, (level_painter.level_y_size - 1 - max(rows)) * height, len(gate) * height, True

#Queries from the other modules
def is_field_cell(tile_index):
    return sealed_arena is not None and tile_index in sealed_arena.gates

def holds(monster):
    """The monster is locked in with the hero and has to die before the room opens."""
    return sealed_arena is not None and monster in sealed_arena.members

def is_shut_out(monster):
    """An arena is sealed and the monster is on the other side of the field: there is no way to the hero."""
    return sealed_arena is not None and monster not in sealed_arena.members

def tile_allowed_for(monster, tile_index):
    """May the monster blink (or summon) onto the tile? Never onto the field, nor to the other side of it."""
    if sealed_arena is None:
        return True
    return tile_index not in sealed_arena.gates and (tile_index in sealed_arena.room) == holds(monster)

def on_monster_summoned(monster):
    """entity_manager.summon_new_monster: whatever arrives in the sealed room (a wave, a member's summon, the elite debug
    key) has to die too. A member only summons inside the room, see tile_allowed_for."""
    if sealed_arena is not None and tuple(monster.tile_index) in sealed_arena.room:
        sealed_arena.members.add(monster)

def active_fields():
    """The curtains to draw: (x centre, ground y, length px, is_column, rise 0-1, flash 0-1) per gate."""
    return [(*span, arena.field_rise, arena.field_flash) for arena in floor_arenas if arena.field_rise > 0 for span in arena.field_spans]

def field_contact(character):
    """None if the character doesn't touch the field, else (position to put it back to, sector the field is in). It goes
    back to where it last stood clear of the field, keeping its movement along the field, so it never crosses it."""
    arena = sealed_arena
    if arena is None or character.tile_index not in arena.field_zone:
        return None
    x, y = character.map_position
    if not touches_field(arena, character, x, y):
        arena.clear_positions[character] = x, y
        return None
    if character not in arena.clear_positions:
        #it stood in the edge of the field when the gates closed: out the short way
        arena.clear_positions[character] = position_beside_field(arena, character)
    clear_x, clear_y = arena.clear_positions[character]
    if not touches_field(arena, character, x, clear_y):
        position = x, clear_y
    elif not touches_field(arena, character, clear_x, y):
        position = clear_x, y
    else:
        position = clear_x, clear_y
    arena.clear_positions[character] = position
    if position[1] != y:
        return position, SECTOR_N if y > position[1] else SECTOR_S
    return position, SECTOR_E if x > position[0] else SECTOR_W

def touches_field(arena, character, x, y):
    half_width, half_height = character.size
    for left, right, bottom, top in arena.field_rects:
        if left < x + half_width and x - half_width < right and bottom < y + half_height and y - half_height < top:
            return True
    return False

def position_beside_field(arena, character):
    """The nearest position out of the field the character touches."""
    x, y = character.map_position
    half_width, half_height = character.size
    candidates = []
    for left, right, bottom, top in arena.field_rects:
        candidates += [(left - half_width, y), (right + half_width, y), (x, bottom - half_height), (x, top + half_height)]
    candidates = [position for position in candidates if not touches_field(arena, character, *position)]
    return min(candidates, key=lambda position: abs(position[0] - x) + abs(position[1] - y))

#Update
def update():
    """Once per frame from the main loop, which skips it in a cutscene and on the way to the next level."""
    for arena in floor_arenas:
        update_field_look(arena)
    hero = entity_manager.hero
    if not hero.is_living:
        return
    if sealed_arena is not None:
        update_sealed(sealed_arena)
        return
    for arena in floor_arenas:
        if arena.state == IDLE and arenas.hero_triggers(tuple(hero.tile_index), arena.room, arena.data):
            seal(arena)
            return

def update_field_look(arena):
    seconds = SECONDS_PER_FRAME * t_ctrl.dt
    if arena.state == SEALED:
        arena.field_rise = min(arena.field_rise + seconds / FIELD_RISE_TIME, 1)
    else:
        arena.field_rise = max(arena.field_rise - seconds / FIELD_SINK_TIME, 0)
    arena.field_flash = max(arena.field_flash - seconds / FIELD_FLASH_TIME, 0)

def update_sealed(arena):
    seconds = SECONDS_PER_FRAME * t_ctrl.dt
    if arena.arrivals:
        arena.arrival_timer -= seconds
        if arena.arrival_timer <= 0:
            bring_next_arrival(arena)
        return
    if arena.wave_index > 0 and any(is_alive(monster) for monster in arena.members):
        return  #wave 1 doesn't wait for the monsters that were locked in with the hero
    if arena.wave_index == len(arena.waves):
        clear(arena)
        return
    arena.wave_timer -= seconds
    if arena.wave_timer <= 0:
        start_wave(arena)

def is_alive(monster):
    return monster.is_living or monster.is_fallen  #a fallen Undying rises again

#Seal and clear
def seal(arena):
    global sealed_arena
    #chasers in the room or in a doorway are locked in
    arena.members = {monster for monster in entity_manager.all_monsters
                     if is_alive(monster) and (tuple(monster.tile_index) in arena.room or tuple(monster.tile_index) in arena.gates)}
    for monster in arena.members:
        if tuple(monster.tile_index) in arena.gates:
            tile = arenas.shove_target(arena.room, arena.gates, blocked_tiles(arena), tuple(monster.tile_index))
            if tile is not None:
                entity_manager.relocate_monster(monster, tile)

    arena.state = SEALED
    arena.field_flash = 1
    sealed_arena = arena
    for row, col in arena.gates:
        arena.open_gate_values[(row, col)] = level_painter.pathfinding_matrix[row][col], level_painter.pathfinding_flying_matrix[row][col]
        level_painter.pathfinding_matrix[row][col] = 0
        level_painter.pathfinding_flying_matrix[row][col] = 0
    update_monster_grids(arena.gates)

    for monster in arena.members:
        if monster.monster_ai.is_idle or monster.monster_ai.is_searching:
            monster.monster_ai.is_waking_up = True
    arena.wave_timer = WAVE_DELAY
    sound_player.play_arena_seal_sound()
    entity_manager.gui_manager.set_narrator_text_queue([SEAL_TEXT])
    print(f"[arenas] {arena.name} sealed, {len(arena.members)} locked in", flush=True)

def clear(arena):
    global sealed_arena
    sealed_arena = None
    arena.state = CLEARED
    arena.field_flash = 1
    for (row, col), (walking, flying) in arena.open_gate_values.items():
        level_painter.pathfinding_matrix[row][col] = walking
        level_painter.pathfinding_flying_matrix[row][col] = flying
    update_monster_grids(arena.gates)
    arena.members = set()
    arena.clear_positions = {}
    drop_reward(arena)
    sound_player.play_arena_open_sound()
    entity_manager.gui_manager.set_narrator_text_queue([CLEAR_TEXT])
    print(f"[arenas] {arena.name} cleared", flush=True)

def drop_reward(arena):
    """The loot burst at the reward cell, with a summon flash (arenas.reward_items)."""
    row, col = arena.data["reward"]
    x, y = entity_manager.level_matrix[row][col].map_position
    owned = {name for name, weapon in entity_manager.hero.weapons.items() if weapon}
    items = arenas.reward_items(run_state.floor_index + 1, owned)
    entity_manager.effect_list.append(entity_manager.Effect((row, col), SUMMON_EFF))
    for index, (name, quantity) in enumerate(items):
        angle = 2 * math.pi * index / len(items)
        position = x + math.cos(angle) * REWARD_RING[0], y + math.sin(angle) * REWARD_RING[1]
        source = SimpleNamespace(tile_index=util.get_tile_index(position), map_position=position)  #drop_item reads only these
        entity_manager.drop_item(source, name, quantity, offset=(0, 0))
    print(f"[arenas] {arena.name} reward: " + ", ".join(f"{quantity or 1} {name}" for name, quantity in items), flush=True)

def update_monster_grids(tiles):
    """Every monster's pathfinder copied the matrix when it was built: bring the changed cells up to date. The weight
    too: a monster summoned while the gates were closed copied 0, and A* multiplies the step cost by it."""
    for monster in entity_manager.all_monsters:
        pathfinder = monster.monster_ai.pathfinder
        for row, col in tiles:
            node = pathfinder.grid.node(col, row)
            node.weight = pathfinder.matrix[row][col]
            node.walkable = pathfinder.matrix[row][col] == 1

#Waves
def blocked_tiles(arena):
    """Room cells taken by the hero, a monster or solid decor."""
    blocked = {tuple(entity_manager.hero.tile_index)}
    for row, col in arena.room:
        for entity in entity_manager.all_entity_matrix[row][col]:
            if (entity.TYPE is MONSTER and is_alive(entity)) or (entity.TYPE is ITEM and entity.can_collide and not entity.is_pickable):
                blocked.add((row, col))
    return blocked

def pick_tiles(arena, blocked, count):
    return arenas.pick_wave_tiles(arena.spawn_cells, blocked, tuple(entity_manager.hero.tile_index), count, random)

def start_wave(arena):
    wave = arena.waves[arena.wave_index]
    tiles = pick_tiles(arena, blocked_tiles(arena), len(wave))
    tiles += [None] * (len(wave) - len(tiles))  #no room for all at once: bring_next_arrival finds a cell for the rest
    arena.arrivals = [(name, elite, tile) for (name, elite), tile in zip(wave, tiles)]
    arena.arrival_timer = 0
    arena.wave_index += 1
    arena.wave_timer = WAVE_DELAY  #for the wave after this one
    print(f"[arenas] {arena.name} wave {arena.wave_index}/{len(arena.waves)}: {len(wave)} monsters", flush=True)

def bring_next_arrival(arena):
    """Summon the next member of the wave; on another cell if the hero or a monster got to its own one meanwhile."""
    name, elite, tile = arena.arrivals[0]
    blocked = blocked_tiles(arena)
    if tile is None or tile in blocked or is_next_to_hero(tile):
        tiles = pick_tiles(arena, blocked, 1)
        if not tiles:
            return  #the room is full: try again next frame
        tile = tiles[0]
    arena.arrivals.pop(0)
    arena.arrival_timer = min(WAVE_STAGGER, WAVE_ARRIVAL_TIME / len(arena.waves[arena.wave_index - 1]))
    monster = entity_manager.summon_new_monster(name, tile, SUMMON_MONSTER, elite)  #no summoner: it pays elite rewards
    monster.monster_ai.is_waking_up = True

def is_next_to_hero(tile):
    hero_tile = entity_manager.hero.tile_index
    return max(abs(tile[0] - hero_tile[0]), abs(tile[1] - hero_tile[1])) <= 1

#Debug
def debug_kill_members():
    """B: kill everything alive in the sealed arena, fallen Undying too. A monster still fading in can't be hit yet."""
    if sealed_arena is None:
        print("[arena debug] no arena is sealed", flush=True)
        return
    victims = [monster for monster in sealed_arena.members if is_alive(monster)]
    for monster in victims:
        monster.take_damage(2 * monster.maxhealth, with_feedback=False, kind=DMG_AUTO_KILL)
    left = sum(1 for monster in victims if is_alive(monster))
    print(f"[arena debug] killed {len(victims) - left}, {left} still fading in, {len(sealed_arena.arrivals)} of the wave to come", flush=True)

def debug_go_to_arena():
    """Shift+B: the hero jumps to the seed cell of the nearest arena that is still idle (it seals at once)."""
    hero_tile = entity_manager.hero.tile_index
    idle = [arena for arena in floor_arenas if arena.state == IDLE]
    if sealed_arena is not None or not idle:
        print("[arena debug] no idle arena to go to", flush=True)
        return
    def distance_sq(arena):
        row, col = arena.data["seed"]
        return (row - hero_tile[0]) ** 2 + (col - hero_tile[1]) ** 2
    arena = min(idle, key=distance_sq)
    entity_manager.teleport_hero(arena.data["seed"])
    print(f"[arena debug] jumped to {arena.name}", flush=True)
