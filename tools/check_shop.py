#Headless check of the gold shop rules (utilities/shop.py) and of the collected-gold score (utilities/run_state.py),
#without opening the game window: every text is runic-safe, refusal reasons are right, random purchase sequences never
#make gold negative nor pass a visit limit (unlimited entries never refuse for it), and spending gold doesn't lower the
#score.
#Run from the repo root: ./venv/Scripts/python.exe tools/check_shop.py [random sequences, default 5000]
#Exits 1 on the first broken rule.
import os
import re
import sys
import types
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.modules["settings"] = types.ModuleType("settings")  #the real settings module opens the window; constants use nothing from it

from utilities.constants import SWORD, EMERALD_CROSSBOW, NECROLIGHT
from utilities import shop
from utilities import run_state
from utilities import high_scores

RUNIC_SAFE = re.compile(r"^[A-Za-z0-9 .,!?]*$")  #fonts/ComicRunes.ttf: letters, digits, space . , ! ? only
ALL_WEAPONS = {SWORD, EMERALD_CROSSBOW, NECROLIGHT}

def fail(message):
    print(f"FAIL: {message}")
    sys.exit(1)

def check_text(text, where):
    if not RUNIC_SAFE.match(text):
        fail(f"{where}: {text!r} has characters the runic font lacks")

def check_texts():
    """Every name, gold line and detail line the shop can show is runic-safe."""
    check_text(shop.gold_line(0), "gold line")
    check_text(shop.gold_line(12345), "gold line")
    for item in shop.STOCK:
        reasons = ((None, shop.GOLD) + ((shop.LIMIT,) if item.visit_limit is not None else ())
                   + ((shop.FULL,) if item.is_ammo else ()) + ((shop.WEAPON,) if item.needs_weapon else ()))
        for reason in reasons:
            for bought in (0, item.visit_limit or 99):
                name, detail = shop.describe(item.id, 0, {item.id: bought}, 37, reason)
                check_text(name, f"{item.id} name")
                check_text(detail, f"{item.id} detail ({reason})")
                if bought == 0:
                    print(f"  {name:<14} {detail}")

def expect(item_id, gold, bought, owned, ammo, reason):
    ok, got = shop.can_buy(item_id, gold, bought, owned, ammo)
    if got != reason or ok != (reason is None):
        fail(f"can_buy({item_id}, gold {gold}, bought {bought}, owned {sorted(owned)}, ammo {ammo}) = {ok, got}, expected {reason}")

def check_reasons():
    full_ammo = {SWORD: -1, EMERALD_CROSSBOW: shop.AMMO_CAP, NECROLIGHT: shop.AMMO_CAP}
    some_ammo = {SWORD: -1, EMERALD_CROSSBOW: 12, NECROLIGHT: 30}
    for item in shop.STOCK:
        none_bought = shop.new_visit()
        rich = item.price
        expect(item.id, rich, none_bought, ALL_WEAPONS, some_ammo, None)
        expect(item.id, item.price - 1, none_bought, ALL_WEAPONS, some_ammo, shop.GOLD)
        if item.visit_limit is not None:
            expect(item.id, rich, {item.id: item.visit_limit}, ALL_WEAPONS, some_ammo, shop.LIMIT)
        else:
            expect(item.id, rich, {item.id: 999}, ALL_WEAPONS, some_ammo, None)  #unlimited: any number bought
        if item.needs_weapon:
            expect(item.id, rich, none_bought, {SWORD}, some_ammo, shop.WEAPON)
        if item.is_ammo:
            expect(item.id, rich, none_bought, ALL_WEAPONS, full_ammo, shop.FULL)
            expect(item.id, rich, none_bought, ALL_WEAPONS, {**full_ammo, item.needs_weapon: shop.AMMO_CAP - 1}, None)
        else:
            expect(item.id, rich, none_bought, ALL_WEAPONS, full_ammo, None)  #the ammo cap doesn't touch consumables
    #the limit rule itself, on a temporary limited entry (the real stock is unlimited for now)
    limited = shop.ShopItem("check_limited", "Limited", 10, 2, shop.STOCK[0].grants)
    shop.ITEMS[limited.id] = limited
    expect(limited.id, 100, {limited.id: 1}, ALL_WEAPONS, some_ammo, None)
    expect(limited.id, 100, {limited.id: 2}, ALL_WEAPONS, some_ammo, shop.LIMIT)
    name, detail = shop.describe(limited.id, 100, {limited.id: 1}, 0, None)
    if "1 left" not in detail:
        fail(f"limited entry detail {detail!r} doesn't show what's left")
    check_text(detail, "limited entry detail")
    del shop.ITEMS[limited.id]
    print(f"  refusal reasons right for {len(shop.STOCK)} entries (and the visit limit rule)")

