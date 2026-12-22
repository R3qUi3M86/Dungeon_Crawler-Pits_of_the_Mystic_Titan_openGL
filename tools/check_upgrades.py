#Headless check of the floor upgrade cards (utilities/upgrades.py) against the run-stat rules (utilities/run_stats.py),
#without opening the game window: every stack of every card changes its stat, caps and hard minimums hold, offers follow
#the rules over many seeds, every card name and value row fits its column on the upgrade screen. Prints the before -> after
#text of every card stack and how often each card is offered.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_upgrades.py [seeds per scenario, default 10000]
#Exits 1 on the first broken rule.
import os
import sys
import types
import random
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; constants use nothing from it

from utilities.constants import SWORD, EMERALD_CROSSBOW, NECROLIGHT
from utilities.run_stats import RunStats
from utilities import upgrades as up

#Snapshot of the base values: the game builds them in Hero.create_run_stats (entities/characters/player.py) from the
#constants there, entities/items/item.py (WEAPON_*_DICT) and entities/projectiles/projectile.py (BLACK_HOLE_*), which
#can't be imported without the window. Keep in sync when those change.
HERO_BASE = {"max_health": 25, "move_speed": 3.5, "melee_damage_bonus": 2, "ranged_damage_bonus": 1,
             "melee_reach": 1.0, "flask_heal": 0.25, "dash_cooldown": 1.0, "dash_duration": 0.18, "lunge_damage": 0,
             "charge_time": 0.6, "pierce_cost": 3, "pierce_damage_mult": 3,
             "black_hole_cost": 3, "black_hole_prefed": 1, "black_hole_duration": 4.0, "black_hole_radius": 550,
             "black_hole_bite": 0, "split_bolts": 0, "slam_blast": 0, "finisher_arc": 50, "finisher_reach": 1.15}
WEAPON_BASE = {SWORD: {"damage": 2, "attack_speed": 3, "cooldown": 0},
               EMERALD_CROSSBOW: {"damage": 2, "attack_speed": 6, "cooldown": 0.2},
               NECROLIGHT: {"damage": 7, "attack_speed": 6, "cooldown": 0.5}}
#The K debug test build (main.py TEST_BUILD): (stat or (weapon, stat), flat, percent)
TEST_BUILD = [("max_health", 20, 0), ("move_speed", 0, 0.4), ("melee_reach", 0, 0.5),
              ((EMERALD_CROSSBOW, "damage"), 0, 1.0), ((NECROLIGHT, "cooldown"), 0, -0.5),
              ((SWORD, "attack_speed"), 0, 0.3), ("dash_cooldown", 0, -0.6), ("charge_time", 0, -0.5),
              ("pierce_cost", -1, 0), ("black_hole_duration", 0, 0.5), ("black_hole_radius", 0, 0.3)]

LINEAR_STACKS = 20      #linear cards are stacked this far for the limit checks
EPSILON = 1e-9
MAX_MOVE_SPEED = 4.9    #Swift feet at cap: faster makes kiting trivial (research)
MAX_REACH = 1.45        #Long blade at cap: the reach check has no line of sight

def new_stats():
    return RunStats(HERO_BASE, WEAPON_BASE)

def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)

def stacks_for(card):
    return card.cap if card.cap is not None else LINEAR_STACKS

def check_minimums(stats, where):
    """The hard safety floors (run_stats.STAT_RULES / MIN_BASE_FRACTION) hold."""
    rules = [("dash_cooldown", stats.get("dash_cooldown"), 0.5),
             ("pierce_cost", stats.get("pierce_cost"), 2),
             ("black_hole_cost", stats.get("black_hole_cost"), 2),
             ("charge_time", stats.get("charge_time"), 0.3)]
    for weapon in (EMERALD_CROSSBOW, NECROLIGHT):
        rules.append((f"{weapon}.cooldown", stats.get_weapon(weapon, "cooldown"), WEAPON_BASE[weapon]["cooldown"] * 0.4))
    for name, value, minimum in rules:
        if value < minimum - EPSILON:
            fail(f"{where}: {name} = {value} below its minimum {minimum}")

#The upgrade screen (utilities/menu.py): card columns UPGRADE_COLUMN_GAP apart (UPGRADE_COLUMNS_X: the altar's bowls,
#images/menu/menu_images.py UPGRADE_BG_BOWL_DX = round(293 * UPGRADE_BG_ZOOM); keep in sync),
#names at size 44, value lines split in two rows at size 28 (upgrades.split_line). A name or row wider than the gap
#minus the margin could touch the neighbouring card's.
UPGRADE_COLUMN_GAP = 381
UPGRADE_COLUMN_MARGIN = 12
UPGRADE_NAME_SIZE = 44
UPGRADE_ROW_SIZE = 28
MAX_RUN_STACK = 8        #one card per floor exit (run_state.GENERATED_FLOORS = 5), with room to grow: deeper stacks only
                        #happen in the limit checks below
card_texts = []         #(title, lines) of every card stack up to MAX_RUN_STACK that check_cards describes

