#A floor of the run: everything the rest of the game needs to know about it, so nothing has to compare maps to tell floors
#apart. level_painter.current_floor is the one being played.
#Pure logic: imports only level data and pure utilities, so the headless checks can use it.
from entities.level.level import LEVEL_01, LEVEL_02, LEVEL_03, LEVEL_04, TEST_MAP, LEVEL_LAYOUT_DICT, LEVEL_ITEMS_DICT, LEVEL_MONSTERS_DICT, LEVEL_SPAWN_TABLE, LEVEL_ARENAS, LAVA, WATER
from utilities import run_state

HANDMADE_FLOORS = [LEVEL_01, LEVEL_02, LEVEL_03, LEVEL_04]  #in the order a run plays them (run_state.floor_index)
BOSS_FLOOR = LEVEL_04
FLOOR_MUSIC = {LEVEL_01: 0, LEVEL_02: 1, LEVEL_03: 2, LEVEL_04: 3, TEST_MAP: 0}  #indices into sound_player.music_tracks

class Floor():
    """layout: rows of map characters. items, monsters: lists shaped like the LEVEL_*_DICT ones. spawn_table: a
    LEVEL_SPAWN_TABLE row, or None (nothing is rolled). arenas: LEVEL_ARENAS-shaped entries. seed: the seed of the rolled
    spawns, None until rolled."""
    def __init__(self, key, layout, items, monsters, spawn_table=None, arenas=(), music=0, is_boss_floor=False, seed=None):
        self.key = key  #for prints
        self.layout = layout
        self.items = items
        self.monsters = monsters
        self.spawn_table = spawn_table
        self.arenas = list(arenas)
        self.music = music
        self.is_boss_floor = is_boss_floor
        self.seed = seed
        self.has_lava = any(LAVA in row for row in layout)  #for the ambient sounds
        self.has_water = any(WATER in row for row in layout)

def handmade_floor(key):
    """A floor from the data in entities/level/level.py. key: LEVEL_01 to LEVEL_04, or run_state.TEST_MAP."""
    if key == run_state.TEST_MAP:
        key = TEST_MAP
    return Floor(key, LEVEL_LAYOUT_DICT[key], LEVEL_ITEMS_DICT[key], LEVEL_MONSTERS_DICT[key], LEVEL_SPAWN_TABLE.get(key),
                 LEVEL_ARENAS.get(key, []), FLOOR_MUSIC[key], key == BOSS_FLOOR)
