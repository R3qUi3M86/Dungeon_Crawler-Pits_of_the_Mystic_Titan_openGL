#Headless check of the arena rooms (LEVEL_ARENAS, utilities/arenas.py and the planner's arena rules), without opening the
#game window. Run from the repo root: ./venv/Scripts/python.exe tools/check_arenas.py [seeds per floor, default 1000]
#Exits 1 on the first rule broken.
import os
import sys
import types
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it

from entities.level.level import LEVEL_02, LEVEL_03, LEVEL_LAYOUT_DICT, LEVEL_ITEMS_DICT, LEVEL_MONSTERS_DICT, LEVEL_SPAWN_TABLE, LEVEL_ARENAS
from utilities import spawn_planner as sp
from utilities import arenas
from utilities import elites
from utilities.constants import GOLD_COINS, QUARTZ_FLASK, EMERALD_CROSSBOW, NECROLIGHT, EMERALD_CROSSBOW_BOLTS, NECRO_SMALL_AMMO

FLOOR_DEPTHS = {LEVEL_02: 2, LEVEL_03: 3}  #run_state.floor_index + 1 when the floor is played in a run

def fail(message):
    print(f"FAIL {message}")
    sys.exit(1)

def check_data(key, layout, arena):
    problems = arenas.validate(layout, arena, sp.find_start_tile(layout))
    if problems:
        fail(f"{key} {arena['name']}: " + "; ".join(problems))

def check_bad_data():
    """validate must catch broken data: each of these breaks one rule of a good arena."""
    layout = LEVEL_LAYOUT_DICT[LEVEL_02]
    start = sp.find_start_tile(layout)
    good = LEVEL_ARENAS[LEVEL_02][0]
    broken = {"a seed in a wall": {**good, "seed": (0, 0)},
              "a reward cell outside the room": {**good, "reward": start},
              "a reward cell beside a wall": {**good, "reward": (3, 95)},
              "a missing gate (leak to the start)": {**good, "gates": good["gates"][1:]},
              "an open level exit": {**good, "gates": good["gates"][:2]},
              "a gate with a gap": {**good, "gates": [[(8, 82), (8, 83), (8, 85), (8, 86)]] + good["gates"][1:]},
              "a gate away from the room": {**good, "gates": good["gates"] + [[start]]}}
    for text, arena in broken.items():
        if not arenas.validate(layout, arena, start):
            fail(f"validate missed {text}")

def check_enclosed():
    """enclosed_cells holds a pool inside the gates, and validate notices liquid that leads around a gate."""
    rows = ["XXXXXXXXXXXXXXXXXX",
            "X       XX       X",
            "X       XX       X",
            "X  ~~   XX       X",
            "X  ~~            X",
            "X       XX       X",
            "X       XX       X",
            "X       XX       X",
            "XXXXXXXXXXXXXXXXXX"]
    arena = {"name": "test", "seed": (5, 5), "reward": (5, 5), "gates": [[(4, 8)]], "waves": 1, "wave_bonus": 0}
    room, inside = arenas.room_cells(rows, arena), arenas.enclosed_cells(rows, arena)
    if inside - room != {(3, 3), (3, 4), (4, 3), (4, 4)} or not room <= inside or arenas.validate(rows, arena, (4, 15)):
        fail("a pool inside the gates isn't part of the arena")
    rows[6] = "X       ~~       X"
    if (4, 15) in arenas.room_cells(rows, arena) or not arenas.validate(rows, arena, (4, 15)):
        fail("validate missed liquid leading around a gate")

def check_trigger(key, arena, room):
    gates = arenas.gate_cells(arena)
    for row, col in gates:
        for tile in [(row + d_row, col + d_col) for d_row in (-1, 0, 1) for d_col in (-1, 0, 1)]:
            if arenas.hero_triggers(tile, room, arena):
                fail(f"{key} {arena['name']}: triggers at {tile}, next to the gate cell {(row, col)}")
    if not any(arenas.hero_triggers(tile, room, arena) for tile in room):
        fail(f"{key} {arena['name']}: never triggers")

