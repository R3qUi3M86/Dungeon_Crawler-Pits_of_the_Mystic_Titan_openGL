#Builds a floor from the room pieces (entities/level/pieces.py): a main path from the entrance to the exit on a coarse grid,
#side rooms, sometimes a loop, and 3-wide corridors between facing doorways.
#Pure logic: no window and no game state. All randomness comes from the rng passed in, so a depth, weapon and seed always give
#the same floor. tools/check_floors.py checks the pieces and thousands of floors.
import random
from entities.level.pieces import PIECES, ENTRANCE_ROOM, EXIT_ROOM, PLAIN_ROOM, WEAPON_ROOM, DOORWAY, WEAPON_CELL, ARENA_CELL, ITEM_MARKERS
from utilities.constants import WALL_TORCH, NECROLIGHT
from utilities.spawn_planner import WALL, FLOOR, EXIT, cell_at

GRID_ROWS, GRID_COLS = 3, 4
ROOMS_PER_FLOOR = (5, 6, 7, 8, 9)                         #floors 1-5; deeper floors use the last entry
SIDE_ROOMS = ((1, 1), (1, 2), (1, 2), (2, 3), (2, 3))     #(min, max) of those rooms that lie off the main path
LOOP_CHANCE = 0.5                                         #one extra corridor, never one that bypasses the weapon room
MIRROR_CHANCE = 0.5
ARENA_CHANCE = 0.6             #at most one arena per floor, in any room but the entrance...
ARENA_MIN_DEPTH = 2
ARENA_WEAPONS = (NECROLIGHT,)  #...and always exactly the room of these weapons
GRID_GAP = 3                   #tiles between grid rows and columns: room for a corridor's bend
CORRIDOR_WIDTH = 3             #also the width of a doorway
WALL_BORDER = 2                #wall around a piece; an opened doorway cuts through it
MARGIN_TOP, MARGIN = 3, 2      #wall rows above the floor, and wall on its other sides (as on the handmade maps)
MAX_SIZE = (90, 150)           #rows, cols
CORRIDOR_TORCH_SPACING = 8
MAX_ATTEMPTS = 200

NORTH, SOUTH, WEST, EAST = "N", "S", "W", "E"
STEPS = {NORTH: (-1, 0), SOUTH: (1, 0), WEST: (0, -1), EAST: (0, 1)}
OPPOSITE = {NORTH: SOUTH, SOUTH: NORTH, WEST: EAST, EAST: WEST}

class GeneratedFloor():
    """layout: rows of map characters. items: [[(row, col), name]], as in LEVEL_ITEMS_DICT. arenas: LEVEL_ARENAS-shaped
    entries. rooms: one dict per room: piece name, role, mirrored, grid cell, offset and size in the layout, main (on the main
    path, in order) or side, and arena (is it the floor's arena). attempts: draws it took."""
    def __init__(self, layout, items, arenas, rooms):
        self.layout = layout
        self.items = items
        self.arenas = arenas
        self.rooms = rooms
        self.attempts = 1

class Room():
    """A piece read into plain map characters, its items and its doorways (side -> index of the first doorway cell along
    that side). All cells are relative to the piece until it is placed (offset)."""
    def __init__(self, piece, mirrored=False):
        self.piece = piece
        self.mirrored = mirrored
        rows = [row[::-1] for row in piece["rows"]] if mirrored else piece["rows"]
        self.size = len(rows), len(rows[0])
        self.tiles = []
        self.items = []
        self.doorway_cells = []
        self.weapon_cell = None
        self.arena_cell = None
        self.open_sides = []
        self.offset = [0, 0]
        for row_index, row in enumerate(rows):
            tiles = []
            for col_index, cell in enumerate(row):
                tile = row_index, col_index
                if cell == DOORWAY:
                    self.doorway_cells.append(tile)
                    tiles.append(WALL)
                elif cell == WEAPON_CELL:
                    self.weapon_cell = tile
                    tiles.append(FLOOR)
                elif cell == ARENA_CELL:
                    self.arena_cell = tile
                    tiles.append(FLOOR)
                elif cell in ITEM_MARKERS:
                    self.items.append((tile, ITEM_MARKERS[cell]))
                    tiles.append(FLOOR)
                else:
                    tiles.append(cell)
            self.tiles.append(tiles)
        self.doorways = {}
        for row, col in self.doorway_cells:
            for side, on_side, index in ((NORTH, row == 0, col), (SOUTH, row == self.size[0] - 1, col),
                                         (WEST, col == 0, row), (EAST, col == self.size[1] - 1, row)):
                if on_side:
                    self.doorways[side] = min(index, self.doorways.get(side, index))

    def inward_cells(self, side, first, last):
        """The doorway's 3-wide strip, `first` to `last` tiles in from the edge (0 = the outermost ring)."""
        rows, cols = self.size
        start = self.doorways[side]
        cells = []
        for depth in range(first, last + 1):
            for index in range(start, start + CORRIDOR_WIDTH):
                cells.append({NORTH: (depth, index), SOUTH: (rows - 1 - depth, index),
                              WEST: (index, depth), EAST: (index, cols - 1 - depth)}[side])
        return cells

    def open_doorway(self, side):
        self.open_sides.append(side)
        for row, col in self.inward_cells(side, 0, WALL_BORDER - 1):
            self.tiles[row][col] = FLOOR

    def doorway_index(self, side):
        """The doorway's first row (W, E) or column (N, S) on the canvas."""
        return self.doorways[side] + self.offset[1 if side in (NORTH, SOUTH) else 0]

    def arena_entry(self, shift=(0, 0)):
        """The piece's arena as a LEVEL_ARENAS entry: one gate per opened doorway, on the border ring next to the room, and
        one below the level exit. shift: added to the room's offset."""
        gates = [self.inward_cells(side, WALL_BORDER - 1, WALL_BORDER - 1) for side in self.open_sides]
        exit_gate = [(WALL_BORDER, col) for col, cell in enumerate(self.tiles[WALL_BORDER - 1]) if cell == EXIT]
        if exit_gate:
            gates.append(exit_gate)
        d_row, d_col = self.offset[0] + shift[0], self.offset[1] + shift[1]
        row, col = self.arena_cell or self.weapon_cell
        return {"name": self.piece["name"], "seed": (row + d_row, col + d_col), "reward": (row + d_row, col + d_col),
                "gates": [[(row + d_row, col + d_col) for row, col in gate] for gate in gates], **self.piece["arena"]}

