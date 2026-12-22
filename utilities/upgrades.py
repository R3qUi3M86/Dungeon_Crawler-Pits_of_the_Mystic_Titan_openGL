#Floor upgrade cards (floor-upgrade-choice): when the hero leaves a floor alive they pick 1 of 3 cards. Every card is a
#set of run-stat modifiers (utilities/run_stats.py) with a fixed step per stack and a cap, sized from the balance
#research (context/changes/floor-upgrade-choice/research.md): one stack is worth about +25-33% of what it improves.
#Capped cards cover timers, costs, mobility and reach (they turn degenerate when stacked); only damage and health cards
#are linear (uncapped), for monster depth scaling to answer later. An offer slot no card can fill becomes a gold purse.
#Pure logic: imports only the weapon names, so tools/check_upgrades.py can check it without opening the window.
from utilities.constants import SWORD, EMERALD_CROSSBOW, NECROLIGHT

STAT = "stat"
BEHAVIOUR = "behaviour"
GOLD_PURSE = "gold_purse"
OFFER_SIZE = 3
MAX_CARD_LINES = 3            #value lines the upgrade screen shows per card (utilities/menu.py): one per modifier
MAX_BEHAVIOUR_PER_OFFER = 1
SOURCE_PREFIX = "upgrade:"
GOLD_PURSE_BASE = 50          #gold purse: GOLD_PURSE_BASE + GOLD_PURSE_PER_FLOOR x the floor number just cleared
GOLD_PURSE_PER_FLOOR = 100    #(150 / 250 / 350 after floors 1-3, vs ~130 / 400 / 250 gold from a floor's vases)
LUNGE_BASE_BONUS = 2          #the dash attack's own damage bonus (DASH_ATTACK in entities/characters/player.py)
ARROW = "to"                  #before ARROW after: the runic menu font (fonts/ComicRunes.ttf) has letters, digits,
                              #space . , ! ? only (no - > % + : / ( )), so the card text uses words and "x" multipliers

class Mod:
    def __init__(self, stat, steps, label, weapon=None, unit="", show=None):
        """One modifier of a card. steps: flat value per stack (stack 1, 2, ...; the last repeats for linear cards).
        label/unit: the card text. show(stats, value) -> the number displayed (default: the stat itself), e.g. a
        bonus shown as the hit it gives."""
        self.stat = stat
        self.steps = steps
        self.label = label
        self.weapon = weapon
        self.unit = unit
        self.show = show

    def step(self, stack):
        return self.steps[min(stack, len(self.steps)) - 1]

class Card:
    def __init__(self, card_id, name, mods, needs=None, cap=None, weight=8, kind=STAT):
        """needs: the weapon that must be owned (None = always offered). cap: max stacks (None = linear)."""
        self.id = card_id
        self.name = name
        self.mods = mods
        self.needs = needs
        self.cap = cap
        self.weight = weight
        self.kind = kind

#Displayed values
def multiple_of_base(stat, weapon=None):
    """Show a stat as a multiple of its base (1x = no upgrade), for numbers with no meaning of their own."""
    def show(stats, value):
        base = stats.weapon_base[weapon][stat] if weapon is not None else stats.hero_base[stat]
        return value / base
    return show

def sword_hit(stats, bonus):
    return stats.get_weapon(SWORD, "damage") + bonus

def lunge_hit(stats, bonus):
    """The dash attack's hit: sword damage + melee bonus + its own bonus (LUNGE_BASE_BONUS) + the card."""
    return stats.get_weapon(SWORD, "damage") + stats.get("melee_damage_bonus") + LUNGE_BASE_BONUS + bonus

def full_arc(stats, margin):
    """The finisher arc as the whole sweep (the stat is degrees either side of the aim): 360 = a full circle."""
    return 2 * margin

def flask_hp(stats, heal):
    return int(stats.get("max_health") * heal)  #floored, as the flask does (entity_manager.apply_consumable_effect)

def bolt_damage(stats, damage):
    return damage + stats.get("ranged_damage_bonus")

def pierce_damage(stats, mult):
    return (stats.get_weapon(EMERALD_CROSSBOW, "damage") + stats.get("ranged_damage_bonus")) * mult

def necro_damage(stats, damage):
    return damage + stats.get("ranged_damage_bonus")

def hole_opening_damage(stats, prefed):
    return necro_damage(stats, stats.get_weapon(NECROLIGHT, "damage")) * prefed