def check_sequences(count):
    """Random visits: buy random entries until nothing can be bought; gold never goes negative, limits hold, a refused
    buy changes nothing, a granted one costs exactly the price."""
    rng = random.Random(1)
    for sequence in range(count):
        gold = rng.randrange(0, 600)
        owned = {SWORD} | {weapon for weapon in (EMERALD_CROSSBOW, NECROLIGHT) if rng.random() < 0.5}
        ammo = {SWORD: -1, EMERALD_CROSSBOW: rng.choice([0, 50, 195, 200]), NECROLIGHT: rng.choice([0, 50, 195, 200])}
        bought = shop.new_visit()
        for _ in range(30):
            item = rng.choice(shop.STOCK)
            ok, _ = shop.can_buy(item.id, gold, bought, owned, ammo)
            new_gold, new_bought, grants = shop.buy(item.id, gold, bought, owned, ammo)
            where = f"sequence {sequence}: {item.id} with {gold} gold, bought {bought}"
            if ok != (grants is not None):
                fail(f"{where}: buy and can_buy disagree")
            if grants is None:
                if new_gold != gold or new_bought != bought:
                    fail(f"{where}: a refused buy changed the state")
                continue
            if new_gold != gold - item.price or new_gold < 0:
                fail(f"{where}: gold {gold} -> {new_gold}")
            if grants != item.grants:
                fail(f"{where}: granted {grants}, expected {item.grants}")
            gold, bought = new_gold, new_bought
            if item.is_ammo:
                ammo[item.needs_weapon] = min(ammo[item.needs_weapon] + grants[1], shop.AMMO_CAP)  #as give_item_to_player
        for item in shop.STOCK:
            if item.visit_limit is not None and bought[item.id] > item.visit_limit:
                fail(f"sequence {sequence}: {item.id} bought {bought[item.id]} times, limit {item.visit_limit}")
    print(f"  {count} random visits: gold never negative, limits held")

def check_score():
    """The score counts gold collected: spending it (gold held drops) changes nothing."""
    run_state.start_run(0)
    if run_state.gold_collected != 0:
        fail("start_run doesn't reset gold_collected")
    run_state.add_gold(130)
    run_state.add_gold(150)  #a gold purse
    held = 280 - 240         #spent 240 in the shop
    summary = run_state.end_run(run_state.DEATH, run_state.gold_collected)
    if summary["gold"] != 280:
        fail(f"summary gold {summary['gold']}, expected 280 collected (held {held})")
    if summary["score"] != high_scores.compute_score(0, {}, 280, False):
        fail(f"score {summary['score']} doesn't count the 280 gold collected")
    run_state.start_run(0)
    if run_state.gold_collected != 0:
        fail("a new run keeps the last run's gold_collected")
    print(f"  score counts gold collected ({summary['score']} with 280 collected, {held} held)")

def check_greed():
    """A greed idol bought on a floor exit works on the next floor only; a new run clears it."""
    run_state.start_run(0)
    run_state.greed_pending = True        #bought in the shop
    run_state.floor_cleared()             #start_next_level, right after the shop
    if not run_state.greed_active or run_state.greed_pending:
        fail("the greed idol isn't active on the floor after the purchase")
    run_state.floor_cleared()             #next exit, nothing bought
    if run_state.greed_active:
        fail("the greed idol still works a second floor")
    run_state.greed_pending = True
    run_state.floor_cleared()
    run_state.start_run(0)
    if run_state.greed_active or run_state.greed_pending:
        fail("a new run keeps the greed idol")
    print("  greed idol works on the next floor only")

def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5000
    print("Stock:")
    check_texts()
    print("Rules:")
    check_reasons()
    check_sequences(count)
    check_score()
    check_greed()
    print(f"OK: {len(shop.STOCK)} shop entries checked")

if __name__ == "__main__":
    main()
