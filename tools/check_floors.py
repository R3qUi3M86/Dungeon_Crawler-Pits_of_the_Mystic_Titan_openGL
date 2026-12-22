#Headless check of the generated floors (entities/level/pieces.py, utilities/floor_generator.py), without opening the game
#window: every piece, thousands of floors, and the real sprite picker on some of them (tools/tile_probe.py).
#Run from the repo root: ./venv/Scripts/python.exe tools/check_floors.py [seeds per depth, default 1000] [--probe N]
#  --probe N           floors per depth that go through the sprite picker (default 100)
#  --show DEPTH SEED   print one floor as ASCII with its rooms, and nothing else
#Exits 1 on the first rule broken.
import os
import sys
import types
import argparse
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it

from tools import tile_probe
from tools.check_spawns import check_roll, check_elites
from tools import check_arenas
from entities.level import pieces
from entities.level.level import ENTRANCE, EXIT, WALL, WATER, LAVA, FLOOR, FLOOR_PIT, SIMPLE_CRACK, CORNER_CRACK
from utilities import arenas
from utilities import floor_generator as fg
from utilities import floors
from utilities import run_state
from utilities import spawn_planner as sp
from utilities.constants import EMERALD_CROSSBOW, NECROLIGHT, WALL_TORCH

DEPTHS = (1, 2, 3, 4, 5)
ARENA_SHARES = {1: 0, 4: 1}   #share of the floors with an arena; every other depth: fg.ARENA_CHANCE...
ARENA_SHARE_TOLERANCE = 0.05   #...give or take this (more with few seeds)
FLOOR_TILES = {1: (500, 900), 5: (1200, 1900)}  #average floor tiles at a depth (checked from 200 seeds on)
RUN_LENGTHS = range(4, 9)     #values of run_state.GENERATED_FLOORS that must work
RUNS_PER_LENGTH = 40
LAVA_DEPTH = 3
FAR_WINDOW = (23, 35)       #rows, cols of the near range (entity_manager.NEAR_RANGE each way)
EXPECTED_ATTEMPTS = 50
DOORWAY_CLEARANCE = 3       #floor cells inward from a doorway, and its distance to any liquid or pit
LEGEND = (ENTRANCE, EXIT, WALL, WATER, LAVA, FLOOR, FLOOR_PIT, SIMPLE_CRACK, CORNER_CRACK)
MARKERS = (pieces.DOORWAY, pieces.WEAPON_CELL, pieces.ARENA_CELL, *pieces.ITEM_MARKERS)
ALL_SIDES = {fg.NORTH, fg.SOUTH, fg.WEST, fg.EAST}

def fail(message):
    print(f"FAIL {message}")
    sys.exit(1)

def walkable_from(layout, start, solid):
    """Floor cells reachable from start (4-connected) with the solid cells blocked."""
    rows = [list(row) for row in layout]
    for row, col in solid:
        rows[row][col] = WALL
    return sp.reachable_tiles(rows, start)

def floor_cells(layout):
    return {(row, col) for row, line in enumerate(layout) for col, cell in enumerate(line) if cell in sp.FLOOR_LIKE}

def thin_walls(layout):
    """Wall cells that aren't part of any 2 x 2 block of wall (the entrance, the exit and everything outside count as wall)."""
    def is_wall(row, col):
        return sp.cell_at(layout, (row, col)) in sp.WALL_LIKE

    return [(row, col) for row, line in enumerate(layout) for col, cell in enumerate(line) if cell in sp.WALL_LIKE
            and not any(all(is_wall(row + up + i, col + left + j) for i in (0, 1) for j in (0, 1)) for up in (-1, 0) for left in (-1, 0))]

def thin_liquids(layout):
    """Water and lava cells that aren't part of any 2 x 2 block of the same liquid: the sprite picker has no tile for a
    liquid strip 1 tile wide (e.g. a pond row that sticks out one tile further than the row next to it)."""
    def same(row, col, liquid):
        return sp.cell_at(layout, (row, col)) == liquid

    return [(row, col) for row, line in enumerate(layout) for col, cell in enumerate(line) if cell in (WATER, LAVA)
            and not any(all(same(row + up + i, col + left + j, cell) for i in (0, 1) for j in (0, 1)) for up in (-1, 0) for left in (-1, 0))]

