#Run score formula + the persistent top-5 table (scores.json in the repo root).
#Pure logic: imports nothing game-related, so it can be checked headlessly (no window opens).
import json
import os

#Same strings as ETTIN / DARK_BISHOP / IRON_LICH in utilities/constants.py (not imported: constants opens the window)
KILL_WEIGHTS = {"ettin": 10, "dark bishop": 25, "iron lich": 500}
DEFAULT_KILL_WEIGHT = 10
FLOOR_POINTS = 1000
WIN_BONUS = 5000

SCORES_PATH = "scores.json"
TOP_N = 5

def kill_weight(name):
    return KILL_WEIGHTS.get(name, DEFAULT_KILL_WEIGHT)

def compute_score(floors_cleared, kills, gold, won, elite_bonus=0):
    """floors cleared x 1000 + weighted kills + elite bonus + gold (+ 5000 on a win). kills: {monster name: count};
    elite_bonus: run_state.elite_bonus (kill weight x tier per elite kill)."""
    kill_points = sum(kill_weight(name) * count for name, count in kills.items())
    return floors_cleared * FLOOR_POINTS + kill_points + elite_bonus + gold + (WIN_BONUS if won else 0)

def is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)

def load(path=SCORES_PATH):
    """The saved table, best first. A missing file is an empty table; an unreadable one too, with a warning."""
    if not os.path.exists(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as file:
            entries = json.load(file)
        if not isinstance(entries, list):
            raise ValueError("unexpected shape")
        valid = [e for e in entries if isinstance(e, dict) and is_number(e.get("score")) and is_number(e.get("time_s", 0))]
        if len(valid) < len(entries):
            print(f"[scores] skipped {len(entries) - len(valid)} malformed entries in {path}", flush=True)
        valid.sort(key=lambda e: e["score"], reverse=True)  #stable: equal scores keep their order
        return valid[:TOP_N]
    except (OSError, ValueError) as error:
        print(f"[scores] could not read {path} ({error}); starting with an empty table", flush=True)
        return []

def submit(summary, path=SCORES_PATH):
    """Insert a run summary by score (after existing equal scores), keep the best TOP_N and save.
    Returns the 1-based rank, or None if the run didn't make the table."""
    entries = load(path)
    index = len(entries)
    for i, entry in enumerate(entries):
        if summary["score"] > entry["score"]:
            index = i
            break
    if index >= TOP_N:
        return None
    entries.insert(index, summary)
    entries = entries[:TOP_N]
    try:
        with open(path, "w", encoding="utf-8") as file:
            json.dump(entries, file, indent=2)
    except OSError as error:
        print(f"[scores] could not write {path} ({error})", flush=True)
        return None  #not saved: the results screen must not show a rank
    return index + 1
