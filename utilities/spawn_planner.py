#Random monster and loot placement for one floor (roguelite runs).
#Pure logic: standard library only, so it imports without opening the game window (tools/check_spawns.py runs it headlessly).
#All randomness comes from the rng passed in: the same layout, table, taken tiles and seed always give the same result.
import random
from utilities import elites
from utilities import arenas as arena_rules  #circular (arenas uses this module's helpers): only used inside functions

FORCED_SEED = None  #set to a seed printed in the console ("[floor] ... seed=...") to get that floor again: layout, monsters and loot

#Legend characters: a copy of the legend in entities/level/level.py (keep in sync)
ENTRANCE = "E"
EXIT = "N"
WALL = "X"
WATER = "~"
LAVA = "v"
FLOOR = " "
FLOOR_PIT = "O"
SIMPLE_CRACK = "*"
CORNER_CRACK = "`"
WALL_LIKE = (ENTRANCE, EXIT, WALL)
IMPASSABLE = (ENTRANCE, EXIT, WALL, WATER, LAVA, FLOOR_PIT)
FLOOR_LIKE = (FLOOR, SIMPLE_CRACK, CORNER_CRACK)

#Placement rules (distances in tiles)
SAFE_RADIUS = 10                #no monster this close (straight line) to the start tile
EXIT_RADIUS = 3                 #no monster this close to any exit cell
PACK_SPACING_STEPS = (6, 4, 2)  #minimum distance between pack anchors; relaxed step by step when a floor runs out of room
PACK_RADIUS = 2                 #pack members stand within this many tiles (square) of their anchor
GUARD_RADIUS = 3                #"guarded" pickups lie within this many tiles (square) of a pack anchor
GUARDED_SHARE = 0.5             #share of pickups that are guarded
VASE_CLUSTER = (1, 3)           #vases come in clusters of this size

ORTHOGONAL = ((-1, 0), (1, 0), (0, -1), (0, 1))
AROUND = ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1))

def new_seed():
    return random.randrange(2**32)

def find_start_tile(layout):
    """The floor cell right below the middle of the EEE entrance block (same rule as level_painter)."""
    for row in range(1, len(layout)):
        for col in range(1, len(layout[row]) - 1):
            if layout[row][col] == FLOOR and layout[row-1][col-1] == ENTRANCE and layout[row-1][col] == ENTRANCE and layout[row-1][col+1] == ENTRANCE:
                return row, col
    return None

def find_exit_tiles(layout):
    return [(row, col) for row, line in enumerate(layout) for col, cell in enumerate(line) if cell == EXIT]

def cell_at(layout, tile):
    row, col = tile
    if 0 <= row < len(layout) and 0 <= col < len(layout[row]):
        return layout[row][col]
    return WALL

def reachable_tiles(layout, start):
    """Every passable cell reachable from start (4-connected flood fill)."""
    reached = {start}
    frontier = [start]
    while frontier:
        row, col = frontier.pop()
        for d_row, d_col in ORTHOGONAL:
            tile = row + d_row, col + d_col
            if tile not in reached and cell_at(layout, tile) not in IMPASSABLE:
                reached.add(tile)
                frontier.append(tile)
    return reached

def distance_sq(a, b):
    return (a[0] - b[0])**2 + (a[1] - b[1])**2

def is_monster_tile(layout, tile, start, exits):
    if distance_sq(tile, start) < SAFE_RADIUS**2:
        return False
    if any(distance_sq(tile, exit_tile) < EXIT_RADIUS**2 for exit_tile in exits):
        return False
    return all(cell_at(layout, (tile[0] + d_row, tile[1] + d_col)) not in WALL_LIKE for d_row, d_col in ORTHOGONAL)

def is_wall_item_tile(layout, tile, blocked):
    """Against a wall, and not closing a 1-wide passage (blocked: tiles holding something solid)."""
    def is_blocked(d_row, d_col):
        neighbour = tile[0] + d_row, tile[1] + d_col
        return cell_at(layout, neighbour) in IMPASSABLE or neighbour in blocked

    if not any(cell_at(layout, (tile[0] + d_row, tile[1] + d_col)) == WALL for d_row, d_col in ORTHOGONAL):
        return False
    return not (is_blocked(-1, 0) and is_blocked(1, 0)) and not (is_blocked(0, -1) and is_blocked(0, 1))