def solid_cells(items):
    return {tuple(tile) for tile, name in items if name in pieces.SOLID_DECOR}

### Pieces ###
def piece_layout(piece, mirrored, sides):
    """The piece alone with these doorways open, in the generator's wall margin."""
    room = fg.Room(piece, mirrored)
    for side in sides:
        room.open_doorway(side)
    width = room.size[1] + 2 * fg.MARGIN
    layout = [WALL * width] * fg.MARGIN_TOP
    layout += [WALL * fg.MARGIN + "".join(row) + WALL * fg.MARGIN for row in room.tiles]
    return layout + [WALL * width] * fg.MARGIN

def block_problems(piece, room, cell_type, role):
    """EEE / NNN: two rows high and three wide in the north wall, and only in its own role."""
    cells = [(row, col) for row, line in enumerate(room.tiles) for col, cell in enumerate(line) if cell == cell_type]
    if piece["role"] != role:
        return [f"'{cell_type}' in a piece of role {piece['role']}"] if cells else []
    if not cells:
        return [f"no '{cell_type}' block"]
    first_col = min(col for _, col in cells)
    if sorted(cells) != [(row, col) for row in (0, 1) for col in range(first_col, first_col + 3)]:
        return [f"the '{cell_type}' block isn't 3 wide and 2 high in the north wall"]
    if room.tiles[2][first_col + 1] != FLOOR:
        return [f"the cell below the middle '{cell_type}' isn't plain floor"]
    return []

def doorway_problems(room, side):
    problems = []
    if any(room.tiles[row][col] not in sp.FLOOR_LIKE
           for row, col in room.inward_cells(side, fg.WALL_BORDER, fg.WALL_BORDER + DOORWAY_CLEARANCE - 1)):
        problems.append(f"doorway {side}: less than {DOORWAY_CLEARANCE} floor cells inward")
    passage = room.inward_cells(side, 0, fg.WALL_BORDER - 1)
    for row, line in enumerate(room.tiles):
        for col, cell in enumerate(line):
            if cell in (WATER, LAVA, FLOOR_PIT) and min(max(abs(row - r), abs(col - c)) for r, c in passage) <= DOORWAY_CLEARANCE:
                problems.append(f"doorway {side}: '{cell}' at {(row, col)} is too close")
    if side == fg.NORTH:
        below = room.inward_cells(side, fg.WALL_BORDER, fg.WALL_BORDER)
        problems += [f"the torch at {tile} would hang in doorway {side}" for tile, name in room.items if name == WALL_TORCH and tile in below]
    return problems