#The card list. Weights: linear stat 10, capped stat 8, minor 6, behaviour 6
CARD_LIST = [
    #Hero (always offered)
    Card("vitality", "Vitality", [Mod("max_health", [8], "Max health")], cap=None, weight=10),
    #Swift feet carries the dash cooldown too (the old Fleet dash card): one mobility card instead of two weak ones
    Card("swift_feet", "Swift feet", [Mod("move_speed", [0.35], "Move speed"),
                                      Mod("dash_cooldown", [-0.15], "Dash cooldown", unit=" s")], cap=3, weight=8),
    Card("deep_flask", "Deep flask", [Mod("flask_heal", [0.20], "Flask heals", unit=" HP", show=flask_hp)], cap=2, weight=6),
    #Sword
    Card("keen_edge", "Keen edge", [Mod("melee_damage_bonus", [3], "Sword hits", show=sword_hit)], needs=SWORD, cap=None, weight=10),
    Card("flurry", "Flurry", [Mod("attack_speed", [0.75], "Swing speed", weapon=SWORD, unit="x",
                                  show=multiple_of_base("attack_speed", SWORD))], needs=SWORD, cap=3, weight=8),
    #Long blade carries the old Wide finisher: every stack reaches further and widens the finisher, a full circle at III
    Card("long_blade", "Long blade", [Mod("melee_reach", [0.15], "Sword reach", unit="x", show=multiple_of_base("melee_reach")),
                                      Mod("finisher_arc", [40, 45, 45], "Finisher arc", unit=" deg", show=full_arc),
                                      Mod("finisher_reach", [0.2, 0, 0], "Finisher reach", unit="x")],
         needs=SWORD, cap=3, weight=8),
    #Long dash also hardens the attack out of a dash (the lunge), so the dash build has a damage payoff
    Card("long_dash", "Long dash", [Mod("dash_duration", [0.04], "Dash time", unit=" s"),
                                    Mod("lunge_damage", [3], "Lunge hits", show=lunge_hit)], needs=SWORD, cap=3, weight=8),
    #Crossbow
    Card("heavy_bolts", "Heavy bolts", [Mod("damage", [2], "Bolt damage", weapon=EMERALD_CROSSBOW, show=bolt_damage)],
         needs=EMERALD_CROSSBOW, cap=None, weight=10),
    #Rapid reload carries the old Thrift quiver (a cheaper piercing shot on the first stack): fire rate alone adds no
    #damage on a weapon that runs on ammo
    Card("rapid_reload", "Rapid reload", [Mod("cooldown", [-0.04], "Reload", weapon=EMERALD_CROSSBOW, unit=" s"),
                                          Mod("attack_speed", [1.5], "Draw speed", weapon=EMERALD_CROSSBOW, unit="x",
                                              show=multiple_of_base("attack_speed", EMERALD_CROSSBOW)),
                                          Mod("pierce_cost", [-1, 0, 0], "Pierce cost", unit=" bolts")],
         needs=EMERALD_CROSSBOW, cap=3, weight=8),
    #the piercing-shot card, carrying the old Splitting bolt: harder, quicker, and it throws side bolts from every monster
    #it passes through (Heavy bolts also raises the piercing shot through its multiplier)
    Card("impaler", "Impaler", [Mod("pierce_damage_mult", [1], "Pierce damage", show=pierce_damage),
                                Mod("charge_time", [-0.1], "Charge time", unit=" s"),
                                Mod("split_bolts", [2], "Side bolts per hit")],
         needs=EMERALD_CROSSBOW, cap=3, weight=8),
    #Necrolight (the strongest weapon: its fire-rate card stops at 2; Grave power stays +2, the splash adds to it)
    Card("grave_power", "Grave power", [Mod("damage", [2], "Ball damage", weapon=NECROLIGHT, show=necro_damage)],
         needs=NECROLIGHT, cap=None, weight=10),
    #Necro haste carries a cheaper black hole on the first stack: fire rate alone adds no damage on a weapon with ammo
    Card("necro_haste", "Necro haste", [Mod("cooldown", [-0.1], "Reload", weapon=NECROLIGHT, unit=" s"),
                                        Mod("attack_speed", [1.5], "Cast speed", weapon=NECROLIGHT, unit="x",
                                            show=multiple_of_base("attack_speed", NECROLIGHT)),
                                        Mod("black_hole_cost", [-1, 0], "Black hole cost", unit=" ammo")],
         needs=NECROLIGHT, cap=2, weight=8),
    #Deep void carries the old Black hole bites: the hole opens with more balls and its core bites for every ball it
    #holds (1 opening ball + Deep void, up to 6 with the fed ones), every 0.5 s of the 4 s hold
    Card("deep_void", "Deep void", [Mod("black_hole_prefed", [1, 1, 0], "Hole opens with", unit=" dmg", show=hole_opening_damage),
                                    Mod("black_hole_bite", [1, 0.5, 0.5], "Bite per ball each 0.5 s", unit=" dmg")],
         needs=NECROLIGHT, cap=3, weight=8),
    #Behaviour cards: they add a mechanic (neutral run stats at base), at most one per offer
    Card("slam_blast", "Slam blast", [Mod("slam_blast", [4], "Slam blast", unit=" dmg")],
         cap=3, weight=6, kind=BEHAVIOUR),
]
CARDS = {card.id: card for card in CARD_LIST}

#Offers
def is_eligible(card, stacks, owned_weapons):
    if card.needs is not None and card.needs not in owned_weapons:
        return False
    return card.cap is None or stacks.get(card.id, 0) < card.cap