def check_plan(where, layout, table, taken, floor_arenas, seed, depth):
    """One seed of the planner: empty rooms, clear gates, wave sizes, the champion cap and the floor budget. Returns the
    monsters outside, the wave members and the elites among those."""
    monster_tiles = set().union(*(room | gates for _, room, gates in floor_arenas))
    item_tiles = set().union(*(gates for _, _, gates in floor_arenas))
    plan = sp.plan_floor(layout, table, taken, random.Random(seed), depth, floor_arenas)
    if plan["warnings"]:
        fail(f"{where}: " + "; ".join(plan["warnings"]))
    if plan != sp.plan_floor(layout, table, taken, random.Random(seed), depth, floor_arenas):
        fail(f"{where}: the same seed gave a different result")
    for tile, name, _, _ in plan["monsters"]:
        if tile in monster_tiles:
            fail(f"{where}: {name} at {tile} is in an arena")
    for tile, name in plan["items"]:
        if tile in item_tiles:
            fail(f"{where}: {name} at {tile} is on a gate")

    if len(plan["arena_waves"]) != len(floor_arenas):
        fail(f"{where}: {len(plan['arena_waves'])} wave plans for {len(floor_arenas)} arenas")
    members = []
    budget = len(plan["monsters"])
    for (arena, _, _), waves in zip(floor_arenas, plan["arena_waves"]):
        if len(waves) != arena["waves"]:
            fail(f"{where}: {len(waves)} waves in {arena['name']}, not {arena['waves']}")
        low, high = table["pack_size"]
        mult = arena.get("wave_mult", 1)
        budget += sum(len(wave) for wave in waves) // mult
        for index, wave in enumerate(waves):
            base = len(wave) // mult - arena["wave_bonus"] - index
            if not low <= base <= high or len(wave) != len(waves[0]) + index * mult:
                fail(f"{where}: wave {index} of {arena['name']} has {len(wave)} members")
            if sum(1 for _, elite in wave if elite) > 1:
                fail(f"{where}: wave {index} of {arena['name']} has more than one elite")
            if any(name not in table["monster_types"] for name, _ in wave):
                fail(f"{where}: unknown monster type in {arena['name']}")
            members += wave

    champions = arenas.count_champions(members) + arenas.count_champions([(name, elite) for _, name, _, elite in plan["monsters"]])
    if champions > elites.floor_max_champions(depth):
        fail(f"{where}: {champions} champions on one floor")
    if not table["monsters"][0] <= budget <= table["monsters"][1]:
        fail(f"{where}: {budget} monsters with the arenas (without wave_mult), outside {table['monsters']}")
    return len(plan["monsters"]), len(members), sum(1 for _, elite in members if elite)

def check_plans(key, layout, table, taken, floor_arenas, seeds):
    """The planner over many seeds."""
    outside_total = arena_total = elite_total = 0
    for seed in range(seeds):
        outside, members, member_elites = check_plan(f"{key} seed={seed}", layout, table, taken, floor_arenas, seed, FLOOR_DEPTHS[key])
        outside_total += outside
        arena_total += members
        elite_total += member_elites
    print(f"OK   {key}: {seeds} seeds; avg {outside_total / seeds:.1f} monsters outside + {arena_total / seeds:.1f} in arenas "
          f"({elite_total / seeds:.2f} elites)")