def check_card_widths():
    """Every card name and value row fits its column on the upgrade screen."""
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    import pygame
    from utilities.runic_glyphs import get_font
    pygame.font.init()
    texts = list(card_texts) + [up.describe(new_stats(), up.GOLD_PURSE, {}, floor) for floor in range(1, 7)]
    limit = UPGRADE_COLUMN_GAP - UPGRADE_COLUMN_MARGIN
    widest = 0
    for title, lines in texts:
        sized = [(title, UPGRADE_NAME_SIZE)] + [(row, UPGRADE_ROW_SIZE) for line in lines for row in up.split_line(line) if row]
        for text, size in sized:
            width = get_font(size).size(text)[0]
            widest = max(widest, width)
            if width > limit:
                fail(f"upgrade screen: '{text}' @{size} is {width} px wide, the columns allow {limit}")
    print(f"Upgrade screen: widest card name or row {widest} px (limit {limit})")

def check_cards():
    """Every stack of every card moves its stats the way its step says; caps keep the capped stats in range."""
    print("Card stacks (before -> after):")
    for card in up.CARD_LIST:
        if len(card.mods) > up.MAX_CARD_LINES:
            fail(f"{card.id}: {len(card.mods)} modifiers, the upgrade screen shows {up.MAX_CARD_LINES} lines")
        stats = new_stats()
        stacks = {}
        for stack in range(1, stacks_for(card) + 1):
            for mod in card.mods:
                if mod.step(stack) == 0:
                    continue  #a one-off part of the card (e.g. Rapid reload's pierce cost): nothing at this stack
                before = stats.preview(mod.stat, mod.weapon)
                after = stats.preview(mod.stat, mod.weapon, [(mod.step(stack), 0)])
                if (after - before) * mod.step(stack) <= 0:
                    fail(f"{card.id} stack {stack}: {mod.stat} {before} -> {after} (step {mod.step(stack)} rounded or clamped away)")
            title, lines = up.describe(stats, card.id, stacks)
            if stack <= MAX_RUN_STACK:
                card_texts.append((title, lines))
            if stack <= 3 or stack == stacks_for(card):
                print(f"  {title:<18} " + " | ".join(lines))
            stacks[card.id] = up.apply_card(stats, card.id, stacks)
        check_minimums(stats, f"{card.id} x{stacks[card.id]}")
    #all cards at once, at cap (linear ones LINEAR_STACKS deep)
    stats = new_stats()
    stacks = {}
    for card in up.CARD_LIST:
        for _ in range(stacks_for(card)):
            stacks[card.id] = up.apply_card(stats, card.id, stacks)
    check_minimums(stats, "every card at cap")
    if stats.get("move_speed") > MAX_MOVE_SPEED + EPSILON:
        fail(f"move speed {stats.get('move_speed')} above {MAX_MOVE_SPEED} at cap")
    if stats.get("melee_reach") > MAX_REACH + EPSILON:
        fail(f"melee reach {stats.get('melee_reach')} above {MAX_REACH} at cap")
    print(f"  every card at cap: move speed {stats.get('move_speed'):g}, reach {stats.get('melee_reach'):g}, "
          f"dash cooldown {stats.get('dash_cooldown'):g} s, charge {stats.get('charge_time'):g} s, "
          f"crossbow cooldown {stats.get_weapon(EMERALD_CROSSBOW, 'cooldown'):g} s, "
          f"necrolight cooldown {stats.get_weapon(NECROLIGHT, 'cooldown'):g} s")

def check_test_build():
    stats = new_stats()
    for stat, flat, percent in TEST_BUILD:
        if isinstance(stat, tuple):
            stats.add_modifier("debug:test-build", stat[1], weapon=stat[0], flat=flat, percent=percent)
        else:
            stats.add_modifier("debug:test-build", stat, flat=flat, percent=percent)
    check_minimums(stats, "K test build")
    print(f"  K test build: dash cooldown {stats.get('dash_cooldown'):g} s, pierce cost {stats.get('pierce_cost')}, "
          f"charge {stats.get('charge_time'):g} s")

def expected_purses(stacks, owned):
    eligible = [card for card in up.CARD_LIST if up.is_eligible(card, stacks, owned)]
    plain = sum(1 for card in eligible if card.kind != up.BEHAVIOUR)
    behaviour = min(sum(1 for card in eligible if card.kind == up.BEHAVIOUR), up.MAX_BEHAVIOUR_PER_OFFER)
    return max(0, up.OFFER_SIZE - plain - behaviour)

