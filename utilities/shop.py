#Gold shop (gold-shop): after the upgrade card on a floor exit the hero spends the gold they collected. A fixed stock,
#filtered only by state: each entry has a price and an optional per-visit limit (None = unlimited; only the greed idol
#is limited), ammo needs its weapon and stops at the ammo cap.
#Pure logic on plain values (gold, bought counts, owned weapons, ammo): it grants nothing itself, main.py does
#(entity_manager.give_item_to_player). Imports only constants, so tools/check_shop.py can check it without the window.
from utilities.constants import QUARTZ_FLASK, THUNDER_STONE, WARD_STONE, INVISIBILITY_ELIXIR,EMERALD_CROSSBOW, NECROLIGHT, EMERALD_CROSSBOW_QUIVER, NECRO_LARGE_AMMO, AMMOTYPES

from utilities.constants import AMMO_CAP  #shared with entity_manager.give_item_to_player

#Charms are not items: main.py sets a run_state flag instead of giving the hero an Item
GREED_IDOL = "greed_idol"  #next floor only: vases drop GREED_GOLD_MULT x gold (run_state.greed_pending -> greed_active)
GREED_GOLD_MULT = 2
CHARMS = (GREED_IDOL,)

#Refusal reasons (can_buy)
GOLD = "gold"       #not enough gold
LIMIT = "limit"     #bought as many as this visit allows
WEAPON = "weapon"   #ammo for a weapon not owned yet
FULL = "full"       #ammo already at AMMO_CAP

#The text uses words only: the runic menu font (fonts/ComicRunes.ttf) has letters, digits, space . , ! ? and nothing else
WEAPON_WORDS = {EMERALD_CROSSBOW: "crossbow", NECROLIGHT: "necrolight"}
REASON_TEXT = {GOLD: "not enough gold", LIMIT: "sold out", FULL: "ammo full"}

class ShopItem:
    def __init__(self, item_id, name, price, visit_limit, grants, needs_weapon=None):
        """grants: (item constant, quantity); for ammo the quantity is the ammo amount. visit_limit: purchases per
        visit, None = unlimited. needs_weapon: the weapon that must be owned (ammo entries)."""
        self.id = item_id
        self.name = name
        self.price = price
        self.visit_limit = visit_limit
        self.grants = grants
        self.needs_weapon = needs_weapon
        self.is_ammo = grants[0] in AMMOTYPES
        self.is_charm = grants[0] in CHARMS

#The stock, in display order
STOCK = [
    ShopItem("quartz_flask", "Quartz flask", 40, None, (QUARTZ_FLASK, 1)),
    ShopItem("thunder_stone", "Thunder stone", 60, None, (THUNDER_STONE, 1)),
    ShopItem("ward_stone", "Ward stone", 70, None, (WARD_STONE, 1)),
    ShopItem("invisibility_elixir", "Invisibility elixir", 60, None, (INVISIBILITY_ELIXIR, 1)),
    ShopItem("greed_idol", "Greed idol", 40, 1, (GREED_IDOL, 1)),  #one per visit: a second one would do nothing
    ShopItem("bolt_bundle", "Bolt bundle", 60, None, (EMERALD_CROSSBOW_QUIVER, 10), needs_weapon=EMERALD_CROSSBOW),
    ShopItem("rune_pouch", "Rune pouch", 45, None, (NECRO_LARGE_AMMO, 15), needs_weapon=NECROLIGHT),
]
ITEMS = {item.id: item for item in STOCK}

def new_visit():
    """Per-visit bought counts: {item id: count}."""
    return {item.id: 0 for item in STOCK}

def can_buy(item_id, gold, bought, owned_weapons, ammo):
    """(ok, reason): reason is None when ok, else WEAPON, LIMIT, FULL or GOLD (checked in that order).
    ammo: {weapon name: ammo count}, like hero.ammo."""
    item = ITEMS[item_id]
    if item.needs_weapon is not None and item.needs_weapon not in owned_weapons:
        return False, WEAPON
    if item.visit_limit is not None and bought.get(item_id, 0) >= item.visit_limit:
        return False, LIMIT
    if item.is_ammo and ammo.get(item.needs_weapon, 0) >= AMMO_CAP:
        return False, FULL
    if gold < item.price:
        return False, GOLD
    return True, None

def buy(item_id, gold, bought, owned_weapons, ammo):
    """(new gold, new bought counts, grants). A refused purchase changes nothing and grants None. The caller grants."""
    ok, _ = can_buy(item_id, gold, bought, owned_weapons, ammo)
    if not ok:
        return gold, bought, None
    item = ITEMS[item_id]
    new_bought = dict(bought)
    new_bought[item_id] = new_bought.get(item_id, 0) + 1
    return gold - item.price, new_bought, item.grants

#Text
def gold_line(gold):
    return f"Gold  {gold}"

def reason_text(item_id, reason):
    if reason == WEAPON:
        return f"needs {WEAPON_WORDS[ITEMS[item_id].needs_weapon]}"
    return REASON_TEXT[reason]

def describe(item_id, gold, bought, owned_count, reason):
    """(name, detail) for an entry: 'price gold', then 'N left' if limited (or the refusal reason), then 'owned N'."""
    item = ITEMS[item_id]
    parts = [f"{item.price} gold"]
    if reason is not None:
        parts.append(reason_text(item_id, reason))
    elif item.visit_limit is not None:
        parts.append(f"{item.visit_limit - bought.get(item_id, 0)} left")
    parts.append(f"owned {owned_count}")
    return item.name, "   ".join(parts)
