#Arena rooms: the room flood fill, data checks, the seal trigger, wave plans and wave spawn cells (S-06 arena-encounters).
#Pure logic: no window and no game state, so tools/check_arenas.py runs it headlessly and S-07 room pieces can reuse it.
#An arena is one LEVEL_ARENAS entry (entities/level/level.py): "name", "seed" (a room cell), "reward" (the cell the clear
#loot drops on), "gates" (straight runs of doorway cells), "waves", "wave_bonus" and optionally "wave_mult". Tiles are (row, col).
#All randomness comes from the rng passed in.
from utilities import spawn_planner  #circular (plan_floor calls this module): only used inside functions
from utilities import elites
from utilities.constants import GOLD_COINS, QUARTZ_FLASK, EMERALD_CROSSBOW, NECROLIGHT, EMERALD_CROSSBOW_BOLTS, NECRO_SMALL_AMMO

TRIGGER_GATE_DISTANCE = 2           #the arena seals when the hero is inside and at least this far from every gate cell
SPAWN_GATE_DISTANCE = 2             #no wave monster arrives closer than this to a gate cell
MIN_SPAWN_CELLS = 12                #validate: a room with fewer spawn cells is too small for an arena
WAVE_HERO_DISTANCE_STEPS = (5, 3, 2)  #minimum straight-line distance from the hero; relaxed when too few cells qualify
WAVE_MAX_OFFSET = (8, 14)           #rows, cols from the hero: inside the monster update margin (9, 15)

#Clear reward (reward_items)
ARENA_GOLD_BASE = 20
ARENA_GOLD_PER_DEPTH = 15           #floor 2: 50, floor 3: 65; the gold shop's prices are 40-70
ARENA_AMMO = {EMERALD_CROSSBOW: EMERALD_CROSSBOW_BOLTS, NECROLIGHT: NECRO_SMALL_AMMO}  #only for the weapons the hero owns

#Room
def gate_cells(arena):
    return {tile for gate in arena["gates"] for tile in gate}

def neighbours(tile):
    return [(tile[0] + d_row, tile[1] + d_col) for d_row, d_col in spawn_planner.ORTHOGONAL]

def room_cells(layout, arena):
    """Every floor cell reachable from the seed (4-connected) with the gates closed."""
    return flood_fill(layout, arena, lambda cell: cell in spawn_planner.FLOOR_LIKE)

def enclosed_cells(layout, arena):
    """Every cell inside the closed gates, liquid and pits included: a flying monster over a pool is in the arena too."""
    return flood_fill(layout, arena, lambda cell: cell not in spawn_planner.WALL_LIKE)

def flood_fill(layout, arena, is_open):
    gates = gate_cells(arena)
    room = {arena["seed"]}
    frontier = [arena["seed"]]
    while frontier:
        for tile in neighbours(frontier.pop()):
            if tile not in room and tile not in gates and is_open(spawn_planner.cell_at(layout, tile)):
                room.add(tile)
                frontier.append(tile)
    return room

def spawn_cells(layout, room, arena):
    """Room cells a wave monster may arrive on: off the walls and away from the gates."""
    return {tile for tile in room if gate_distance(tile, arena) >= SPAWN_GATE_DISTANCE
            and all(spawn_planner.cell_at(layout, other) not in spawn_planner.WALL_LIKE for other in neighbours(tile))}

def is_straight_run(gate):
    """Distinct neighbouring cells along one row or one column, in any order."""
    rows, cols = {row for row, _ in gate}, {col for _, col in gate}
    if len(set(gate)) != len(gate) or (len(rows) > 1 and len(cols) > 1):
        return False
    return max(rows) - min(rows) + max(cols) - min(cols) == len(gate) - 1

def validate(layout, arena, start_tile):
    """Problems with an arena's data, as texts (empty = fine)."""
    def is_floor(tile):
        return spawn_planner.cell_at(layout, tile) in spawn_planner.FLOOR_LIKE

    if not is_floor(arena["seed"]):
        return [f"seed {arena['seed']} is not floor"]
    problems = []
    room = room_cells(layout, arena)
    if arena["reward"] not in room:
        problems.append(f"reward cell {arena['reward']} is outside the room")
    row, col = arena["reward"]
    if (row, col - 1) not in room or (row, col + 1) not in room:
        problems.append(f"the loot ring around {arena['reward']} needs floor on both sides")
    for gate in arena["gates"]:
        if not gate or not all(is_floor(tile) for tile in gate) or not is_straight_run(gate):
            problems.append(f"gate {gate} is not a straight run of floor cells")
            continue
        #one cell is enough: across a diagonal corridor the far cells of a full-width gate only touch the gate itself
        if not any(other in room for tile in gate for other in neighbours(tile)):
            problems.append(f"gate {gate} does not touch the room")
    if start_tile in room:
        problems.append(f"the room leaks to the start tile {start_tile}")
    elif start_tile in enclosed_cells(layout, arena):
        problems.append(f"flying monsters can leave over liquid to the start tile {start_tile}")
    for tile in sorted(room):
        if any(spawn_planner.cell_at(layout, other) in (spawn_planner.ENTRANCE, spawn_planner.EXIT) for other in neighbours(tile)):
            problems.append(f"room cell {tile} touches the level entrance or exit")
    cell_count = len(spawn_cells(layout, room, arena))
    if cell_count < MIN_SPAWN_CELLS:
        problems.append(f"only {cell_count} spawn cells (minimum {MIN_SPAWN_CELLS})")
    return problems