def piece_problems(piece):
    """Broken authoring rules of one piece, as texts (empty = fine)."""
    rows = piece["rows"]
    if len({len(row) for row in rows}) != 1:
        return ["rows of different length"]
    unknown = {cell for row in rows for cell in row} - set(LEGEND) - set(MARKERS)
    if unknown:
        return [f"unknown characters {sorted(unknown)}"]
    if piece["role"] not in (pieces.ENTRANCE_ROOM, pieces.EXIT_ROOM, pieces.PLAIN_ROOM, pieces.WEAPON_ROOM):
        return [f"unknown role {piece['role']}"]

    room = fg.Room(piece)
    height, width = room.size
    problems = []
    for row in range(height):
        for col in range(width):
            ring = min(row, col, height - 1 - row, width - 1 - col)
            if ring >= fg.WALL_BORDER:
                continue
            if rows[row][col] not in (WALL, ENTRANCE, EXIT) and not (rows[row][col] == pieces.DOORWAY and ring == 0):
                problems.append(f"the wall border has '{rows[row][col]}' at {(row, col)}")
    if problems:
        return problems

    for side in room.doorways:
        strip = room.inward_cells(side, 0, 0)
        on_side = [tile for tile in room.doorway_cells if {fg.NORTH: tile[0] == 0, fg.SOUTH: tile[0] == height - 1,
                                                           fg.WEST: tile[1] == 0, fg.EAST: tile[1] == width - 1}[side]]
        if sorted(strip) != sorted(on_side):
            problems.append(f"side {side} doesn't have exactly one doorway of 3 cells")
    if problems:
        return problems

    problems += block_problems(piece, room, ENTRANCE, pieces.ENTRANCE_ROOM) + block_problems(piece, room, EXIT, pieces.EXIT_ROOM)
    for side in room.doorways:
        problems += doorway_problems(room, side)
    sides = set(room.doorways)
    if piece["role"] == pieces.PLAIN_ROOM and sides != ALL_SIDES:
        problems.append("an ordinary room needs a doorway on all four sides")
    if piece["role"] in (pieces.ENTRANCE_ROOM, pieces.EXIT_ROOM) and sides != ALL_SIDES - {fg.NORTH}:
        problems.append("an entrance or exit needs doorways on the south, east and west")
    if piece["role"] == pieces.WEAPON_ROOM:
        if len(sides) < 3:
            problems.append("a weapon room needs doorways on at least three sides")
        if not piece.get("weapons"):
            problems.append("a weapon room needs its list of weapons")
    for marker, wanted in ((pieces.WEAPON_CELL, piece["role"] == pieces.WEAPON_ROOM), (pieces.ARENA_CELL, None)):
        count = sum(row.count(marker) for row in rows)
        if count > 1 or (wanted is not None and count != int(wanted)):
            problems.append(f"{count} '{marker}' cells")
    if any(LAVA in row for row in rows) and piece.get("min_depth", 1) < LAVA_DEPTH:
        problems.append(f"lava before floor {LAVA_DEPTH}")
    if "arena" in piece:
        if piece["role"] == pieces.ENTRANCE_ROOM:
            problems.append("an entrance can't be an arena")
        if room.arena_cell is None and room.weapon_cell is None:
            problems.append("an arena needs an 'R' cell")
        if not {"waves", "wave_bonus"} <= set(piece["arena"]) <= {"waves", "wave_bonus", "wave_mult"}:
            problems.append(f"arena data {piece['arena']}")
    elif room.arena_cell is not None:
        problems.append("an 'R' cell without arena data")
    elif any(weapon in fg.ARENA_WEAPONS for weapon in piece.get("weapons", [])):
        problems.append(f"a room for {piece['weapons']} has to be an arena")
    for (row, col), name in room.items:
        if name == WALL_TORCH and room.tiles[row - 1][col] != WALL:
            problems.append(f"the torch at {(row, col)} has no wall above")
    thin = thin_walls(room.tiles)
    if thin:
        problems.append(f"wall thinner than 2 x 2 at {thin[0]}")
    thin = thin_liquids(room.tiles)
    if thin:
        problems.append(f"liquid thinner than 2 x 2 at {thin[0]}")
    if problems or not sides:
        return problems or ["no doorway"]

    for side in sides:
        room.open_doorway(side)
    solid = solid_cells(room.items)
    start = room.inward_cells(sorted(sides)[0], 0, 0)[0]
    cut_off = floor_cells(room.tiles) - solid - walkable_from(room.tiles, start, solid)
    if cut_off:
        problems.append(f"{len(cut_off)} floor cells can't be reached from the doorways, e.g. {min(cut_off)}")
    if "arena" in piece:
        problems += arenas.validate(["".join(row) for row in room.tiles], room.arena_entry(), None)
    if problems:
        return problems

    for mirrored in (False, True):
        for open_sides in [[side] for side in sorted(sides)] + [sorted(sides)]:
            for (row, col), layer, text in tile_probe.probe(piece_layout(piece, mirrored, open_sides)):
                problems.append(f"{text} at {(row - fg.MARGIN_TOP, col - fg.MARGIN)}, {layer} layer"
                                f"{', mirrored' if mirrored else ''}, open {''.join(open_sides)}")
    return problems