def layout_rng(seed):
    """The generator's own random stream for a floor seed. The spawn planner uses random.Random(seed), so neither one's
    draws move the other's."""
    return random.Random(f"layout {seed}")

def by_depth(values, depth):
    return values[min(depth, len(values)) - 1]

def generate(depth, weapon, rng, seed=None):
    """depth: the floor number (1-based). weapon: the weapon that lies on this floor, or None. seed: only named in the error."""
    for attempt in range(1, MAX_ATTEMPTS + 1):
        floor = try_generate(depth, weapon, rng)
        if floor:
            floor.attempts = attempt
            return floor
    raise RuntimeError(f"no floor after {MAX_ATTEMPTS} attempts: depth {depth}, weapon {weapon}, seed {seed}")

def try_generate(depth, weapon, rng):
    """One draw, or None when it doesn't work out."""
    route = plan_route(depth, weapon, rng)
    if not route:
        return None
    path, side_cells, links, weapon_cell = route
    arena_cell = choose_arena_cell(depth, weapon, path, side_cells, weapon_cell, rng)
    rooms = choose_rooms(depth, weapon, path, side_cells, links, weapon_cell, arena_cell, rng)
    if not rooms:
        return None
    grid_tops, grid_lefts = place_rooms(rooms, links)
    canvas, torch_runs = build_canvas(rooms, links, grid_tops, grid_lefts)

    items = []
    for cell in path + side_cells:
        room = rooms[cell]
        room_items = list(room.items)
        if cell == weapon_cell:
            room_items.append((room.weapon_cell, weapon))
        items += [((row + room.offset[0], col + room.offset[1]), name) for (row, col), name in room_items]
    gate_tiles = [tile for gate in rooms[arena_cell].arena_entry()["gates"] for tile in gate] if arena_cell else []
    items += [(tile, WALL_TORCH) for tile in corridor_torches(canvas, torch_runs, gate_tiles)]

    layout, shift = crop(canvas)
    if len(layout) > MAX_SIZE[0] or len(layout[0]) > MAX_SIZE[1]:
        return None
    room_infos = [{"name": rooms[cell].piece["name"], "role": rooms[cell].piece["role"], "mirrored": rooms[cell].mirrored,
                   "cell": cell, "offset": (rooms[cell].offset[0] + shift[0], rooms[cell].offset[1] + shift[1]),
                   "size": rooms[cell].size, "main": cell in path, "arena": cell == arena_cell} for cell in path + side_cells]
    arenas = [rooms[arena_cell].arena_entry(shift)] if arena_cell else []
    return GeneratedFloor(layout, [[(row + shift[0], col + shift[1]), name] for (row, col), name in items], arenas, room_infos)

### Route ###
def grid_neighbours(cell):
    cells = [(side, (cell[0] + d_row, cell[1] + d_col)) for side, (d_row, d_col) in STEPS.items()]
    return [(side, other) for side, other in cells if 0 <= other[0] < GRID_ROWS and 0 <= other[1] < GRID_COLS]

