#A floor of the run: everything the rest of the game needs to know about it, so nothing has to compare maps to tell floors
#apart. level_painter.current_floor is the one being played.
#Pure logic: imports only level data and pure utilities, so the headless checks can use it.
from entities.level.level import LEVEL_01, LEVEL_02, LEVEL_03, LEVEL_04, TEST_MAP, LEVEL_LAYOUT_DICT, LEVEL_ITEMS_DICT, LEVEL_MONSTERS_DICT, LEVEL_SPAWN_TABLE, LEVEL_ARENAS, GENERATED_SPAWN_TABLE, WEAPON_FLOORS, LAVA, WATER
from utilities import floor_generator
from utilities import run_state
from utilities import spawn_planner

FLOOR_MUSIC = {LEVEL_01: 0, LEVEL_02: 1, LEVEL_03: 2, LEVEL_04: 3, TEST_MAP: 0}  #indices into sound_player.music_tracks
GENERATED_FLOOR_MUSIC = [0, 1, 2]  #in turn

class Floor():
    """layout: rows of map characters. items, monsters: lists shaped like the LEVEL_*_DICT ones. spawn_table: a
    LEVEL_SPAWN_TABLE row, or None (nothing is rolled). arenas: LEVEL_ARENAS-shaped entries. seed: the seed of the rolled
    spawns and of a generated layout, None until rolled. rooms: a generated floor's rooms (GeneratedFloor.rooms)."""
    def __init__(self, key, layout, items, monsters, spawn_table=None, arenas=(), music=0, is_boss_floor=False, seed=None, rooms=()):
        self.key = key  #for prints
        self.layout = layout
        self.items = items
        self.monsters = monsters
        self.spawn_table = spawn_table
        self.arenas = list(arenas)
        self.music = music
        self.is_boss_floor = is_boss_floor
        self.seed = seed
        self.rooms = list(rooms)
        self.has_lava = any(LAVA in row for row in layout)  #for the ambient sounds
        self.has_water = any(WATER in row for row in layout)

def build_floor():
    """The floor for the run's current position (run_state), with its seed rolled."""
    seed = spawn_planner.FORCED_SEED if spawn_planner.FORCED_SEED is not None else spawn_planner.new_seed()
    depth = run_state.floor_index + 1
    kind = run_state.current_kind()
    if kind == run_state.GENERATED:
        floor = generated_floor(depth, seed)
    else:
        floor = handmade_floor(kind)
        floor.seed = seed
    rooms = ": " + ", ".join(room["name"] for room in floor.rooms) if floor.rooms else ""
    print(f"[floor] {floor.key} depth={depth} seed={seed}, {len(floor.layout)} x {len(floor.layout[0])}{rooms}", flush=True)
    return floor

def weapon_on_floor(depth):
    return next((weapon for weapon, weapon_depth in WEAPON_FLOORS.items() if weapon_depth == depth), None)

def generated_floor(depth, seed):
    """The same depth and seed always give the same floor, whatever was played before."""
    generated = floor_generator.generate(depth, weapon_on_floor(depth), floor_generator.layout_rng(seed), seed)
    return Floor(f"floor_{depth}", generated.layout, generated.items, [], floor_generator.by_depth(GENERATED_SPAWN_TABLE, depth),
                 generated.arenas, GENERATED_FLOOR_MUSIC[(depth - 1) % len(GENERATED_FLOOR_MUSIC)], seed=seed, rooms=generated.rooms)

def handmade_floor(key):
    """A floor from the data in entities/level/level.py. key: LEVEL_01 to LEVEL_04, or run_state.TEST_MAP."""
    if key == run_state.TEST_MAP:
        key = TEST_MAP
    return Floor(key, LEVEL_LAYOUT_DICT[key], LEVEL_ITEMS_DICT[key], LEVEL_MONSTERS_DICT[key], LEVEL_SPAWN_TABLE.get(key),
                 LEVEL_ARENAS.get(key, []), FLOOR_MUSIC[key], key == run_state.BOSS_FLOOR)