def check_wave_tiles(key, layout, table, taken, arena, room):
    """Arrival cells for the smallest to the largest wave, from every cell that can trigger the seal."""
    cells = arenas.spawn_cells(layout, room, arena)
    blocked = {tile for tile in taken if tile in room}
    largest = (table["pack_size"][1] + arena["wave_bonus"] + arena["waves"] - 1) * arena.get("wave_mult", 1)
    rng = random.Random(0)
    distance_total = tile_total = 0
    closest = None
    for hero_tile in sorted(tile for tile in room if arenas.hero_triggers(tile, room, arena)):
        for count in range(1, largest + 1):
            tiles = arenas.pick_wave_tiles(cells, blocked, hero_tile, count, rng)
            where = f"{key} {arena['name']}: hero at {hero_tile}, wave of {count}"
            if len(tiles) != count or len(set(tiles)) != count:
                fail(f"{where}: got {len(set(tiles))} different cells")
            for tile in tiles:
                if tile not in room or tile in blocked or arenas.gate_distance(tile, arena) < arenas.SPAWN_GATE_DISTANCE:
                    fail(f"{where}: bad cell {tile}")
                if abs(tile[0] - hero_tile[0]) > arenas.WAVE_MAX_OFFSET[0] or abs(tile[1] - hero_tile[1]) > arenas.WAVE_MAX_OFFSET[1]:
                    fail(f"{where}: {tile} is outside the update margin")
                distance = sp.distance_sq(tile, hero_tile) ** 0.5
                if distance < arenas.WAVE_HERO_DISTANCE_STEPS[-1]:
                    fail(f"{where}: {tile} is on top of the hero")
                distance_total += distance
                tile_total += 1
                closest = distance if closest is None else min(closest, distance)
    print(f"     {arena['name']}: {len(room)} cells, {len(cells)} spawn cells; waves up to {largest} arrive "
          f"{distance_total / tile_total:.1f} tiles from the hero on average (closest {closest:.1f})")

def check_shove(key, arena, room, gates):
    for tile in gates:
        target = arenas.shove_target(room, gates, set(), tile)
        longest = max(len(gate) for gate in arena["gates"])
        if target not in room or abs(tile[0] - target[0]) + abs(tile[1] - target[1]) > longest:
            fail(f"{key} {arena['name']}: gate cell {tile} shoves to {target}")
        second = arenas.shove_target(room, gates, {target}, tile)
        if second not in room or second == target:
            fail(f"{key} {arena['name']}: gate cell {tile} with {target} taken shoves to {second}")
        if arenas.shove_target(room, gates, room, tile) is not None:
            fail(f"{key} {arena['name']}: shoves into a full room")

def check_reward():
    both = {EMERALD_CROSSBOW, NECROLIGHT}
    for depth in range(1, 10):
        gold = dict(arenas.reward_items(depth, both))[GOLD_COINS]
        if not 0 < gold < dict(arenas.reward_items(depth + 1, both))[GOLD_COINS]:
            fail(f"reward gold doesn't grow from depth {depth}")
    for owned, ammo in ((set(), set()), ({EMERALD_CROSSBOW}, {EMERALD_CROSSBOW_BOLTS}), ({NECROLIGHT}, {NECRO_SMALL_AMMO}),
                        (both, {EMERALD_CROSSBOW_BOLTS, NECRO_SMALL_AMMO})):
        names = [name for name, _ in arenas.reward_items(2, owned)]
        if len(names) != len(set(names)) or set(names) != {GOLD_COINS, QUARTZ_FLASK} | ammo:
            fail(f"reward for {owned or 'no ranged weapon'}: {names}")
    print("OK   rewards: " + ", ".join(f"floor {depth}: {dict(arenas.reward_items(depth, both))[GOLD_COINS]} gold" for depth in FLOOR_DEPTHS.values()))

def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    check_bad_data()
    check_enclosed()
    check_reward()
    for key, level_arenas in LEVEL_ARENAS.items():
        layout = LEVEL_LAYOUT_DICT[key]
        table = LEVEL_SPAWN_TABLE[key]
        taken = {tuple(entry[0]) for entry in LEVEL_ITEMS_DICT[key]} | {tuple(entry[0]) for entry in LEVEL_MONSTERS_DICT[key]}
        for arena in level_arenas:
            check_data(key, layout, arena)
        floor_arenas = [(arena, arenas.room_cells(layout, arena), arenas.gate_cells(arena)) for arena in level_arenas]
        check_plans(key, layout, table, taken, floor_arenas, seeds)
        for arena, room, gates in floor_arenas:
            check_trigger(key, arena, room)
            check_wave_tiles(key, layout, table, taken, arena, room)
            check_shove(key, arena, room, gates)

if __name__ == "__main__":
    main()
