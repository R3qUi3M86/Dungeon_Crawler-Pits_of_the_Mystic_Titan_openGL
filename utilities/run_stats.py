#Run stats: base values of the hero's and the hero weapons' gameplay numbers plus modifiers that change them during a
#run (upgrades, shop items, the K debug test build). Pure logic: imports nothing from the game, so it can be checked
#without opening the window.
#
#Resolved value = (base + sum of flat) * (1 + sum of percent), then rounded for whole number stats and clamped to the
#stat's minimum and to its minimum fraction of the base (MIN_BASE_FRACTION). A stat with no modifiers returns its base
#value untouched. The minimums are hard safety floors for every source of modifiers (upgrade cards, the K test build, a
#future shop): below them a stat turns degenerate (a spammable dash, piercing shot or black hole, a ranged weapon with
#no cooldown).

#Stat kinds: key -> (minimum, whole number)
STAT_RULES = {
    #Hero
    "max_health": (1, False),
    "move_speed": (0.5, False),
    "melee_damage_bonus": (None, False),
    "ranged_damage_bonus": (None, False),
    "melee_reach": (0.25, False),
    "flask_heal": (0, False),
    #Weapon (per weapon name)
    "damage": (0, False),
    "attack_speed": (0.1, False),
    "cooldown": (0, False),
    #Sword alt
    "dash_cooldown": (0.5, False),  #the dash is movement only (no i-frames); faster than this it is constant flight
    "dash_duration": (0.05, False),
    "lunge_damage": (0, False),     #extra damage of the attack out of a dash (Long dash card)
    #Crossbow alt
    "charge_time": (0.3, False),    #the piercing shot has no cooldown: below this it is click-spam
    "pierce_cost": (2, True),       #at 1 a piercing 3x shot costs the same as a plain bolt
    "pierce_damage_mult": (0, False),
    #Necrolight alt
    "black_hole_cost": (2, True),
    "black_hole_prefed": (1, True), #feeds a hole opens with (its own ball + Deep void)
    "black_hole_duration": (0.5, False),
    "black_hole_radius": (50, False),
    #Behaviour cards (neutral at base: 0 = off; the finisher's arc and reach are its COMBO_STEPS values)
    "black_hole_bite": (0, False),
    "split_bolts": (0, True),
    "slam_blast": (0, False),
    "finisher_arc": (0, False),
    "finisher_reach": (0.1, False),
}

#Stat kinds: key -> minimum as a fraction of the base value (modified values only, so a base of 0 stays 0)
MIN_BASE_FRACTION = {
    "cooldown": 0.4,  #ranged weapons: at least 40% of their base cooldown (the sword's base is 0)
}

class Modifier:
    def __init__(self, source, stat, weapon=None, flat=0, percent=0):
        self.source = source
        self.stat = stat
        self.weapon = weapon
        self.flat = flat
        self.percent = percent  #0.5 = +50%

    def __repr__(self):
        target = f"{self.weapon}.{self.stat}" if self.weapon else self.stat
        return f"Modifier({self.source}: {target} flat={self.flat} percent={self.percent})"

class RunStats:
    def __init__(self, hero_base, weapon_base, on_change=None):
        """hero_base: {stat: value}; weapon_base: {weapon name: {stat: value}}; on_change: called after any add/remove."""
        self.hero_base = dict(hero_base)
        self.weapon_base = {name: dict(stats) for name, stats in weapon_base.items()}
        self.modifiers = []
        self.on_change = on_change

    #Getters
    def get(self, stat):
        return self.resolve(self.hero_base[stat], stat, None)

    def get_weapon(self, weapon, stat):
        return self.resolve(self.weapon_base[weapon][stat], stat, weapon)

    def resolve(self, base, stat, weapon, extra=()):
        flat = 0
        percent = 0
        modified = False
        for modifier in self.modifiers:
            if modifier.stat == stat and modifier.weapon == weapon:
                flat += modifier.flat
                percent += modifier.percent
                modified = True
        for extra_flat, extra_percent in extra:
            flat += extra_flat
            percent += extra_percent
            modified = True
        if not modified:
            return base

        value = (base + flat) * (1 + percent)
        minimum, whole_number = STAT_RULES.get(stat, (None, False))
        if whole_number:
            value = int(round(value))
        if minimum is not None and value < minimum:
            value = minimum
        fraction = MIN_BASE_FRACTION.get(stat)
        if fraction is not None and value < base * fraction:
            value = base * fraction
        return value

    def preview(self, stat, weapon=None, extra=()):
        """The stat as if modifiers with these (flat, percent) pairs were added: nothing changes, on_change is not
        called. For the upgrade cards' before -> after text."""
        base = self.weapon_base[weapon][stat] if weapon is not None else self.hero_base[stat]
        return self.resolve(base, stat, weapon, extra)

    def list_modifiers(self):
        return list(self.modifiers)

    #Changes
    def add_modifier(self, source, stat, weapon=None, flat=0, percent=0):
        if weapon is None and stat not in self.hero_base:
            raise KeyError(f"unknown hero stat {stat}")
        if weapon is not None and stat not in self.weapon_base.get(weapon, {}):
            raise KeyError(f"unknown weapon stat {weapon}.{stat}")
        modifier = Modifier(source, stat, weapon, flat, percent)
        self.modifiers.append(modifier)
        self.changed()
        return modifier

    def remove_source(self, source):
        """Remove every modifier of a source. Returns how many were removed."""
        kept = [modifier for modifier in self.modifiers if modifier.source != source]
        removed = len(self.modifiers) - len(kept)
        self.modifiers = kept
        self.changed()
        return removed

    def has_source(self, source):
        return any(modifier.source == source for modifier in self.modifiers)

    def changed(self):
        if self.on_change:
            self.on_change()