def check_pieces():
    names = [piece["name"] for piece in pieces.PIECES]
    if len(set(names)) != len(names):
        fail("two pieces share a name")
    for piece in pieces.PIECES:
        problems = piece_problems(piece)
        if problems:
            fail(f"piece '{piece['name']}': " + "; ".join(problems[:5]))
    for depth in DEPTHS:
        allowed = sum(1 for piece in pieces.PIECES if piece["role"] == pieces.PLAIN_ROOM and "arena" not in piece and piece.get("min_depth", 1) <= depth)
        needed = fg.by_depth(fg.ROOMS_PER_FLOOR, depth) - 2 - (1 if floors.weapon_on_floor(depth) else 0)
        if allowed < needed:
            fail(f"depth {depth} needs {needed} ordinary rooms, only {allowed} are allowed there")
    roles = ", ".join(f"{sum(1 for piece in pieces.PIECES if piece['role'] == role)} {role}"
                      for role in (pieces.ENTRANCE_ROOM, pieces.EXIT_ROOM, pieces.PLAIN_ROOM, pieces.WEAPON_ROOM))
    print(f"OK   {len(names)} pieces ({roles})")

GOOD_ROWS = ["XXXXXDDDXXXXXX",
             "XXXXXXXXXXXXXX",
             "XXt         XX",
             "XX          XX",
             "DX          XD",
             "DX          XD",
             "DX          XD",
             "XX          XX",
             "XX          XX",
             "XXXXXXXXXXXXXX",
             "XXXXXDDDXXXXXX"]

def with_row(index, row, rows=None):
    rows = list(rows or GOOD_ROWS)
    rows[index] = row
    return rows

def check_bad_pieces():
    """piece_problems must catch broken pieces: each of these breaks one rule of a good one."""
    good = {"name": "good", "role": pieces.PLAIN_ROOM, "rows": GOOD_ROWS}
    if piece_problems(good):
        fail(f"the good test piece has problems: {piece_problems(good)}")
    entrance = {**good, "role": pieces.ENTRANCE_ROOM,
                "rows": with_row(0, "XXXXXEEEXXXXXX", with_row(1, "XXXXXEEEXXXXXX"))}
    if piece_problems(entrance):
        fail(f"the good test entrance has problems: {piece_problems(entrance)}")
    tall = GOOD_ROWS[:7] + ["XX          XX"] * 9 + GOOD_ROWS[7:]  #rows 11 and 12 are clear of every doorway
    broken = {"rows of different length": ("different length", {"rows": with_row(3, "XX         XX")}),
              "an unknown character": ("unknown characters", {"rows": with_row(3, "XX   ?      XX")}),
              "a thin border": ("wall border", {"rows": with_row(1, "XXX XXXXXXXXXX")}),
              "a doorway 2 wide": ("one doorway", {"rows": with_row(0, "XXXXXDDXXXXXXX")}),
              "two doorways on a side": ("one doorway", {"rows": with_row(0, "XXDDDXXXXDDDXX")}),
              "a missing doorway": ("all four sides", {"rows": with_row(0, "XXXXXXXXXXXXXX")}),
              "a wall in front of a doorway": ("floor cells inward", {"rows": with_row(4, "DX XX       XD")}),
              "a wall 1 tile high": ("thinner than 2 x 2", {"rows": with_row(11, "XX   XXXX   XX", tall)}),
              "a wall with a thin foot": ("thinner than 2 x 2", {"rows": with_row(10, "XX   XX     XX", with_row(11, "XX   XX     XX", with_row(12, "XX   XXXX   XX", tall)))}),
              "an arena cell without arena data": ("without arena data", {"rows": with_row(5, "DX    R     XD")}),
              "an arena without its cell": ("needs an 'R'", {"arena": {"waves": 2, "wave_bonus": 0}}),
              "an arena with misspelled data": ("arena data", {"arena": {"waves": 2, "bonus": 0}, "rows": with_row(5, "DX    R     XD")}),
              "an arena cell beside a wall": ("loot ring", {"arena": {"waves": 2, "wave_bonus": 0}, "rows": with_row(7, "XXR         XX")}),
              "a Necrolight room without an arena": ("has to be an arena", {"role": pieces.WEAPON_ROOM, "weapons": [NECROLIGHT], "rows": with_row(5, "DX    W     XD")}),
              "a pit near a doorway": ("too close", {"rows": with_row(3, "XX O        XX")}),
              "a torch in a doorway": ("would hang", {"rows": with_row(2, "XX    t     XX")}),
              "a torch without a wall": ("no wall above", {"rows": with_row(3, "XX t        XX")}),
              "an entrance block in an ordinary room": ("role", {"rows": entrance["rows"]}),
              "a crack below the entrance": ("plain floor", {**entrance, "rows": with_row(2, "XX    *     XX", entrance["rows"])}),
              "an entrance without its block": ("no 'E' block", {"role": pieces.ENTRANCE_ROOM}),
              "a weapon cell in an ordinary room": ("'W' cells", {"rows": with_row(3, "XX   W      XX")}),
              "lava without min_depth": ("lava before", {"rows": with_row(11, "XX     vv   XX", with_row(12, "XX     vv   XX", tall))}),
              "solid decor closing a corner": ("can't be reached", {"rows": with_row(7, "XXu         XX", with_row(8, "XX u        XX"))}),
              "a water tile sticking out of a pond": ("liquid thinner than 2 x 2", {"rows": with_row(11, "XX    ~~~   XX", with_row(12, "XX     ~~   XX", tall))}),
              "liquid against a wall corner": ("no sprite", {"min_depth": LAVA_DEPTH, "rows": with_row(11, "XX   XXvv   XX", with_row(12, "XX   XXvv   XX", tall))})}
    for text, (expected, changes) in broken.items():
        problems = piece_problems({**good, **changes})
        if not any(expected in problem for problem in problems):
            fail(f"the piece check missed {text} (found: {problems})")
    print(f"OK   {len(broken)} broken pieces are caught")

