#Elite monsters: tiers T1-T9, affixes, presets and the seeded roll (S-05 elite-monsters).
#Pure logic: standard library only and plain-string names, so it imports without opening the game window
#(tools/check_elites.py runs it headlessly). Monster type names are the same strings as ETTIN / DARK_BISHOP in
#utilities/constants.py (not imported: constants opens the window).
#All randomness comes from the rng passed in: the same tier, type, rng state and forced choice give the same elite.

ETTIN = "ettin"
DARK_BISHOP = "dark bishop"
MONSTER_TYPES = (ETTIN, DARK_BISHOP)
MONSTER_TITLES = {ETTIN: "Ettin", DARK_BISHOP: "Dark Bishop"}

#Families: the primary affix's family picks the tint
MOBILITY = "mobility"
ASSAULT = "assault"
DEFENSE = "defense"
PACK = "pack"
DEATH = "death"
SIGNATURE = "signature"
FAMILY_TINT = {MOBILITY: (0.65, 0.35, 1.0),   #violet
               ASSAULT: (1.0, 0.25, 0.2),     #red
               DEFENSE: (0.3, 0.55, 1.0),     #blue
               PACK: (0.35, 1.0, 0.4),        #green
               DEATH: (1.0, 0.9, 0.3),        #sickly yellow
               SIGNATURE: (1.0, 0.75, 0.25)}  #gold

#Affix names
SWIFT = "swift"
ANCHORED = "anchored"
BLINKER = "blinker"
PHASING = "phasing"
BERSERKER = "berserker"
VOLLEY = "volley"
REPULSOR = "repulsor"
BULWARK = "bulwark"
WARDED = "warded"
THORNS = "thorns"
COMMANDER = "commander"
SUMMONER = "summoner"
VOLATILE = "volatile"
SPLINTER = "splinter"
UNDYING = "undying"
APPRENTICE = "lichs apprentice"
TIME_EATER = "time eater"

class Affix:
    def __init__(self, family, cost, max_rank, title, allowed_types=MONSTER_TYPES):
        self.family = family
        self.cost = cost            #points for rank 1; every further rank costs 1 more point
        self.max_rank = max_rank
        self.title = title          #shown in the elite's name (runic-safe: letters and spaces only)
        self.allowed_types = allowed_types

    @property
    def signature(self):
        return self.family == SIGNATURE

#Order matters only for display and the debug key's cycle
AFFIXES = {
    SWIFT: Affix(MOBILITY, 1, 3, "Swift"),
    ANCHORED: Affix(MOBILITY, 2, 1, "Anchored"),
    BLINKER: Affix(MOBILITY, 2, 3, "Blinking"),
    PHASING: Affix(MOBILITY, 2, 3, "Phasing"),
    BERSERKER: Affix(ASSAULT, 1, 1, "Berserk"),
    VOLLEY: Affix(ASSAULT, 1, 3, "Volleying"),
    REPULSOR: Affix(ASSAULT, 1, 3, "Repulsing"),
    BULWARK: Affix(DEFENSE, 3, 1, "Bulwark"),
    WARDED: Affix(DEFENSE, 2, 3, "Warded"),
    THORNS: Affix(DEFENSE, 1, 3, "Thorned"),
    COMMANDER: Affix(PACK, 2, 1, "Commanding"),
    SUMMONER: Affix(PACK, 2, 1, "Summoning"),
    VOLATILE: Affix(DEATH, 1, 3, "Volatile"),
    SPLINTER: Affix(DEATH, 1, 1, "Splintering"),
    UNDYING: Affix(DEATH, 3, 1, "Undying"),
    APPRENTICE: Affix(SIGNATURE, 3, 1, "Lichborn"),
    TIME_EATER: Affix(SIGNATURE, 3, 1, "Time Eating"),
}

#Pairs that never roll together (two on-death effects, no window to hit it, too long a fight, ...).
#Two signatures are already excluded by the one-signature rule.
EXCLUSIONS = {frozenset(pair) for pair in [(VOLATILE, SPLINTER), (PHASING, WARDED), (PHASING, BLINKER),
                                           (BULWARK, WARDED), (UNDYING, SUMMONER)]}

MAX_AFFIXES = 3
SIGNATURE_MIN_TIER = 7
MAX_TIER = 9
NUMERALS = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX"]

