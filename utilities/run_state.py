#The current run: start map, floors, kills, gold collected, play time. Also the start-map choice, kept across runs.
#Pure logic: imports nothing game-related, so main, monster and menu can all use it without import cycles.
import time
from utilities import high_scores

TEST_MAP = "test"
START_MAPS = [0, 1, 2, 3, TEST_MAP]  #floor indices into level_painter.levels, or the debug test map
DEATH = "death"
WIN = "win"

selected_start = 0

start = 0
floor_index = 0
floors_cleared = 0
kills = {}
time_s = 0.0
outcome = None
gold_collected = 0  #every coin picked up or granted this run, whatever was spent in the shop (the score counts it)
greed_pending = False  #greed idol bought in the shop: works on the next floor
greed_active = False   #greed idol working on this floor: vases drop more gold (shop.GREED_GOLD_MULT)

def start_run(start_map):
    global start, floor_index, floors_cleared, kills, time_s, outcome, gold_collected, greed_pending, greed_active

    start = start_map
    floor_index = -1 if start_map == TEST_MAP else start_map
    floors_cleared = 0
    kills = {}
    time_s = 0.0
    outcome = None
    gold_collected = 0
    greed_pending = False
    greed_active = False

def record_kill(monster_name):
    kills[monster_name] = kills.get(monster_name, 0) + 1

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
    """'Test map' for the debug map, otherwise 'Floor N' (never 'Floor 0')."""
    if start == TEST_MAP and floor_index < 0:
        return "Test map"
    return f"Floor {floor_index + 1}"

def is_ranked():
    """Only runs started on Floor 1 enter the saved table."""
    return start == 0

def end_run(run_outcome, gold):
    """Close the run (a win also counts the floor it was won on) and return its summary. gold: the gold collected
    (gold_collected), so spending in the shop never lowers the score."""
    global outcome, floors_cleared

    outcome = run_outcome
    won = run_outcome == WIN
    if won:
        floors_cleared += 1
    return {"score": high_scores.compute_score(floors_cleared, kills, gold, won),
            "floors_cleared": floors_cleared,
            "floor_reached": floor_label(),
            "kills_total": sum(kills.values()),
            "kills": dict(kills),
            "gold": gold,
            "time_s": round(time_s, 1),
            "won": won,
            "start": start,
            "date": time.strftime("%Y-%m-%d %H:%M")}