### Floors ###
def weapon_bypass(layout, start, exits, room):
    """Can the exit be reached without entering the room? (Its floor, doorways included, counts as wall.)"""
    (top, left), (height, width) = room["offset"], room["size"]
    blocked = {(row, col) for row in range(top, top + height) for col in range(left, left + width)}
    reached = walkable_from(layout, start, blocked)
    return any((row + 1, col) in reached for row, col in exits)

def floor_problems(floor, depth, weapon):
    layout = floor.layout
    height, width = len(layout), len(layout[0])
    problems = []
    if len({len(row) for row in layout}) != 1:
        return ["rows of different length"]
    if height > fg.MAX_SIZE[0] or width > fg.MAX_SIZE[1]:
        problems.append(f"{height} x {width} is larger than {fg.MAX_SIZE}")
    if height <= FAR_WINDOW[0] or width <= FAR_WINDOW[1]:
        problems.append(f"{height} x {width} isn't larger than the near range {FAR_WINDOW}")
    border = layout[:fg.MARGIN_TOP] + layout[-fg.MARGIN:] + [row[:fg.MARGIN] + row[-fg.MARGIN:] for row in layout]
    if any(cell != WALL for row in border for cell in row):
        problems.append("the wall margin has a hole")
    unknown = {cell for row in layout for cell in row} - set(LEGEND)
    if unknown:
        return problems + [f"unknown characters {sorted(unknown)}"]

    thin = thin_walls(layout)
    if thin:
        problems.append(f"{len(thin)} cells of wall thinner than 2 x 2, e.g. {thin[0]}")
    thin = thin_liquids(layout)
    if thin:
        problems.append(f"{len(thin)} cells of liquid thinner than 2 x 2, e.g. {thin[0]}")

    start, exits = sp.find_start_tile(layout), sp.find_exit_tiles(layout)
    if start is None or sum(row.count(ENTRANCE) for row in layout) != 6:
        return problems + ["not exactly one start block"]
    if len(exits) != 6:
        return problems + ["not exactly one exit block"]

    solid = solid_cells(floor.items)
    reached = walkable_from(layout, start, solid)
    cut_off = floor_cells(layout) - solid - reached
    if cut_off:
        problems.append(f"{len(cut_off)} floor cells can't be reached, e.g. {min(cut_off)}")
    exit_col = min(col for _, col in exits) + 1
    if (max(row for row, _ in exits) + 1, exit_col) not in reached:
        problems.append("the exit can't be reached")

    tiles = [tuple(tile) for tile, _ in floor.items]
    if len(set(tiles)) != len(tiles):
        problems.append("two items share a tile")
    for (row, col), name in floor.items:
        if layout[row][col] not in sp.FLOOR_LIKE or (row, col) == start:
            problems.append(f"{name} at {(row, col)} isn't on a free floor tile")
        if name == WALL_TORCH and layout[row - 1][col] != WALL:
            problems.append(f"the torch at {(row, col)} has no wall above")

    names = [room["name"] for room in floor.rooms]
    if len(set(names)) != len(names):
        problems.append("a piece appears twice")
    if len(names) != fg.by_depth(fg.ROOMS_PER_FLOOR, depth):
        problems.append(f"{len(names)} rooms")
    low, high = fg.by_depth(fg.SIDE_ROOMS, depth)
    if not low <= sum(1 for room in floor.rooms if not room["main"]) <= high:
        problems.append("wrong number of side rooms")
    if depth < LAVA_DEPTH and any(LAVA in row for row in layout):
        problems.append(f"lava on floor {depth}")

    weapons = [name for _, name in floor.items if name in (EMERALD_CROSSBOW, NECROLIGHT)]
    if weapons != ([weapon] if weapon else []):
        problems.append(f"weapons {weapons} instead of {weapon}")
    weapon_rooms = [room for room in floor.rooms if room["role"] == pieces.WEAPON_ROOM]
    if len(weapon_rooms) != (1 if weapon else 0):
        problems.append(f"{len(weapon_rooms)} weapon rooms")
    for room in weapon_rooms:
        if weapon_bypass(layout, start, exits, room):
            problems.append(f"the weapon room '{room['name']}' can be bypassed")

    arena_rooms = [room for room in floor.rooms if room["arena"]]
    if len(floor.arenas) > 1 or [room["name"] for room in arena_rooms] != [arena["name"] for arena in floor.arenas]:
        problems.append(f"arenas {[arena['name'] for arena in floor.arenas]} in rooms {[room['name'] for room in arena_rooms]}")
    with_data = [piece["name"] for piece in pieces.PIECES if "arena" in piece]
    if [name for name in names if name in with_data] != [room["name"] for room in arena_rooms]:
        problems.append("an arena piece that isn't the floor's arena")
    if weapon in fg.ARENA_WEAPONS and arena_rooms != weapon_rooms:
        problems.append(f"{weapon} doesn't lie in the arena")
    for arena in floor.arenas:
        problems += [f"arena {arena['name']}: {text}" for text in arenas.validate(layout, arena, start)]
        if any(tile in arenas.gate_cells(arena) for tile in tiles):
            problems.append("an item on an arena gate")
    if floor.attempts > EXPECTED_ATTEMPTS:
        problems.append(f"{floor.attempts} attempts")
    return problems