#tier -> (HP multiplier, damage multiplier, sprite scale)
TIER_STATS = {1: (1.4, 1.0, 1.15), 2: (1.6, 1.0, 1.15), 3: (1.8, 1.25, 1.15),
              4: (1.9, 1.25, 1.25), 5: (2.1, 1.25, 1.25), 6: (2.3, 1.5, 1.25),
              7: (2.5, 1.5, 1.5), 8: (2.7, 1.5, 1.5), 9: (3.0, 1.75, 1.5)}

#Named presets: (name, monster type, min tier, [(affix, rank)]). A preset costs the sum of its affixes' rank costs; it
#is eligible from max(min tier, its cost). Rolled PRESET_CHANCE of the time among the presets eligible for the type
#and tier; the debug key can always force one.
PRESETS = [("Brute", ETTIN, 1, [(SWIFT, 1)]),
           ("Ironhide", ETTIN, 2, [(ANCHORED, 1)]),
           ("Bulwark Guard", ETTIN, 3, [(BULWARK, 1)]),
           ("Powder Keg", ETTIN, 2, [(VOLATILE, 1), (SWIFT, 1)]),
           ("Raging Thorn", ETTIN, 2, [(BERSERKER, 1), (THORNS, 1)]),
           ("Juggernaut", ETTIN, 8, [(ANCHORED, 1), (BULWARK, 1), (UNDYING, 1)]),
           ("Warlord", ETTIN, 7, [(COMMANDER, 1), (SWIFT, 1), (APPRENTICE, 1)]),
           ("Zealot", DARK_BISHOP, 1, [(VOLLEY, 1)]),
           ("Blinker", DARK_BISHOP, 2, [(BLINKER, 1)]),
           ("Warder", DARK_BISHOP, 2, [(WARDED, 1)]),
           ("Conjurer", DARK_BISHOP, 4, [(SUMMONER, 1), (VOLLEY, 1)]),
           ("Archbishop", DARK_BISHOP, 7, [(WARDED, 1), (VOLLEY, 1), (TIME_EATER, 1)])]
PRESET_NAMES = [preset[0] for preset in PRESETS]
PRESET_CHANCE = 0.4

#Depth -> elites. Floors are 1-based (run_state.floor_index + 1). Spread over the five generated floors; the old levels
#share the curve.
CHAMPION_TIER = 7
FLOOR_TIER_RANGES = ((1, 2), (2, 3), (3, 5), (4, 7), (6, 9))  #floors 1-5; deeper floors use the last entry

def floor_max_champions(depth):
    """Champions (T7+) a floor may hold, its packs and arena waves together; a further one is lowered to T6."""
    return 3 if depth >= 5 else 1

def floor_elite_chance(depth):
    """Chance that a pack has one elite member: 15% on floor 1, +10% per floor, at most 50%."""
    return min(0.15 + 0.10 * (depth - 1), 0.5)

def floor_tier_range(depth):
    """(min, max) elite tier on a floor."""
    return FLOOR_TIER_RANGES[min(max(depth, 1), len(FLOOR_TIER_RANGES)) - 1]

def boss_summon_tier_range(phase):
    """(min, max) tier of an elite Iron Lich summon in boss phase 1, 2 or 3."""
    return {1: (1, 3), 2: (2, 4), 3: (3, 5)}[phase]

def preset_cost(affixes):
    return sum(rank_cost(name, rank) for name, rank in affixes)

def rank_cost(name, rank):
    return AFFIXES[name].cost + (rank - 1)

def is_compatible(name, chosen):
    """Can `name` join the affixes in `chosen` (names)? Exclusion pairs and the one-signature rule."""
    if name in chosen:
        return False
    if AFFIXES[name].signature and any(AFFIXES[other].signature for other in chosen):
        return False
    return all(frozenset((name, other)) not in EXCLUSIONS for other in chosen)


