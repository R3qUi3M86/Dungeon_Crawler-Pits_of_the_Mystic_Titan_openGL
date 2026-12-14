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

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; level/constants use nothing from it

from tools import tile_probe
from entities.level import pieces
from entities.level.level import ENTRANCE, EXIT, WALL, WATER, LAVA, FLOOR, FLOOR_PIT, SIMPLE_CRACK, CORNER_CRACK
from utilities import floor_generator as fg
from utilities import spawn_planner as sp
from utilities.constants import EMERALD_CROSSBOW, NECROLIGHT, WALL_TORCH

DEPTHS = (1, 2, 3, 4, 5)
WEAPON_FLOORS = {2: EMERALD_CROSSBOW, 4: NECROLIGHT}
LAVA_DEPTH = 3
FAR_WINDOW = (23, 35)       #rows, cols of the far proximity window (entity_manager.update_far_proximity_index_matrix)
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
    for (row, col), name in room.items:
        if name == WALL_TORCH and room.tiles[row - 1][col] != WALL:
            problems.append(f"the torch at {(row, col)} has no wall above")
    if problems or not sides:
        return problems or ["no doorway"]

    for side in sides:
        room.open_doorway(side)
    solid = solid_cells(room.items)
    start = room.inward_cells(sorted(sides)[0], 0, 0)[0]
    cut_off = floor_cells(room.tiles) - solid - walkable_from(room.tiles, start, solid)
    if cut_off:
        problems.append(f"{len(cut_off)} floor cells can't be reached from the doorways, e.g. {min(cut_off)}")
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
              "a pit near a doorway": ("too close", {"rows": with_row(3, "XX O        XX")}),
              "a torch in a doorway": ("would hang", {"rows": with_row(2, "XX    t     XX")}),
              "a torch without a wall": ("no wall above", {"rows": with_row(3, "XX t        XX")}),
              "an entrance block in an ordinary room": ("role", {"rows": entrance["rows"]}),
              "a crack below the entrance": ("plain floor", {**entrance, "rows": with_row(2, "XX    *     XX", entrance["rows"])}),
              "an entrance without its block": ("no 'E' block", {"role": pieces.ENTRANCE_ROOM}),
              "a weapon cell in an ordinary room": ("'W' cells", {"rows": with_row(3, "XX   W      XX")}),
              "lava without min_depth": ("lava before", {"rows": with_row(11, "XX     vv   XX", with_row(12, "XX     vv   XX", tall))}),
              "solid decor closing a corner": ("can't be reached", {"rows": with_row(7, "XXu         XX", with_row(8, "XX u        XX"))}),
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
        problems.append(f"{height} x {width} isn't larger than the far proximity window {FAR_WINDOW}")
    border = layout[:fg.MARGIN_TOP] + layout[-fg.MARGIN:] + [row[:fg.MARGIN] + row[-fg.MARGIN:] for row in layout]
    if any(cell != WALL for row in border for cell in row):
        problems.append("the wall margin has a hole")
    unknown = {cell for row in layout for cell in row} - set(LEGEND)
    if unknown:
        return problems + [f"unknown characters {sorted(unknown)}"]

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
    if floor.attempts > EXPECTED_ATTEMPTS:
        problems.append(f"{floor.attempts} attempts")
    return problems

def generate(depth, seed):
    return fg.generate(depth, WEAPON_FLOORS.get(depth), fg.layout_rng(seed), seed)

def check_bypass_test():
    """weapon_bypass itself: a side room can be bypassed, the entrance room can't."""
    floor = generate(1, 0)
    start, exits = sp.find_start_tile(floor.layout), sp.find_exit_tiles(floor.layout)
    side_room = next(room for room in floor.rooms if not room["main"])
    if not weapon_bypass(floor.layout, start, exits, side_room):
        fail("the bypass check missed a room off the main path")

def check_floors(seeds, probes):
    for depth in DEPTHS:
        totals = {"rows": 0, "cols": 0, "floor": 0, "rooms": 0, "side": 0, "attempts": 0}
        most_attempts = 0
        for seed in range(seeds):
            floor = generate(depth, seed)
            problems = floor_problems(floor, depth, WEAPON_FLOORS.get(depth))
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
            most_attempts = max(most_attempts, floor.attempts)
        average = {name: total / seeds for name, total in totals.items()}
        print(f"OK   depth {depth}: {seeds} floors, {min(seeds, probes)} drawn; avg {average['rows']:.0f} x {average['cols']:.0f}, "
              f"{average['floor']:.0f} floor tiles, {average['rooms']:.0f} rooms ({average['side']:.1f} side), "
              f"{average['attempts']:.2f} attempts (most {most_attempts})", flush=True)

def show(depth, seed):
    floor = generate(depth, seed)
    rows = [list(row) for row in floor.layout]
    markers = {name: marker for marker, name in pieces.ITEM_MARKERS.items()}
    for (row, col), name in floor.items:
        rows[row][col] = markers.get(name, pieces.WEAPON_CELL)
    print("\n".join("".join(row).replace(WALL, "#") for row in rows))
    print(f"depth {depth} seed {seed}: {len(rows)} x {len(rows[0])}, {len(floor_cells(floor.layout))} floor tiles, {floor.attempts} attempts")
    for room in floor.rooms:
        print(f"  grid {room['cell']} at {room['offset']}: {room['name']}{' (mirrored)' if room['mirrored'] else ''}, "
              f"{'main path' if room['main'] else 'side room'}")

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
    check_floors(args.seeds, args.probe)

if __name__ == "__main__":
    main()
