#Headless check of the elite rolls (utilities/elites.py) over many seeds, without opening the game window: budgets,
#affix counts, signature gating, exclusions, type restrictions, ranks, forced choices, presets, the depth curve and
#runic-safe names. Prints how often each affix rolls per tier.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_elites.py [seeds per tier and type, default 2000]
#Exits 1 on the first broken rule.
import os
import sys
import random
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utilities import elites as el

PRESET_TOLERANCE = 0.05  #presets must roll at PRESET_CHANCE +- this among rolls with an eligible preset
RUNIC_SAFE = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,!?")  #the runic font's glyphs

def fail(message):
    print("FAIL", message)
    sys.exit(1)

def check_elite(elite, tier, monster_type, forced=None, context=""):
    names = list(elite.affixes)
    if elite.tier != tier:
        fail(f"{context}: tier {elite.tier} != {tier}")
    if not 1 <= len(names) <= el.MAX_AFFIXES:
        fail(f"{context}: {len(names)} affixes")
    if forced is None and elite.spent > tier:  #a forced (debug) affix or preset may go over budget
        fail(f"{context}: spent {elite.spent} > tier {tier} ({elite})")
    signatures = [name for name in names if el.AFFIXES[name].signature]
    if len(signatures) > 1:
        fail(f"{context}: two signatures ({elite})")
    if signatures and tier < el.SIGNATURE_MIN_TIER and forced is None:
        fail(f"{context}: signature below T{el.SIGNATURE_MIN_TIER} ({elite})")
    for index, name in enumerate(names):
        if monster_type not in el.AFFIXES[name].allowed_types:
            fail(f"{context}: {name} not allowed on {monster_type}")
        if not 1 <= elite.affixes[name] <= el.AFFIXES[name].max_rank:
            fail(f"{context}: {name} rank {elite.affixes[name]}")
        for other in names[index + 1:]:
            if frozenset((name, other)) in el.EXCLUSIONS:
                fail(f"{context}: excluded pair {name} + {other}")
    if forced in el.AFFIXES and forced not in names:
        fail(f"{context}: forced {forced} missing ({elite})")
    if forced in el.PRESET_NAMES and elite.preset_name != forced:
        fail(f"{context}: forced preset {forced} not taken ({elite})")
    for text in (elite.display_name(monster_type), elite.numeral):
        if not set(text) <= RUNIC_SAFE:
            fail(f"{context}: name {text!r} is not runic-safe")
    if elite.primary_family not in el.FAMILY_TINT:
        fail(f"{context}: no tint for {elite.primary_family}")

def main():
    seeds = int(sys.argv[1]) if len(sys.argv) > 1 else 2000

    ### Data ###
    for name, affix in el.AFFIXES.items():
        if affix.family not in el.FAMILY_TINT or affix.cost < 1 or affix.max_rank < 1:
            fail(f"affix {name}: bad data")
        if not set(affix.title) <= RUNIC_SAFE:
            fail(f"affix {name}: title {affix.title!r} is not runic-safe")
    for pair in el.EXCLUSIONS:
        if not pair <= set(el.AFFIXES):
            fail(f"exclusion {set(pair)} names an unknown affix")
    for name, monster_type, min_tier, affixes in el.PRESETS:
        names = [affix for affix, _ in affixes]
        cost = el.preset_cost(affixes)
        if monster_type not in el.MONSTER_TYPES or not 1 <= min_tier <= el.MAX_TIER:
            fail(f"preset {name}: bad type or tier")
        if cost > max(min_tier, 1) or cost > el.MAX_TIER:
            fail(f"preset {name}: costs {cost}, more than its min tier T{min_tier}")
        if len(names) > el.MAX_AFFIXES or any(not el.is_compatible(affix, names[:index]) for index, affix in enumerate(names)):
            fail(f"preset {name}: too many affixes or an excluded pair")
        if any(el.AFFIXES[affix].signature for affix in names) and min_tier < el.SIGNATURE_MIN_TIER:
            fail(f"preset {name}: signature below T{el.SIGNATURE_MIN_TIER}")
        if not set(name) <= RUNIC_SAFE:
            fail(f"preset {name}: name is not runic-safe")
    if sorted(el.TIER_STATS) != list(range(1, el.MAX_TIER + 1)) or len(el.NUMERALS) != el.MAX_TIER:
        fail("TIER_STATS / NUMERALS must cover T1-T9")

    ### Depth curve ###
    expected = {1: (0.15, (1, 2), 1), 2: (0.25, (2, 3), 1), 3: (0.35, (3, 5), 1), 4: (0.45, (4, 7), 1), 5: (0.5, (6, 9), 3), 8: (0.5, (6, 9), 3)}
    for depth, (chance, tier_range, champions) in expected.items():
        if el.floor_max_champions(depth) != champions:
            fail(f"depth {depth}: {el.floor_max_champions(depth)} champions")
        if abs(el.floor_elite_chance(depth) - chance) > 1e-9 or el.floor_tier_range(depth) != tier_range:
            fail(f"depth {depth}: chance {el.floor_elite_chance(depth)}, tiers {el.floor_tier_range(depth)}")
    for depth in range(1, 12):
        low, high = el.floor_tier_range(depth)
        if not 1 <= low <= high <= el.MAX_TIER or el.floor_elite_chance(depth) > 0.5:
            fail(f"depth {depth}: tiers {low}-{high}, chance {el.floor_elite_chance(depth)}")
    for phase in (1, 2, 3):
        low, high = el.boss_summon_tier_range(phase)
        if not 1 <= low <= high <= el.MAX_TIER:
            fail(f"boss phase {phase}: tiers {low}-{high}")

    ### Rolls ###
    for monster_type in el.MONSTER_TYPES:
        print(f"{el.MONSTER_TITLES[monster_type]}:")
        for tier in range(1, el.MAX_TIER + 1):
            counts = Counter()
            presets = 0
            has_eligible = any(preset[1] == monster_type and max(preset[2], el.preset_cost(preset[3])) <= tier for preset in el.PRESETS)
            for seed in range(seeds):
                elite = el.roll_elite(tier, monster_type, random.Random(seed))
                check_elite(elite, tier, monster_type, context=f"T{tier} {monster_type} seed={seed}")
                if elite != el.roll_elite(tier, monster_type, random.Random(seed)):
                    fail(f"T{tier} {monster_type} seed={seed}: the same seed gave a different elite")
                counts.update(list(elite.affixes))  #each affix once, whatever its rank
                presets += elite.preset_name is not None
            top = ", ".join(f"{name} {100 * count / seeds:.0f}%" for name, count in counts.most_common(6))
            print(f"  T{tier}: {top}" + (f"; presets {100 * presets / seeds:.0f}%" if presets else ""))
            if has_eligible and abs(presets / seeds - el.PRESET_CHANCE) > PRESET_TOLERANCE:
                fail(f"T{tier} {monster_type}: presets rolled {100 * presets / seeds:.1f}%, expected {100 * el.PRESET_CHANCE:.0f}%")
            if not has_eligible and presets:
                fail(f"T{tier} {monster_type}: a preset rolled with none eligible")
            for forced in el.debug_choices()[1:]:
                elite = el.roll_elite(tier, monster_type, random.Random(tier), forced)
                check_elite(elite, tier, monster_type, forced, context=f"T{tier} {monster_type} forced={forced}")
    print("OK   elites: rolls, forced choices, presets, depth curve and names")
    sys.exit(0)

if __name__ == "__main__":
    main()
