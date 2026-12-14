#The current run: start map, floors, kills, gold collected, play time. Also the start-map choice, kept across runs.
#Pure logic: imports nothing game-related, so main, monster and menu can all use it without import cycles.
import time
from utilities import high_scores

#Floor kinds (plain strings, so nothing game-related is imported); utilities/floors.py builds the floors
GENERATED = "generated"
OLD_LEVELS = ["level_01", "level_02", "level_03"]  #the handmade levels, kept as unranked practice (keys in entities/level/level.py)
BOSS_FLOOR = "level_04"
TEST_MAP = "test"

GENERATED_FLOORS = 5  #floors before the boss floor
assert GENERATED_FLOORS >= 4, "the Necrolight lies on floor 4 (WEAPON_FLOORS in entities/level/level.py)"

RANKED_START = 0  #Floor 1, the real run (saved as 0 since the first version of scores.json)
START_MAPS = [RANKED_START, BOSS_FLOOR, *OLD_LEVELS, TEST_MAP]
DEATH = "death"
WIN = "win"

selected_start = RANKED_START

start = RANKED_START
floor_kinds = []   #the run's floors in order
floor_index = 0    #0-based depth of the current floor (the test map: -1)
first_floor_index = 0
debug_skipped = False  #a floor was skipped with the debug key: the run isn't ranked
floors_cleared = 0
kills = {}
time_s = 0.0
outcome = None
gold_collected = 0  #every coin picked up or granted this run, whatever was spent in the shop (the score counts it)
greed_pending = False  #greed idol bought in the shop: works on the next floor
greed_active = False   #greed idol working on this floor: vases drop more gold (shop.GREED_GOLD_MULT)
elite_kills = 0  #elite monsters slain this run
elite_bonus = 0  #their extra score: kill weight x tier each (an elite kill is worth weight x (1 + tier) in all)

def floor_sequence(start_map):
    """(the kinds of every floor in the run, the first one's floor_index)."""
    full_run = [GENERATED] * GENERATED_FLOORS + [BOSS_FLOOR]
    if start_map == TEST_MAP:
        return [TEST_MAP] + full_run, -1
    if start_map == BOSS_FLOOR:
        return [BOSS_FLOOR], GENERATED_FLOORS
    if start_map in OLD_LEVELS:
        index = OLD_LEVELS.index(start_map)  #an old level keeps its old depth
        return OLD_LEVELS[index:] + [BOSS_FLOOR], index
    return full_run, 0

def current_kind():
    return floor_kinds[floor_index - first_floor_index]

def has_next_floor():
    return floor_index - first_floor_index + 1 < len(floor_kinds)

def start_run(start_map):
    global floor_kinds, first_floor_index, debug_skipped
    global start, floor_index, floors_cleared, kills, time_s, outcome, gold_collected, greed_pending, greed_active
    global elite_kills, elite_bonus

    start = start_map
    floor_kinds, first_floor_index = floor_sequence(start_map)
    floor_index = first_floor_index
    debug_skipped = False
    floors_cleared = 0
    kills = {}
    time_s = 0.0
    outcome = None
    gold_collected = 0
    greed_pending = False
    greed_active = False
    elite_kills = 0
    elite_bonus = 0

def record_kill(monster_name, elite_tier=0):
    """elite_tier: the tier of an elite kill that pays its bonus (0 = a plain kill, or an elite that pays nothing)."""
    global elite_kills, elite_bonus

    kills[monster_name] = kills.get(monster_name, 0) + 1
    if elite_tier > 0:
        elite_kills += 1
        elite_bonus += high_scores.kill_weight(monster_name) * elite_tier

def floor_cleared():
    global floors_cleared, floor_index, greed_pending, greed_active

    floors_cleared += 1
    floor_index += 1
    greed_active = greed_pending  #an idol bought on this exit works on the floor being entered, and only there
    greed_pending = False

def add_gold(amount):
    global gold_collected
    gold_collected += amount

def add_time(seconds):
    global time_s
    time_s += seconds

def floor_label():
    kind = current_kind()
    if kind == TEST_MAP:
        return "Test map"
    if kind == BOSS_FLOOR:
        return "Boss floor"
    if kind in OLD_LEVELS:
        return f"Old level {OLD_LEVELS.index(kind) + 1}"
    return f"Floor {floor_index + 1}"

def is_ranked():
    """Only runs started on Floor 1 that never skipped a floor enter the saved table."""
    return start == RANKED_START and not debug_skipped

def end_run(run_outcome, gold):
    """Close the run (a win also counts the floor it was won on) and return its summary. gold: the gold collected
    (gold_collected), so spending in the shop never lowers the score."""
    global outcome, floors_cleared

    outcome = run_outcome
    won = run_outcome == WIN
    if won:
        floors_cleared += 1
    return {"score": high_scores.compute_score(floors_cleared, kills, gold, won, elite_bonus),
            "floors_cleared": floors_cleared,
            "floor_reached": floor_label(),
            "kills_total": sum(kills.values()),
            "kills": dict(kills),
            "elite_kills": elite_kills,
            "elite_bonus": elite_bonus,
            "gold": gold,
            "time_s": round(time_s, 1),
            "won": won,
            "start": start,
            "date": time.strftime("%Y-%m-%d %H:%M")}