def plan_route(depth, weapon, rng):
    """(main path, side cells, links as (cell, side, other cell), the weapon room's cell or None), or None at a dead end."""
    side_count = rng.randint(*by_depth(SIDE_ROOMS, depth))
    path_length = by_depth(ROOMS_PER_FLOOR, depth) - side_count

    path = [(rng.randrange(GRID_ROWS), rng.randrange(GRID_COLS))]
    links = []
    while len(path) < path_length:
        options = [(side, cell) for side, cell in grid_neighbours(path[-1]) if cell not in path]
        if len(path) == 1:  #the entrance and exit blocks are in the north wall: no corridor on that side
            options = [(side, cell) for side, cell in options if side != NORTH]
        if len(path) == path_length - 1:
            options = [(side, cell) for side, cell in options if side != SOUTH]
        if not options:
            return None
        side, cell = rng.choice(options)
        links.append((path[-1], side, cell))
        path.append(cell)

    side_cells = []
    while len(side_cells) < side_count:
        options = [(parent, side, cell) for parent in path[1:-1] + side_cells for side, cell in grid_neighbours(parent)
                   if cell not in path and cell not in side_cells]
        if not options:
            return None
        link = rng.choice(options)
        links.append(link)
        side_cells.append(link[2])

    weapon_cell = rng.choice(path[1:-1]) if weapon else None
    if rng.random() < LOOP_CHANCE:
        inner = path[1:-1] + side_cells
        linked = {frozenset((cell, other)) for cell, _, other in links}
        options = [(cell, side, other) for cell in inner for side, other in grid_neighbours(cell)
                   if side in (SOUTH, EAST) and other in inner and frozenset((cell, other)) not in linked]
        options = [link for link in options if not weapon or not bypasses(links + [link], path[0], path[-1], weapon_cell)]
        if options:
            links.append(rng.choice(options))
    return path, side_cells, links, weapon_cell

def bypasses(links, start, end, avoided):
    """Can the end be reached without entering the avoided cell?"""
    reached = [start]
    for cell in reached:
        for a, _, b in links:
            for here, other in ((a, b), (b, a)):
                if here == cell and other != avoided and other not in reached:
                    reached.append(other)
    return end in reached

### Rooms ###
def choose_arena_cell(depth, weapon, path, side_cells, weapon_cell, rng):
    """The grid cell of the floor's arena, or None."""
    if weapon in ARENA_WEAPONS:
        return weapon_cell
    if depth < ARENA_MIN_DEPTH or rng.random() >= ARENA_CHANCE:
        return None
    return rng.choice([cell for cell in path[1:] + side_cells if cell != weapon_cell])

def choose_rooms(depth, weapon, path, side_cells, links, weapon_cell, arena_cell, rng):
    """{grid cell: Room} with the doorways the links need, opened; no piece twice. None if a cell finds no piece."""
    rooms = {}
    used = []
    for cell in path + side_cells:
        sides = [side for a, side, _ in links if a == cell] + [OPPOSITE[side] for _, side, b in links if b == cell]
        role = PLAIN_ROOM
        if cell == path[0]:
            role = ENTRANCE_ROOM
        elif cell == path[-1]:
            role = EXIT_ROOM
        elif cell == weapon_cell:
            role = WEAPON_ROOM
        options = [piece for piece in PIECES if piece["role"] == role and piece["name"] not in used
                   and piece.get("min_depth", 1) <= depth and ("arena" in piece) == (cell == arena_cell) and (role != WEAPON_ROOM or weapon in piece["weapons"])]
        rng.shuffle(options)
        mirrored = rng.random() < MIRROR_CHANCE
        fitting = [room for piece in options for room in (Room(piece, mirrored), Room(piece, not mirrored))
                   if all(side in room.doorways for side in sides)]
        if not fitting:
            return None
        rooms[cell] = fitting[0]
        used.append(fitting[0].piece["name"])
        for side in sides:
            fitting[0].open_doorway(side)
    return rooms

def place_rooms(rooms, links):
    """Set every room's offset and return the first row of each grid row and the first column of each grid column, with one
    extra entry for the end."""
    tops, lefts = {}, {}
    for axis, starts in ((0, tops), (1, lefts)):
        position = 0
        for index in sorted({cell[axis] for cell in rooms}):
            starts[index] = position
            span = max(room.size[axis] for cell, room in rooms.items() if cell[axis] == index)
            align_line(rooms, links, axis, index, position, span)
            position += span + GRID_GAP
            starts[index + 1] = position
    return tops, lefts