#Trigger
def gate_distance(tile, arena):
    """Chebyshev distance to the nearest gate cell."""
    return min(max(abs(tile[0] - row), abs(tile[1] - col)) for row, col in gate_cells(arena))

def hero_triggers(tile, room, arena):
    return tile in room and gate_distance(tile, arena) >= TRIGGER_GATE_DISTANCE

#Waves
def plan_wave_sizes(table, arena, rng):
    """Members per wave: one pack-size roll + the arena's bonus, and one more member every wave, times wave_mult."""
    base = rng.randint(*table["pack_size"]) + arena["wave_bonus"]
    return [(base + wave) * wave_mult(arena) for wave in range(arena["waves"])]

def wave_mult(arena):
    return arena.get("wave_mult", 1)

def budget_share(sizes, arena):
    """The members taken out of the floor's monster total: what the waves would hold without wave_mult."""
    return sum(sizes) // wave_mult(arena)

def roll_waves(sizes, table, depth, rng, champions_used=0):
    """[[(name, elite or None)] per wave]: types by the floor's weights, at most one elite per wave with the floor's pack
    chance and tiers. champions_used: T7+ elites already on the floor (a champion over the cap is lowered to T6, as in
    spawn_planner.roll_floor_elites). depth None = no elites."""
    waves = []
    for size in sizes:
        wave = [(spawn_planner.pick_weighted(table["monster_types"], rng), None) for _ in range(size)]
        if depth is not None and wave and rng.random() < elites.floor_elite_chance(depth):
            index = rng.randrange(size)
            name = wave[index][0]
            tier = rng.randint(*elites.floor_tier_range(depth))
            if tier >= elites.CHAMPION_TIER:
                if champions_used >= elites.floor_max_champions(depth):
                    tier = elites.CHAMPION_TIER - 1
                else:
                    champions_used += 1
            wave[index] = (name, elites.roll_elite(tier, name, rng))
        waves.append(wave)
    return waves

def count_champions(members):
    """T7+ elites among (name, elite or None) pairs."""
    return sum(1 for _, elite in members if elite is not None and elite.tier >= elites.CHAMPION_TIER)

def pick_wave_tiles(cells, blocked, hero_tile, count, rng):
    """`count` arrival cells for one wave, grouped around an anchor on the far side of the room from the hero.
    cells: spawn_cells() of the room; blocked: occupied cells. Fewer cells come back only if the room has no more."""
    def hero_distance_sq(tile):
        return spawn_planner.distance_sq(tile, hero_tile)

    in_reach = [tile for tile in sorted(cells) if tile not in blocked
                and abs(tile[0] - hero_tile[0]) <= WAVE_MAX_OFFSET[0] and abs(tile[1] - hero_tile[1]) <= WAVE_MAX_OFFSET[1]]
    for distance in WAVE_HERO_DISTANCE_STEPS:
        candidates = [tile for tile in in_reach if hero_distance_sq(tile) >= distance**2]
        if len(candidates) >= count:
            break
    if not candidates or count <= 0:
        return []

    candidates.sort(key=hero_distance_sq, reverse=True)
    anchor = rng.choice(candidates[:(len(candidates) + 1) // 2])
    wanted = min(count, len(candidates)) - 1
    radius = spawn_planner.PACK_RADIUS
    while True:
        nearby = [tile for tile in candidates if tile != anchor
                  and abs(tile[0] - anchor[0]) <= radius and abs(tile[1] - anchor[1]) <= radius]
        if len(nearby) >= wanted:
            return [anchor] + rng.sample(nearby, wanted)
        radius += 1

#Reward
def reward_items(depth, owned_weapons):
    """[(item name, quantity or None = the item's own)] a cleared arena drops."""
    items = [(GOLD_COINS, ARENA_GOLD_BASE + ARENA_GOLD_PER_DEPTH * depth), (QUARTZ_FLASK, None)]
    return items + [(ammo, None) for weapon, ammo in ARENA_AMMO.items() if weapon in owned_weapons]

def shove_target(room, gates, blocked, tile):
    """The free room cell nearest to a gate cell, walking (breadth first, along the gate too); None if the room is full."""
    seen = {tile}
    frontier = [tile]
    while frontier:
        next_frontier = []
        for current in frontier:
            for other in neighbours(current):
                if other in seen or (other not in room and other not in gates):
                    continue
                if other in room and other not in blocked:
                    return other
                seen.add(other)
                next_frontier.append(other)
        frontier = next_frontier
    return None