def roll_offer(rng, stacks, owned_weapons, weapons=None):
    """OFFER_SIZE entries: different cards drawn by weight from the eligible ones (weapon owned, not at its cap), at
    most MAX_BEHAVIOUR_PER_OFFER behaviour cards; a slot no card can fill is a GOLD_PURSE. rng: a random.Random.
    weapons: a set to limit the weapon cards to (cards needing no weapon stay in); None = every owned weapon."""
    eligible = [card for card in CARD_LIST if is_eligible(card, stacks, owned_weapons)
                and (weapons is None or card.needs is None or card.needs in weapons)]
    offer = []
    behaviours = 0
    for _ in range(OFFER_SIZE):
        pool = [card for card in eligible if card.id not in offer
                and (card.kind != BEHAVIOUR or behaviours < MAX_BEHAVIOUR_PER_OFFER)]
        if not pool:
            offer.append(GOLD_PURSE)
            continue
        card = rng.choices(pool, weights=[card.weight for card in pool])[0]
        offer.append(card.id)
        if card.kind == BEHAVIOUR:
            behaviours += 1
    return offer

#A floor exit gives two picks: a sword offer, then one for the other weapons owned (their cards mixed), or the sword
#again while the hero has no other weapon. Hero cards (no weapon needed) can show in both.
WEAPON_LABELS = {SWORD: "Sword", EMERALD_CROSSBOW: "Crossbow", NECROLIGHT: "Necrolight"}

def floor_offer_weapons(owned_weapons):
    others = {weapon for weapon in owned_weapons if weapon != SWORD}
    return [{SWORD}, others or {SWORD}]

def weapons_label(weapons):
    return " and ".join(WEAPON_LABELS[weapon] for weapon in WEAPON_LABELS if weapon in weapons)

#Picking
def apply_card(stats, card_id, stacks):
    """Add the card's next stack to the run stats (one source per stack, so it stays listable and removable) and
    return the new stack count; the caller stores it (hero.upgrade_stacks)."""
    card = CARDS[card_id]
    stack = stacks.get(card_id, 0) + 1
    source = f"{SOURCE_PREFIX}{card_id}#{stack}"
    for mod in card.mods:
        stats.add_modifier(source, mod.stat, weapon=mod.weapon, flat=mod.step(stack))
    return stack

def gold_purse_amount(floor_number):
    """Gold for the purse after clearing floor `floor_number` (1-based; the test map counts as 0)."""
    return GOLD_PURSE_BASE + GOLD_PURSE_PER_FLOOR * max(floor_number, 0)

#Card text
def format_number(value):
    return f"{round(value, 2):g}"

def roman(number):
    numerals = [(10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]
    text = ""
    for value, numeral in numerals:
        while number >= value:
            text += numeral
            number -= value
    return text

def preview_mod(stats, mod, stack):
    """(before, after) as displayed, for the card's stack `stack` (the one a pick would add)."""
    before = stats.preview(mod.stat, mod.weapon)
    after = stats.preview(mod.stat, mod.weapon, [(mod.step(stack), 0)])
    if mod.show is not None:
        before, after = mod.show(stats, before), mod.show(stats, after)
    return before, after

def describe(stats, card_id, stacks, floor_number=0):
    """(title, lines) for a card in an offer: the title carries the numeral of the stack a pick would give
    ('Keen edge II'), each line one modifier as 'label  before to after'. The gold purse shows its amount."""
    if card_id == GOLD_PURSE:
        return "Gold purse", [f"{gold_purse_amount(floor_number)} gold"]
    card = CARDS[card_id]
    stack = stacks.get(card_id, 0) + 1
    lines = []
    for mod in card.mods:
        if mod.step(stack) == 0:
            continue  #nothing changes at this stack (e.g. Rapid reload's pierce cost after stack I)
        before, after = preview_mod(stats, mod, stack)
        lines.append(f"{mod.label}  {format_number(before)}{mod.unit} {ARROW} {format_number(after)}{mod.unit}")
    return f"{card.name} {roman(stack)}", lines

def split_line(line):
    """A describe() line as the upgrade screen shows it, in two rows: (label, 'before to after'). A line without the
    double-space separator (the gold purse) is one row: (line, '')."""
    label, _, change = line.partition("  ")
    return label, change

#Checks
def validate(stats):
    """Raise ValueError if a card names a weapon or stat the run stats don't have (called when the hero's stats are
    built, so a typo fails at launch instead of on the first pick)."""
    for card in CARD_LIST:
        if card.needs is not None and card.needs not in stats.weapon_base:
            raise ValueError(f"upgrade card {card.id}: unknown weapon {card.needs}")
        for mod in card.mods:
            if mod.weapon is None:
                known = mod.stat in stats.hero_base
            else:
                known = mod.stat in stats.weapon_base.get(mod.weapon, {})
            if not known:
                target = f"{mod.weapon}.{mod.stat}" if mod.weapon else mod.stat
                raise ValueError(f"upgrade card {card.id}: unknown stat {target}")