def align_line(rooms, links, axis, index, position, span):
    """Shift the rooms of one grid row (axis 0) or column (axis 1) inside their cells, so facing doorways line up where
    possible. Every chain of linked rooms tries each shift of its first room; the straightest wins, then the most centred."""
    side = EAST if axis == 0 else SOUTH
    line = sorted(cell for cell in rooms if cell[axis] == index)
    chains = []
    for cell in line:
        if chains and (chains[-1][-1], side, cell) in links or chains and (cell, OPPOSITE[side], chains[-1][-1]) in links:
            chains[-1].append(cell)
        else:
            chains.append([cell])
    for chain in chains:
        best = None
        for first_shift in range(span - rooms[chain[0]].size[axis] + 1):
            shifts = [first_shift]
            misaligned = 0
            for cell, next_cell in zip(chain, chain[1:]):
                wanted = shifts[-1] + rooms[cell].doorways[side] - rooms[next_cell].doorways[OPPOSITE[side]]
                shift = max(0, min(wanted, span - rooms[next_cell].size[axis]))
                misaligned += abs(wanted - shift)
                shifts.append(shift)
            off_centre = sum(abs(2 * shift - (span - rooms[cell].size[axis])) for cell, shift in zip(chain, shifts))
            if best is None or (misaligned, off_centre) < best[0]:
                best = (misaligned, off_centre), shifts
        for cell, shift in zip(chain, best[1]):
            rooms[cell].offset[axis] = position + shift

### Map ###
def build_canvas(rooms, links, tops, lefts):
    """The whole map as rows of characters, and the corridors' horizontal runs (top row, first col, last col) for torches."""
    canvas = [[WALL] * max(lefts.values()) for _ in range(max(tops.values()))]
    for room in rooms.values():
        for row_index, row in enumerate(room.tiles):
            canvas[room.offset[0] + row_index][room.offset[1]:room.offset[1] + room.size[1]] = row

    def carve(first_row, last_row, first_col, last_col):
        for row in range(first_row, last_row + 1):
            for col in range(first_col, last_col + 1):
                canvas[row][col] = FLOOR

    torch_runs = []
    wide = CORRIDOR_WIDTH - 1
    for a, side, b in links:
        if side in (NORTH, WEST):
            a, side, b = b, OPPOSITE[side], a
        here, there = rooms[a], rooms[b]
        index_a, index_b = here.doorway_index(side), there.doorway_index(OPPOSITE[side])
        low, high = min(index_a, index_b), max(index_a, index_b)
        if side == EAST:
            gap = lefts[b[1]] - GRID_GAP
            first, last = here.offset[1] + here.size[1], there.offset[1] - 1
            carve(index_a, index_a + wide, first, gap + wide)
            carve(low, high + wide, gap, gap + wide)
            carve(index_b, index_b + wide, gap, last)
            if index_a == index_b:
                torch_runs.append((index_a, first - WALL_BORDER, last + WALL_BORDER))
            else:
                torch_runs += [(index_a, first - WALL_BORDER, gap + wide), (index_b, gap, last + WALL_BORDER)]
        else:
            gap = tops[b[0]] - GRID_GAP
            first, last = here.offset[0] + here.size[0], there.offset[0] - 1
            carve(first, gap + wide, index_a, index_a + wide)
            carve(gap, gap + wide, low, high + wide)
            carve(gap, last, index_b, index_b + wide)
            if index_a != index_b:
                torch_runs.append((gap, low, high + wide))
    return canvas, torch_runs

def corridor_torches(canvas, runs, gate_tiles):
    """Tiles under the corridors' north walls, about one every CORRIDOR_TORCH_SPACING tiles, and none on an arena gate."""
    torches = []
    for row, first, last in runs:
        length = last - first + 1
        count = max(1, round(length / CORRIDOR_TORCH_SPACING))
        for number in range(count):
            middle = first + (2 * number + 1) * length // (2 * count)
            for col in sorted(range(first, last + 1), key=lambda col: abs(col - middle)):
                has_wall = all(cell_at(canvas, (row - up, col + d_col)) == WALL for up in (1, 2) for d_col in (-1, 0, 1))
                crowded = any(max(abs(row - other[0]), abs(col - other[1])) < CORRIDOR_TORCH_SPACING // 2 for other in torches)
                if has_wall and not crowded and (row, col) not in gate_tiles:
                    torches.append((row, col))
                    break
    return torches

def crop(canvas):
    """The used part of the canvas with its wall margin, as strings, and the (rows, cols) everything moved by."""
    used_rows = [index for index, row in enumerate(canvas) if any(cell != WALL for cell in row)]
    used_cols = [index for index in range(len(canvas[0])) if any(row[index] != WALL for row in canvas)]
    top, bottom, left, right = used_rows[0], used_rows[-1], used_cols[0], used_cols[-1]
    width = right - left + 1 + 2 * MARGIN
    layout = [WALL * width] * MARGIN_TOP
    layout += [WALL * MARGIN + "".join(row[left:right + 1]) + WALL * MARGIN for row in canvas[top:bottom + 1]]
    layout += [WALL * width] * MARGIN
    return layout, (MARGIN_TOP - top, MARGIN - left)