def generate(depth, seed):
    return fg.generate(depth, floors.weapon_on_floor(depth), fg.layout_rng(seed), seed)

def spawn_problems(floor, depth, seed):
    """The spawn planner on the floor as the game runs it: the rules of check_spawns.py."""
    table = fg.by_depth(floors.GENERATED_SPAWN_TABLE, depth)
    taken = {tuple(tile) for tile, _ in floor.items}
    floor_arenas = [(arena, arenas.room_cells(floor.layout, arena), arenas.gate_cells(arena)) for arena in floor.arenas]
    plan = sp.plan_floor(floor.layout, table, taken, random.Random(seed), depth, floor_arenas)
    roll_table = table
    if floor_arenas:
        check_arena_rules(floor, depth, seed, table, taken, floor_arenas)
        roll_table = {**table, "monsters": (0, table["monsters"][1])}  #the waves are part of the total: check_plan counts both
    plain_plan = sp.plan_floor(floor.layout, table, taken, random.Random(seed), None, floor_arenas)
    return check_roll(floor.layout, roll_table, taken, plan) + check_elites(plan, plain_plan, depth)

checked_wave_tiles = set()

def check_arena_rules(floor, depth, seed, table, taken, floor_arenas):
    """The rules of check_arenas.py. The slow one, wave tiles, runs once per piece, mirroring and pack size."""
    key = f"depth {depth} seed {seed}"
    check_arenas.check_plan(key, floor.layout, table, taken, floor_arenas, seed, depth)
    mirrored = next(room["mirrored"] for room in floor.rooms if room["arena"])
    for arena, room, gates in floor_arenas:
        check_arenas.check_trigger(key, arena, room)
        check_arenas.check_shove(key, arena, room, gates)
        variant = arena["name"], mirrored, table["pack_size"]
        if variant not in checked_wave_tiles:
            checked_wave_tiles.add(variant)
            check_arenas.check_wave_tiles(key, floor.layout, table, taken, arena, room)