class Elite:
    def __init__(self, tier, affixes, preset_name=None):
        self.tier = tier
        self.affixes = dict(affixes)    #name -> rank, in pick order
        self.preset_name = preset_name

    def __repr__(self):
        return f"Elite(T{self.tier}, {self.affixes}, preset={self.preset_name})"

    def __eq__(self, other):
        return isinstance(other, Elite) and (self.tier, self.affixes, self.preset_name) == (other.tier, other.affixes, other.preset_name)

    @property
    def primary_affix(self):
        """The signature if there is one, else the most expensive affix (the first picked on a tie)."""
        for name in self.affixes:
            if AFFIXES[name].signature:
                return name
        return max(self.affixes, key=lambda name: AFFIXES[name].cost)

    @property
    def primary_family(self):
        return AFFIXES[self.primary_affix].family

    @property
    def tint(self):
        return FAMILY_TINT[self.primary_family]

    @property
    def hp_mult(self):
        return TIER_STATS[self.tier][0]

    @property
    def dmg_mult(self):
        return TIER_STATS[self.tier][1]

    @property
    def scale(self):
        return TIER_STATS[self.tier][2]

    @property
    def numeral(self):
        return NUMERALS[self.tier - 1]

    @property
    def spent(self):
        return sum(rank_cost(name, rank) for name, rank in self.affixes.items())

    def display_name(self, monster_type):
        if self.preset_name:
            return self.preset_name
        titles = [AFFIXES[name].title for name in self.affixes]
        return " ".join(titles + [MONSTER_TITLES.get(monster_type, monster_type.title())])

    def describe(self, monster_type):
        """Console text, e.g. 'T3 Swift Volatile Ettin (swift 2, volatile 1)'."""
        ranks = ", ".join(f"{name} {rank}" for name, rank in self.affixes.items())
        return f"T{self.tier} {self.display_name(monster_type)} ({ranks})"


def roll_elite(tier, monster_type, rng, forced=None):
    """An Elite of this tier for this monster type. Tier n gives n points:
    - a preset (PRESET_CHANCE, among those eligible for the type and tier), or up to 1/2/3 affixes at T1-3/T4-6/T7-9,
      each fitting the points left, the type, the exclusions and the one-signature rule (signatures only at T7+);
    - leftover points raise random ranks (+1 point per rank) up to each affix's max;
    - points still left (every rank maxed) buy one more affix past the tier's slots, up to MAX_AFFIXES.
    forced: an affix name (always included, even over budget) or a preset name (taken as is), for the debug key."""
    tier = max(1, min(MAX_TIER, tier))
    if forced in PRESET_NAMES:
        preset = next(preset for preset in PRESETS if preset[0] == forced)
        return spend_leftover(Elite(tier, preset[3], preset[0]), rng)
    if forced is None and PRESET_CHANCE > 0:
        eligible = [preset for preset in PRESETS
                    if preset[1] == monster_type and max(preset[2], preset_cost(preset[3])) <= tier]
        if eligible and rng.random() < PRESET_CHANCE:
            preset = rng.choice(eligible)
            return spend_leftover(Elite(tier, preset[3], preset[0]), rng)

    slots = 1 if tier <= 3 else 2 if tier <= 6 else MAX_AFFIXES
    chosen = {}
    budget = tier
    if forced is not None:
        chosen[forced] = 1
        budget -= AFFIXES[forced].cost
    while len(chosen) < slots and budget > 0:
        options = affix_options(tier, monster_type, chosen, budget)
        if not options:
            break
        chosen[rng.choice(options)] = 1
        budget -= AFFIXES[list(chosen)[-1]].cost
    if not chosen:  #only possible if every affix costs more than the tier: fall back to the cheapest allowed
        cheapest = min((name for name, affix in AFFIXES.items() if monster_type in affix.allowed_types and not affix.signature),
                       key=lambda name: AFFIXES[name].cost)
        chosen[cheapest] = 1
    elite = spend_leftover(Elite(tier, chosen), rng)
    while len(elite.affixes) < MAX_AFFIXES and elite.spent < tier:
        options = affix_options(tier, monster_type, elite.affixes, tier - elite.spent)
        if not options:
            break
        elite.affixes[rng.choice(options)] = 1
        elite = spend_leftover(elite, rng)
    return elite

def affix_options(tier, monster_type, chosen, budget):
    """Affixes that fit the points left, the type, the exclusions and the one-signature rule (signatures only at T7+)."""
    return [name for name, affix in AFFIXES.items()
            if monster_type in affix.allowed_types and affix.cost <= budget and is_compatible(name, chosen)
            and (not affix.signature or tier >= SIGNATURE_MIN_TIER)]

def spend_leftover(elite, rng):
    """Raise random ranks with the points the affixes didn't use."""
    budget = elite.tier - elite.spent
    while budget > 0:
        raisable = [name for name, rank in elite.affixes.items() if rank < AFFIXES[name].max_rank]
        if not raisable:
            break
        name = rng.choice(raisable)
        elite.affixes[name] += 1
        budget -= 1
    return elite

def debug_choices():
    """The debug key's forced-choice cycle: random, every affix, every preset."""
    return [None] + list(AFFIXES) + PRESET_NAMES
