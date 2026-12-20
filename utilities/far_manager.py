#Monsters away from the hero (update-window-rework, rules in utilities/far_rules.py): who is near and who is far, which
#far monsters chase, their steps one cell at a time, and the timers that keep running off-screen.
#Each frame, before the monsters update (main.main_game_loop):
#  near           Monster.update in full (entity_manager.update_all_objects)
#  far and busy   Monster.update in full, starting nothing new (Monster.is_busy, Monster.update_decisions)
#  far, not busy  Monster.recover_far only; the chosen chasers also step here
from utilities import entity_manager
from utilities import level_painter
from utilities import arena_manager
from utilities import far_rules
from utilities import util
from utilities import t_ctrl
from utilities.constants import *

fields = {}                #id(matrix) -> (matrix, {cell: steps}) for the walkers' and the flyers' matrix
field_hero_cell = None     #the hero's cell the fields were built for
field_standing = frozenset()  #the standing monsters' cells they were built around
field_age = 0.0            #s since the last build
fields_out_of_date = True  #arena gates opened or closed: rebuild at once
chasers = []               #the far monsters stepping towards the hero (at most far_rules.MAX_FAR_CHASERS)

def reset():
    """A new floor or run (entity_manager.clear_all_lists)."""
    global field_hero_cell, field_standing, field_age, fields_out_of_date
    fields.clear()
    chasers.clear()
    field_hero_cell = None
    field_standing = frozenset()
    field_age = 0.0
    fields_out_of_date = True

def mark_fields_out_of_date():
    """Arena gates changed the pathfinding matrices (arena_manager.update_monster_grids)."""
    global fields_out_of_date
    fields_out_of_date = True

def update():
    """Skipped (main) while the hero is dead, after a win, in the boss cutscene and on the way to the next floor."""
    seconds = SECONDS_PER_FRAME * t_ctrl.dt
    hero_cell = tuple(entity_manager.hero.tile_index)
    update_near_and_far(hero_cell)

    candidates = []
    standing = set()  #far monsters that won't move: the fields go around them
    for monster in list(entity_manager.all_monsters):
        if not monster.is_far or not monster.is_living:
            monster.far_settled = False
            continue
        if monster.is_busy():
            monster.far_settled = False
            standing.add(tuple(monster.tile_index))
            continue
        if not monster.far_settled:
            monster.leave_near()  #once, not every frame: it puts the weapon on cooldown
        monster.recover_far(seconds)
        if monster.far_rest_timer > 0:
            monster.far_rest_timer -= seconds  #gave its chaser slot up (wait): it stands, the fields go around it
        if monster.monster_ai.is_waking_up:
            monster.monster_ai.increment_waking_up_timer()  #it finishes waking off-screen, then it may chase
            standing.add(tuple(monster.tile_index))
        elif is_candidate(monster):
            candidates.append(monster)
        else:
            standing.add(tuple(monster.tile_index))

    update_fields(hero_cell, candidates, frozenset(standing), seconds)
    pick(candidates)
    if arena_manager.sealed_arena is None and not entity_manager.hero.is_cloaked():
        for monster in list(chasers):
            step(monster, seconds)

def update_near_and_far(hero_cell):
    for monster in list(entity_manager.all_monsters):
        near = far_rules.is_near(monster.tile_index, hero_cell, not monster.is_far)
        if near and monster.is_far:
            monster.is_far = False
            if monster.is_living:
                monster.arrive_near(next_cell_towards_hero(monster))
        elif not near and not monster.is_far:
            monster.is_far = True  #leave_near runs in update once it isn't busy

def is_candidate(monster):
    """Awake, not searching or fleeing, not resting after giving its slot up; a route to the hero is checked when the
    chasers are picked."""
    ai = monster.monster_ai
    return not ai.is_idle and not ai.is_searching and monster.flee_timer <= 0 and monster.far_rest_timer <= 0