def check_sequences():
    """The floors and labels of a run from every start."""
    length = run_state.GENERATED_FLOORS
    generated = [f"Floor {number}" for number in range(1, length + 1)]
    expected = {run_state.RANKED_START: (1, generated + ["Boss floor"]),
                run_state.BOSS_FLOOR: (length + 1, ["Boss floor"]),
                "level_01": (1, ["Old level 1", "Old level 2", "Old level 3", "Boss floor"]),
                "level_02": (2, ["Old level 2", "Old level 3", "Boss floor"]),
                "level_03": (3, ["Old level 3", "Boss floor"]),
                run_state.TEST_MAP: (0, ["Test map"] + generated + ["Boss floor"])}
    if list(expected) != run_state.START_MAPS:
        fail(f"start maps {run_state.START_MAPS}")
    for start, (depth, labels) in expected.items():
        run_state.start_run(start)
        if run_state.floor_index + 1 != depth:
            fail(f"a run from {start} starts at depth {run_state.floor_index + 1}")
        found = [run_state.floor_label()]
        while run_state.has_next_floor():
            run_state.floor_cleared()
            found.append(run_state.floor_label())
        if found != labels or run_state.current_kind() != run_state.BOSS_FLOOR:
            fail(f"a run from {start} plays {found}")
        if run_state.is_ranked() != (start == run_state.RANKED_START):
            fail(f"a run from {start}: wrong ranking")

def check_run_lengths():
    """Whole runs for other values of GENERATED_FLOORS: the floor rules, and each weapon exactly once."""
    standard = run_state.GENERATED_FLOORS
    for length in RUN_LENGTHS:
        run_state.GENERATED_FLOORS = length
        check_sequences()
        for run in range(RUNS_PER_LENGTH):
            run_state.start_run(run_state.RANKED_START)
            weapons = []
            while run_state.current_kind() == run_state.GENERATED:
                depth = run_state.floor_index + 1
                seed = 1000000 + run * 100 + depth
                problems = floor_problems(generate(depth, seed), depth, floors.weapon_on_floor(depth))
                if problems:
                    fail(f"{length} generated floors, depth {depth} seed {seed}: " + "; ".join(problems[:5]))
                weapons += [name for _, name in floors.generated_floor(depth, seed).items if name in (EMERALD_CROSSBOW, NECROLIGHT)]
                run_state.floor_cleared()
            if sorted(weapons) != sorted((EMERALD_CROSSBOW, NECROLIGHT)):
                fail(f"{length} generated floors: the run holds {weapons}")
    run_state.GENERATED_FLOORS = standard
    print(f"OK   run lengths {RUN_LENGTHS[0]}-{RUN_LENGTHS[-1]}: {RUNS_PER_LENGTH} runs each, every weapon once; floors and labels of all {len(run_state.START_MAPS)} starts")

def check_bypass_test():
    """weapon_bypass itself: a side room can be bypassed, the entrance room can't."""
    floor = generate(1, 0)
    start, exits = sp.find_start_tile(floor.layout), sp.find_exit_tiles(floor.layout)
    side_room = next(room for room in floor.rooms if not room["main"])
    if not weapon_bypass(floor.layout, start, exits, side_room):
        fail("the bypass check missed a room off the main path")