def check_offers(seeds):
    capped = {card.id: card.cap for card in up.CARD_LIST if card.cap is not None}
    stat_cards_capped = {card.id: card.cap for card in up.CARD_LIST if card.cap is not None and card.kind != up.BEHAVIOUR}
    everything = {SWORD, EMERALD_CROSSBOW, NECROLIGHT}
    scenarios = [("sword only", {}, {SWORD}),
                 ("sword + crossbow", {}, {SWORD, EMERALD_CROSSBOW}),
                 ("all weapons", {}, everything),
                 ("all weapons, some capped", {"long_dash": 2, "rapid_reload": 1, "deep_void": 2, "swift_feet": 3}, everything),
                 ("all weapons, every capped card at cap", capped, everything),
                 ("all weapons, only linear and behaviour cards left", stat_cards_capped, everything),
                 ("no weapon", {}, set()),
                 ("sword only, every capped card at cap", capped, {SWORD}),
                 ("no weapon, every capped card at cap", capped, set())]
    print("Offers (share of offers containing each card):")
    for name, stacks, owned in scenarios:
        purses = expected_purses(stacks, owned)
        counts = Counter()
        for seed in range(seeds):
            offer = up.roll_offer(random.Random(seed), stacks, owned)
            where = f"{name}, seed {seed}: {offer}"
            if len(offer) != up.OFFER_SIZE:
                fail(f"{where}: not {up.OFFER_SIZE} entries")
            cards = [entry for entry in offer if entry != up.GOLD_PURSE]
            if len(cards) != len(set(cards)):
                fail(f"{where}: a card appears twice")
            if offer.count(up.GOLD_PURSE) != purses:
                fail(f"{where}: {offer.count(up.GOLD_PURSE)} gold purses, expected {purses}")
            if sum(1 for entry in cards if up.CARDS[entry].kind == up.BEHAVIOUR) > up.MAX_BEHAVIOUR_PER_OFFER:
                fail(f"{where}: more than {up.MAX_BEHAVIOUR_PER_OFFER} behaviour card")
            for entry in cards:
                card = up.CARDS[entry]
                if card.needs is not None and card.needs not in owned:
                    fail(f"{where}: {entry} needs {card.needs}, not owned")
                if card.cap is not None and stacks.get(entry, 0) >= card.cap:
                    fail(f"{where}: {entry} is at its cap")
            counts.update(set(offer))
        share = ", ".join(f"{entry} {counts[entry] / seeds:.0%}" for entry in sorted(counts, key=lambda e: -counts[e]))
        print(f"  {name} ({purses} purse(s) per offer): {share}")

def check_floor_offers(seeds):
    """A floor exit's two offers: the sword first, then the other owned weapons (the sword when there are none); a
    limited offer only holds cards of its weapons or cards needing none."""
    everything = {SWORD, EMERALD_CROSSBOW, NECROLIGHT}
    expected = [({SWORD}, [{SWORD}, {SWORD}]),
                ({SWORD, EMERALD_CROSSBOW}, [{SWORD}, {EMERALD_CROSSBOW}]),
                (everything, [{SWORD}, {EMERALD_CROSSBOW, NECROLIGHT}])]
    for owned, offers in expected:
        if up.floor_offer_weapons(owned) != offers:
            fail(f"floor offers for {sorted(owned)}: {up.floor_offer_weapons(owned)}, expected {offers}")
    for owned, offers in expected:
        for weapons in offers:
            seen = Counter()
            for seed in range(seeds):
                offer = up.roll_offer(random.Random(seed), {}, owned, weapons)
                for entry in offer:
                    if entry == up.GOLD_PURSE:
                        fail(f"{up.weapons_label(weapons)} offer, owned {sorted(owned)}, seed {seed}: a gold purse with cards left")
                    needs = up.CARDS[entry].needs
                    if needs is not None and needs not in weapons:
                        fail(f"{up.weapons_label(weapons)} offer, seed {seed}: {entry} needs {needs}")
                    seen[needs] += 1
            if not any(needs in weapons for needs in seen):
                fail(f"{up.weapons_label(weapons)} offer never holds a card of its weapon")
        print(f"  owned {', '.join(up.WEAPON_LABELS[w] for w in up.WEAPON_LABELS if w in owned)}: "
              f"{' then '.join(up.weapons_label(weapons) for weapons in offers)}")

def check_behaviour_offers(seeds):
    """With behaviour cards eligible, offers still hold at most MAX_BEHAVIOUR_PER_OFFER of them, and do hold one often
    enough to be seen."""
    everything = {SWORD, EMERALD_CROSSBOW, NECROLIGHT}
    with_one = sum(1 for seed in range(seeds)
                   if any(entry != up.GOLD_PURSE and up.CARDS[entry].kind == up.BEHAVIOUR
                          for entry in up.roll_offer(random.Random(seed), {}, everything)))
    if with_one == 0:
        fail("no offer ever holds a behaviour card")
    print(f"  all weapons: {with_one / seeds:.0%} of offers hold a behaviour card")

def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 10000
    up.validate(new_stats())
    check_cards()
    check_card_widths()
    check_test_build()
    check_offers(seeds)
    check_behaviour_offers(seeds)
    print("Floor exit offers:")
    check_floor_offers(seeds)
    print(f"OK: {len(up.CARD_LIST)} cards, offers checked over {seeds} seeds per scenario")

if __name__ == "__main__":
    main()