def update_fields(hero_cell, candidates, standing, seconds):
    """Build a matrix's field only while it has a candidate; rebuild when the hero changed cell or a standing monster
    came or went (at most every FIELD_REBUILD_SECONDS), and at once when arena gates changed."""
    global field_hero_cell, field_standing, field_age, fields_out_of_date
    field_age += seconds
    needed = {id(monster.monster_ai.pathfinder.matrix): monster.monster_ai.pathfinder.matrix for monster in candidates}
    for key in [key for key in fields if key not in needed]:
        del fields[key]
    moved = (hero_cell != field_hero_cell or standing != field_standing) and field_age >= far_rules.FIELD_REBUILD_SECONDS
    missing = any(key not in fields for key in needed)
    if not (moved or missing or fields_out_of_date):
        return
    if moved or fields_out_of_date or hero_cell != field_hero_cell or standing != field_standing:
        fields.clear()  #all of them: the build below records this hero cell and standing set for every field
    for key, matrix in needed.items():
        if key not in fields:
            fields[key] = (matrix, far_rules.distance_field(matrix, hero_cell, standing))
    field_hero_cell = hero_cell
    field_standing = standing
    field_age = 0.0
    fields_out_of_date = False

def field_of(monster):
    entry = fields.get(id(monster.monster_ai.pathfinder.matrix))
    return entry[1] if entry else None

def pick(candidates):
    """The MAX_FAR_CHASERS candidates with the shortest walk (far_rules.pick_chasers keeps ties stable); every frame, so a
    slot freed by an arrival or a death is filled at once."""
    entries = []
    for monster in candidates:
        field = field_of(monster)
        distance = field.get(tuple(monster.tile_index)) if field else None
        if distance is not None:
            entries.append((monster, distance, monster in chasers, monster.id))
    picked = far_rules.pick_chasers(entries)
    for monster in chasers:
        if monster not in picked:
            monster.far_step_timer = 0
            monster.far_wait_timer = 0
            monster.far_next_cell = None
    chasers[:] = picked
    for monster in entity_manager.all_monsters:
        monster.is_far_chasing = monster in chasers

def cell_is_free(cell, monster):
    """No other living monster stands on it, nor a solid item that isn't solid decor (a vase: the pathfinding matrix
    already blocks the decor)."""
    for entity in entity_manager.all_entity_matrix[cell[0]][cell[1]]:
        if entity is monster:
            continue
        if entity.TYPE == MONSTER and entity.is_living:
            return False
        if entity.TYPE == ITEM and entity.can_collide and not entity.is_pickable:
            return False
    return True

def step(monster, seconds):
    """Walk the monster one cell at a time at its own speed: it lands on the next cell's centre when the step's time is
    up. A cell taken meanwhile picks the next cell again (or waits)."""
    field = field_of(monster)
    if not field:
        return
    cell = tuple(monster.tile_index)
    is_free = lambda target: cell_is_free(target, monster)
    planned = monster.far_next_cell
    if planned is None or planned not in field or abs(planned[0] - cell[0]) + abs(planned[1] - cell[1]) != 1:
        #none yet, its cell now has a monster standing on it, or the monster was moved (an arena gate): choose again
        monster.far_next_cell = far_rules.next_cell(field, cell, monster.far_previous_cell, is_free)
        monster.far_step_timer = 0
        if monster.far_next_cell is None:
            wait(monster, seconds)  #every way on is taken
            return
    monster.far_step_timer += seconds
    if monster.far_step_timer < far_rules.step_seconds(monster.speed, cell, monster.far_next_cell):
        return
    target = monster.far_next_cell
    if not is_free(target):
        monster.far_next_cell = None  #taken meanwhile: choose again next frame
        return
    monster.far_previous_cell = cell
    monster.far_next_cell = None
    monster.far_step_timer = 0
    monster.far_wait_timer = 0
    monster.step_to_cell(target)

def wait(monster, seconds):
    """No free way on. After CHASER_WAIT_SECONDS the chaser gives its slot up (the next pick fills it) and rests for
    CHASER_REST_SECONDS, standing: a blocker the field doesn't go around can't hold a slot for good."""
    monster.far_wait_timer += seconds
    if monster.far_wait_timer >= far_rules.CHASER_WAIT_SECONDS:
        monster.far_wait_timer = 0
        monster.far_rest_timer = far_rules.CHASER_REST_SECONDS

def next_cell_towards_hero(monster):
    """For a monster arriving near: the cell it should face (None without a field)."""
    field = field_of(monster)
    if not field:
        return None
    return far_rules.next_cell(field, tuple(monster.tile_index), None, lambda target: cell_is_free(target, monster))

#Debug minimap
def chaser_count():
    return len(chasers)