def pick_weighted(weights, rng):
    roll = rng.random() * sum(weights.values())
    for name, weight in weights.items():
        roll -= weight
        if roll < 0:
            return name
    return name

def roll_count(count_range, rng):
    return rng.randint(count_range[0], count_range[1])

def plan_floor(layout, table, taken_tiles, rng, depth=None, arenas=None):
    """Place one floor's random monsters and items.

    table: one LEVEL_SPAWN_TABLE row: "monsters": (min, max), "monster_types": {name: weight}, "pack_size": (min, max),
    "items": {pickup name: (min, max)}, "wall_items": {name: (min, max)} (placed in clusters against walls).
    taken_tiles: tiles already holding something (fixed items, list monsters).
    depth: the floor number (1-based) for elite rolls; None = no elites.
    arenas: [(arena, room cells, gate cells)] (utilities/arenas.py): no monster in those rooms or on the gates, no item on
    the gates, and their waves come out of the floor's monster total
    (without their wave_mult).
    Returns {"monsters": [((row, col), name, facing, elite)], "items": [((row, col), name)], "anchors": [(row, col)],
    "packs": [[monster index]], "elites": int, "relaxed_anchors": int, "warnings": [str],
    "arena_waves": [[[(name, elite)] per wave] per arena]}. elite is an elites.Elite or None."""
    start = find_start_tile(layout)
    exits = find_exit_tiles(layout)
    taken = set(taken_tiles)
    free = sorted(tile for tile in reachable_tiles(layout, start)
                  if tile != start and tile not in taken and cell_at(layout, tile) in FLOOR_LIKE)
    arenas = arenas or []
    gate_tiles = {tile for _, _, gates in arenas for tile in gates}
    arena_tiles = gate_tiles.union(*(room for _, room, _ in arenas))
    item_free = [tile for tile in free if tile not in gate_tiles]
    free_set = set(item_free)
    occupied = set()
    result = {"monsters": [], "items": [], "anchors": [], "packs": [], "elites": 0, "relaxed_anchors": 0, "warnings": [],
              "arena_waves": []}

    ### Monsters, in packs ###
    monster_tiles = [tile for tile in free if tile not in arena_tiles and is_monster_tile(layout, tile, start, exits)]
    rng.shuffle(monster_tiles)
    anchors = result["anchors"]
    monster_total = roll_count(table["monsters"], rng)
    arena_sizes = [arena_rules.plan_wave_sizes(table, arena, rng) for arena, _, _ in arenas]
    arena_total = sum(arena_rules.budget_share(sizes, arena) for sizes, (arena, _, _) in zip(arena_sizes, arenas))
    if arena_total > monster_total:
        result["warnings"].append(f"the arenas hold {arena_total} monsters, more than the floor's {monster_total}")
    monster_total = max(0, monster_total - arena_total)
    placed = 0
    while placed < monster_total:
        anchor = None
        for step, spacing in enumerate(PACK_SPACING_STEPS):
            for tile in monster_tiles:
                if tile not in occupied and all(distance_sq(tile, other) >= spacing**2 for other in anchors):
                    anchor = tile
                    break
            if anchor:
                if step > 0:
                    result["relaxed_anchors"] += 1
                break
        if not anchor:
            result["warnings"].append(f"placed only {placed} of {monster_total} monsters")
            break

        anchors.append(anchor)
        pack_size = min(roll_count(table["pack_size"], rng), monster_total - placed)
        members = [anchor]
        nearby = [tile for tile in monster_tiles if tile not in occupied and tile != anchor
                  and abs(tile[0] - anchor[0]) <= PACK_RADIUS and abs(tile[1] - anchor[1]) <= PACK_RADIUS]
        members += nearby[:pack_size - 1]  #monster_tiles is shuffled, so this is a random pick
        pack = []
        for tile in members:
            occupied.add(tile)
            pack.append(len(result["monsters"]))
            result["monsters"].append((tile, pick_weighted(table["monster_types"], rng), rng.randrange(8), None))
        result["packs"].append(pack)
        placed += len(members)

    ### Pickups: about half near a pack ###
    item_tiles = list(item_free)
    rng.shuffle(item_tiles)
    pickups = [name for name, count_range in table["items"].items() for _ in range(roll_count(count_range, rng))]
    rng.shuffle(pickups)
    guarded = round(len(pickups) * GUARDED_SHARE)
    for index, name in enumerate(pickups):
        tile = None
        if index < guarded:
            tile = next((tile for tile in item_tiles if tile not in occupied and any(
                abs(tile[0] - anchor[0]) <= GUARD_RADIUS and abs(tile[1] - anchor[1]) <= GUARD_RADIUS for anchor in anchors)), None)
        if not tile:
            tile = next((tile for tile in item_tiles if tile not in occupied), None)
        if not tile:
            result["warnings"].append(f"no room for {name}")
            continue
        occupied.add(tile)
        result["items"].append((tile, name))

    ### Wall items (vases): clusters against walls ###
    solid = set(taken)  #vases placed so far count as solid, so a cluster can't close a 2-wide passage
    wall_items = set()

    def can_place_wall_item(tile):
        #the tile itself, and every wall item already beside it, must still leave its passages open
        if not is_wall_item_tile(layout, tile, solid):
            return False
        with_tile = solid | {tile}
        return all(is_wall_item_tile(layout, (tile[0] + d_row, tile[1] + d_col), with_tile - {(tile[0] + d_row, tile[1] + d_col)})
                   for d_row, d_col in ORTHOGONAL if (tile[0] + d_row, tile[1] + d_col) in wall_items)

    for name, count_range in table.get("wall_items", {}).items():
        count = roll_count(count_range, rng)
        placed = 0
        while placed < count:
            seed_tile = next((tile for tile in item_tiles if tile not in occupied and can_place_wall_item(tile)), None)
            if not seed_tile:
                result["warnings"].append(f"placed only {placed} of {count} {name}")
                break
            cluster = [seed_tile]
            cluster_size = min(roll_count(VASE_CLUSTER, rng), count - placed)
            while True:
                occupied.add(cluster[-1])
                solid.add(cluster[-1])
                wall_items.add(cluster[-1])
                result["items"].append((cluster[-1], name))
                placed += 1
                if len(cluster) >= cluster_size:
                    break
                options = sorted({(tile[0] + d_row, tile[1] + d_col) for tile in cluster for d_row, d_col in AROUND})
                options = [tile for tile in options if tile in free_set and tile not in occupied and can_place_wall_item(tile)]
                if not options:
                    break
                cluster.append(rng.choice(options))

    ### Elites: last, so every placement draw above is the same with or without them (seeds keep their layouts) ###
    if depth is not None:
        roll_floor_elites(result, depth, rng)

    ### Arena waves: types and elites, sharing the floor's champion cap ###
    champions = arena_rules.count_champions([(name, elite) for _, name, _, elite in result["monsters"]])
    for sizes in arena_sizes:
        waves = arena_rules.roll_waves(sizes, table, depth, rng, champions)
        champions += sum(arena_rules.count_champions(wave) for wave in waves)
        result["arena_waves"].append(waves)

    return result

def roll_floor_elites(result, depth, rng):
    """At most one elite per pack (a random member), elite_chance of the packs; at most floor_max_champions at
    T7+ (a further champion roll is lowered to T6)."""
    chance = elites.floor_elite_chance(depth)
    low, high = elites.floor_tier_range(depth)
    champions = 0
    for pack in result["packs"]:
        if rng.random() >= chance:
            continue
        index = rng.choice(pack)
        tile, name, facing, _ = result["monsters"][index]
        tier = rng.randint(low, high)
        if tier >= elites.CHAMPION_TIER:
            if champions >= elites.floor_max_champions(depth):
                tier = elites.CHAMPION_TIER - 1
            else:
                champions += 1
        result["monsters"][index] = (tile, name, facing, elites.roll_elite(tier, name, rng))
        result["elites"] += 1