def check_floors(seeds, probes):
    for depth in DEPTHS:
        totals = {"rows": 0, "cols": 0, "floor": 0, "rooms": 0, "side": 0, "attempts": 0, "arenas": 0}
        most_attempts = 0
        for seed in range(seeds):
            floor = generate(depth, seed)
            problems = floor_problems(floor, depth, floors.weapon_on_floor(depth))
            if not problems:
                problems = spawn_problems(floor, depth, seed)
            again = generate(depth, seed)
            if (again.layout, again.items, again.rooms) != (floor.layout, floor.items, floor.rooms):
                problems.append("the same seed gave a different floor")
            if seed < probes and not problems:
                problems = [f"{text} at {tile}, {layer} layer" for tile, layer, text in tile_probe.probe(floor.layout)]
            if problems:
                fail(f"depth {depth} seed {seed}: " + "; ".join(problems[:5]))
            totals["rows"] += len(floor.layout)
            totals["cols"] += len(floor.layout[0])
            totals["floor"] += len(floor_cells(floor.layout))
            totals["rooms"] += len(floor.rooms)
            totals["side"] += sum(1 for room in floor.rooms if not room["main"])
            totals["attempts"] += floor.attempts
            totals["arenas"] += len(floor.arenas)
            most_attempts = max(most_attempts, floor.attempts)
        average = {name: total / seeds for name, total in totals.items()}
        share = ARENA_SHARES.get(depth, fg.ARENA_CHANCE)
        tolerance = max(ARENA_SHARE_TOLERANCE, 2 / seeds**0.5) if 0 < share < 1 else 0
        if abs(average["arenas"] - share) > tolerance:
            fail(f"depth {depth}: {100 * average['arenas']:.0f}% of the floors have an arena, not {100 * share:.0f}%")
        low, high = FLOOR_TILES.get(depth, (0, average["floor"]))
        if seeds >= 200 and not low <= average["floor"] <= high:
            fail(f"depth {depth}: {average['floor']:.0f} floor tiles on average, outside {low}-{high}")
        print(f"OK   depth {depth}: {seeds} floors, {min(seeds, probes)} drawn; avg {average['rows']:.0f} x {average['cols']:.0f}, "
              f"{average['floor']:.0f} floor tiles, {average['rooms']:.0f} rooms ({average['side']:.1f} side), {100 * average['arenas']:.0f}% with an arena, "
              f"{average['attempts']:.2f} attempts (most {most_attempts})", flush=True)

def show(depth, seed):
    floor = generate(depth, seed)
    rows = [list(row) for row in floor.layout]
    for arena in floor.arenas:
        for row, col in arenas.gate_cells(arena):
            rows[row][col] = "="  #the gates of the arena
    markers = {name: marker for marker, name in pieces.ITEM_MARKERS.items()}
    for (row, col), name in floor.items:
        rows[row][col] = markers.get(name, pieces.WEAPON_CELL)
    print("\n".join("".join(row).replace(WALL, "#") for row in rows))
    print(f"depth {depth} seed {seed}: {len(rows)} x {len(rows[0])}, {len(floor_cells(floor.layout))} floor tiles, {floor.attempts} attempts")
    for room in floor.rooms:
        print(f"  grid {room['cell']} at {room['offset']}: {room['name']}{' (mirrored)' if room['mirrored'] else ''}, "
              f"{'main path' if room['main'] else 'side room'}{', arena' if room['arena'] else ''}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("seeds", nargs="?", type=int, default=1000)
    parser.add_argument("--probe", type=int, default=100)
    parser.add_argument("--show", nargs=2, type=int, metavar=("DEPTH", "SEED"))
    args = parser.parse_args()
    if args.show:
        show(*args.show)
        return
    check_bad_pieces()
    check_pieces()
    check_bypass_test()
    check_run_lengths()
    check_floors(args.seeds, args.probe)

if __name__ == "__main__":
    main()
