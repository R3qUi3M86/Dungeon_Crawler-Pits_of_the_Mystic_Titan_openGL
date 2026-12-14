#Headless check of the randomized spawn rules (utilities/spawn_planner.py) over many seeds, without opening the game window.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_spawns.py [seeds per floor, default 1000]
#Exits 1 on the first rule broken, printing the floor and seed (set spawn_planner.FORCED_SEED to it to see it in game).
import os
import sys
import types
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it

from entities.level.level import LEVEL_01, LEVEL_02, LEVEL_03, LEVEL_LAYOUT_DICT, LEVEL_ITEMS_DICT, LEVEL_MONSTERS_DICT, LEVEL_SPAWN_TABLE
from utilities import spawn_planner as sp
from utilities import elites

FLOOR_DEPTHS = {LEVEL_01: 1, LEVEL_02: 2, LEVEL_03: 3}  #run_state.floor_index + 1 when the floor is played in a run

def check_roll(layout, table, taken, plan):
    start = sp.find_start_tile(layout)
    exits = sp.find_exit_tiles(layout)
    reachable = sp.reachable_tiles(layout, start)
    errors = []
    tiles = [tile for tile, _, _, _ in plan["monsters"]] + [tile for tile, _ in plan["items"]]

    if plan["warnings"]:
        errors += plan["warnings"]
    if len(tiles) != len(set(tiles)):
        errors.append("two placements share a tile")
    for tile in tiles:
        if tile not in reachable or sp.cell_at(layout, tile) not in sp.FLOOR_LIKE:
            errors.append(f"{tile} is not a reachable floor tile")
        if tile in taken or tile == start:
            errors.append(f"{tile} is already taken")

    for tile, name, facing, _ in plan["monsters"]:
        if sp.distance_sq(tile, start) < sp.SAFE_RADIUS**2:
            errors.append(f"{name} at {tile} is inside the safe radius")
        if any(sp.distance_sq(tile, exit_tile) < sp.EXIT_RADIUS**2 for exit_tile in exits):
            errors.append(f"{name} at {tile} is next to the exit")
        if any(sp.cell_at(layout, (tile[0] + d_row, tile[1] + d_col)) in sp.WALL_LIKE for d_row, d_col in sp.ORTHOGONAL):
            errors.append(f"{name} at {tile} touches a wall")
        if name not in table["monster_types"] or not 0 <= facing < 8:
            errors.append(f"bad monster {name} / facing {facing}")

    wall_item_names = set(table.get("wall_items", {}))
    solid = set(taken) | {tile for tile, name in plan["items"] if name in wall_item_names}
    for tile, name in plan["items"]:
        if name in wall_item_names and not sp.is_wall_item_tile(layout, tile, solid - {tile}):
            errors.append(f"{name} at {tile} is off a wall or closes a passage")

    monster_count = len(plan["monsters"])
    if not table["monsters"][0] <= monster_count <= table["monsters"][1]:
        errors.append(f"{monster_count} monsters, outside {table['monsters']}")
    for name, count_range in {**table["items"], **table.get("wall_items", {})}.items():
        count = sum(1 for _, item_name in plan["items"] if item_name == name)
        if not count_range[0] <= count <= count_range[1]:
            errors.append(f"{count} {name}, outside {count_range}")
    return errors

def check_elites(plan, plain_plan, depth):
    """Elites: same layout as without elites, at most one per pack, tiers in range, no more champions than the depth allows."""
    errors = []
    if [entry[:3] for entry in plan["monsters"]] != [entry[:3] for entry in plain_plan["monsters"]] or plan["items"] != plain_plan["items"]:
        errors.append("elite rolls changed the layout")
    if any(entry[3] is not None for entry in plain_plan["monsters"]):
        errors.append("elites without a depth")
    low, high = elites.floor_tier_range(depth)
    champions = 0
    for pack in plan["packs"]:
        pack_elites = [plan["monsters"][index][3] for index in pack if plan["monsters"][index][3] is not None]
        if len(pack_elites) > 1:
            errors.append(f"a pack has {len(pack_elites)} elites")
        for elite in pack_elites:
            if not low <= elite.tier <= high:
                errors.append(f"T{elite.tier} outside {low}-{high}")
            champions += elite.tier >= elites.CHAMPION_TIER
    if champions > elites.floor_max_champions(depth):
        errors.append(f"{champions} champions on one floor")
    if sum(1 for entry in plan["monsters"] if entry[3] is not None) != plan["elites"]:
        errors.append("elite count mismatch")
    return errors

def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    failed = False
    for key, table in LEVEL_SPAWN_TABLE.items():
        layout = LEVEL_LAYOUT_DICT[key]
        taken = {tuple(entry[0]) for entry in LEVEL_ITEMS_DICT[key]} | {tuple(entry[0]) for entry in LEVEL_MONSTERS_DICT[key]}
        totals = {"monsters": 0, "packs": 0, "relaxed": 0, "items": {}, "elites": 0, "tiers": {}}
        for seed in range(seeds):
            depth = FLOOR_DEPTHS[key]
            plan = sp.plan_floor(layout, table, taken, random.Random(seed), depth)
            errors = check_roll(layout, table, taken, plan)
            if plan != sp.plan_floor(layout, table, taken, random.Random(seed), depth):
                errors.append("the same seed gave a different result")
            errors += check_elites(plan, sp.plan_floor(layout, table, taken, random.Random(seed)), depth)
            if errors:
                print(f"FAIL {key} seed={seed}:")
                for error in errors[:10]:
                    print("   ", error)
                failed = True
                break
            totals["monsters"] += len(plan["monsters"])
            totals["packs"] += len(plan["anchors"])
            totals["relaxed"] += 1 if plan["relaxed_anchors"] else 0
            totals["elites"] += plan["elites"]
            for entry in plan["monsters"]:
                if entry[3] is not None:
                    totals["tiers"][entry[3].tier] = totals["tiers"].get(entry[3].tier, 0) + 1
            for _, name in plan["items"]:
                totals["items"][name] = totals["items"].get(name, 0) + 1
        else:
            items = ", ".join(f"{name} {count / seeds:.1f}" for name, count in totals["items"].items())
            print(f"OK   {key}: {seeds} seeds; avg {totals['monsters'] / seeds:.1f} monsters in {totals['packs'] / seeds:.1f} packs; "
                  f"spacing relaxed in {100 * totals['relaxed'] / seeds:.1f}% of rolls")
            print(f"     avg items: {items}")
            tiers = ", ".join(f"T{tier} {count / seeds:.2f}" for tier, count in sorted(totals["tiers"].items()))
            print(f"     avg elites: {totals['elites'] / seeds:.2f} ({tiers})")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
