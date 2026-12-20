from settings import *

###################
##### General #####
###################
PLAYER_ID = -1

X = 0
Y = 1

NEW_GAME = "new game"
CONTINUE_GAME = "continue game"

#Object type
ENTITY = "entity"
SHADOW = "shadow"
TILE = "tile"

#Hit types
HIT = True
MISS = False

#Sizes
SIZE_TINY = "tiny"
SIZE_SMALL = "small"
SIZE_MEDIUM = "medium"
SIZE_LARGE = "large"

#Glow types
GREEN_GLOW = "green glow"
RED_GLOW = "red glow"
BLUE_GLOW = "blue glow"

#Collider types
ENTITY_OMNI = "movement omni"
ENTITY_SECTOR = "movement sector"
SQUARE = "square"
WALL_HIDER1 = "wall hider1"
WALL_HIDER2 = "wall hider2"
WALL_HIDER3 = "wall hider3"

#Sector names
SECTOR_E = 0
SECTOR_NE = 1
SECTOR_N = 2
SECTOR_NW = 3
SECTOR_W = 4
SECTOR_SW = 5
SECTOR_S = 6
SECTOR_SE = 7
SECTORS = [SECTOR_E,SECTOR_NE,SECTOR_N,SECTOR_NW,SECTOR_W,SECTOR_SW,SECTOR_S,SECTOR_SE]

#Texture offsets
PAIN_OFFSET = "pain texture offset"
ATTACK_OFFSET = "attack texture offset"
DEATH_OFFSET = "death texture offset"
OVERKILL_OFFSET = "overkill texture offset"

#Direction name
HORIZONTAL = "horizontal"
VERTICAL = "vertical"

#Cutscenes
BOSS_ENTRY = "boss entry cutscene"
CUTSCENE_PLACE_INDEX = 18,17
CUTSCENE_TILE_INDICES = [(19,9),(19,10),(20,10),(20,11),(21,11),(21,12),(21,13),(22,14),(22,15),(22,16),(22,17),(22,18),(22,19),(22,20),(21,21),(21,22),(21,23),(20,23),(20,24),(20,24),(19,24),(19,25)]

####################
##### Entities #####
####################
PLAYER = "player"
MONSTER = "monster"
ITEM = "item"
EFFECT = "effect"
PROJECTILE = "projectile"

#Entity types
TYPE_TILE = 0
TYPE_CHARACTER = 1
TYPE_ITEM = 2
TYPE_EFFECT = 3
TYPE_PROJECTILE = 4
TYPE_SHADOW = 5

#Shadow ovals: size -> (width, height) in px (the old pygame shadow images' sizes)
SHADOW_OVAL_SIZE = {SIZE_TINY: (27, 14), SIZE_SMALL: (40, 22), SIZE_MEDIUM: (60, 33), SIZE_LARGE: (80, 44)}

##### Monsters #####
ETTIN = "ettin"
DARK_BISHOP = "dark bishop"
IRON_LICH = "iron lich"

##### Items #####
###Currency###
GOLD_COINS = "gold coin"
CURRENCIES = [GOLD_COINS]

###Weapons###
RANGED = "ranged"
MELEE = "melee"

#Player weapons
SWORD = "Sword"
EMERALD_CROSSBOW = "The Emerald Crossbow"
NECROLIGHT = "The Necrolight"

#Monster weapons
ETTIN_MACE = "ettin mace"
BISHOP_MAGIC_MISSILE = "bishop magic misile"
SPIKE_BALL_SPELL = "spike ball spell"
RED_ORB_SPELL = "red orb spell"
WHIRLWIND_SPELL = "whirlwind spell"

#Weapon lists
WEAPONS = [SWORD, EMERALD_CROSSBOW, NECROLIGHT, ETTIN_MACE, BISHOP_MAGIC_MISSILE, SPIKE_BALL_SPELL, RED_ORB_SPELL, WHIRLWIND_SPELL]
HERO_WEAPONS = [SWORD, EMERALD_CROSSBOW, NECROLIGHT]
RANGED_WEAPONS = [EMERALD_CROSSBOW, NECROLIGHT, BISHOP_MAGIC_MISSILE, SPIKE_BALL_SPELL, RED_ORB_SPELL, WHIRLWIND_SPELL]
MELEE_WEAPONS = [SWORD, ETTIN_MACE]

###Ammo###
EMERALD_CROSSBOW_BOLTS = "emerald crossbow bolts"
EMERALD_CROSSBOW_QUIVER = "emerald crossbow quiver"
NECRO_SMALL_AMMO = "necrolight small rune"
NECRO_LARGE_AMMO = "necrolight large rune"

AMMOTYPES = [EMERALD_CROSSBOW_BOLTS,EMERALD_CROSSBOW_QUIVER, NECRO_SMALL_AMMO, NECRO_LARGE_AMMO]
CROSSBOW_AMMO = [EMERALD_CROSSBOW_BOLTS,EMERALD_CROSSBOW_QUIVER]
NECROLIGHT_AMMO = [NECRO_SMALL_AMMO, NECRO_LARGE_AMMO]

###Consumable###
QUARTZ_FLASK = "quartz flask"
THUNDER_STONE = "thunder stone"              #shop (gold-shop) or an elite's drop: a crowd-control shockwave
WARD_STONE = "ward stone"                    #shop or elite drop: a bubble that absorbs 3 hits
INVISIBILITY_ELIXIR = "invisibility elixir"  #shop or elite drop: a 15 s cloak

CONSUMABLES = [QUARTZ_FLASK, THUNDER_STONE, WARD_STONE, INVISIBILITY_ELIXIR]  #also the mouse-wheel cycle order

###Keys###
LICH_EYE = "The Iron Lich Eye"

KEYS = [LICH_EYE]

##Pickable items##
PICKABLES = [QUARTZ_FLASK, GOLD_COINS, EMERALD_CROSSBOW, NECROLIGHT, EMERALD_CROSSBOW_BOLTS, EMERALD_CROSSBOW_QUIVER, NECRO_SMALL_AMMO, NECRO_LARGE_AMMO, LICH_EYE,
             THUNDER_STONE, WARD_STONE, INVISIBILITY_ELIXIR]  #the last three: shop items, also dropped by elites

###Decorations###
DECOR_ITEM = "decor item"
WALL_TORCH = "wall torch"
VASE = "vase"
SCULPTURE1 = "sculpture 1"
FLAME_PEDESTAL1 = "flame pedestal 1"
STALAG_S = "stalagmite small"
STALAG_L = "stalagmite large"
RUBY_PEDESTAL_EMPTY = "ruby pedestal empty"
RUBY_PEDESTAL_FULL = "ruby pedestal full"
CORPSE1 = "corpse1"
CORPSE2 = "corpse2"
BANNER = "banner"

DECORATIONS = [WALL_TORCH, VASE, SCULPTURE1, FLAME_PEDESTAL1, STALAG_S, STALAG_L, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, CORPSE1, CORPSE2, BANNER]

##### Effects #####
PORTAL_EFF = "open portal effect"
SUMMON_EFF = "summon entity effect"
BLUR_EFF = "teleport blur effect"
SLAM_EFF = "slam blast effect"

##### Projectiles #####
CROSSBOW_BOLT = "crossbow bolt"
MAGIC_MISSILE = "magic missile"
NECRO_BALL = "necro ball"
SPIKE_BALL = "spike ball"
SPIKE_SHARD = "spike shard"
WHIRLWIND = "whirlwind"
RED_ORB = "red orb"
PIERCING_BOLT = "piercing bolt"  #crossbow alt (charged shot): reuses the bolt's art and sounds
BLACK_HOLE_BALL = "black hole ball"  #necrolight alt: a necro ball that opens into a black hole

PROJECTILE_DICT = {EMERALD_CROSSBOW:CROSSBOW_BOLT,
                   NECROLIGHT:NECRO_BALL, 
                   BISHOP_MAGIC_MISSILE:MAGIC_MISSILE, 
                   SPIKE_BALL_SPELL:SPIKE_BALL,
                   SPIKE_BALL:SPIKE_SHARD, 
                   WHIRLWIND_SPELL:WHIRLWIND, 
                   RED_ORB_SPELL:RED_ORB}

##### GUI Elements #####
CONSUMABLE_ITEM = "consumable gui item image"
WEAPON_ITEM = "weapon gui item image"
WEAP_CONS_BG = "weapon gui background"
PLAYER_HEALTH = "player health bar"
BOSS_HEALTH = "boss health bar"
AMMO_COUNTER_TEXT = "ammo counter text"
USE_COUNTER_TEXT = "use counter text"
MESSAGE_TEXT = "game info message text"

STATIC_GUI = [WEAPON_ITEM, CONSUMABLE_ITEM, WEAP_CONS_BG, PLAYER_HEALTH, BOSS_HEALTH]
DYNAMIC_GUI = [AMMO_COUNTER_TEXT, USE_COUNTER_TEXT, MESSAGE_TEXT]

#######################
##### Level Tiles #####
#######################
###Tile types###
ENTRANCE = "E" 
EXIT = "N"
WALL = "X"
WATER = "~"
LAVA = "v"
FLOOR = " "
FLOOR_PIT = "O"
SIMPLE_CRACK = "*"
CORNER_CRACK = "`"

###Tile painting mode###
VISIBLE = "visible"
HIDDEN = "hidden"
PRIMARY_OVERLAY = "primary_overlay"
SECONDARY_OVERLAY = "secondary_overlay"

COLLISION_TILE = "collison_tile"
LIQUIDS = [WATER,LAVA]
IMPASSABLE_TILES = [ENTRANCE,EXIT,WALL,WATER,LAVA,FLOOR_PIT]
PASSABLE_TILES = [FLOOR,SIMPLE_CRACK,CORNER_CRACK]
WALL_LIKE = [ENTRANCE,EXIT,WALL]
FLOOR_LIKE = [FLOOR, FLOOR_PIT, SIMPLE_CRACK, CORNER_CRACK]

#####################
##### Abilities #####
#####################
###Ability names###
ABILITY = "ability"

FLYING = "Flying"
TELEPORT_BLUR = "Teleport Blur"
SUMMON_MONSTER = "Summon Monster"

#Knockback physics (combat-feel): ground px a hit pushes or launches a monster, and the damage of a slam
LIGHT_KNOCKBACK_PX = 20
HEAVY_KNOCKBACK_PX = 120
SLAM_DAMAGE = 3
THUNDER_RADIUS = (360, 198)  #map px (rx, ry) ground ellipse: the thunder stone hits every monster and repels every enemy
                             #projectile this close to the hero (about half the screen width)
THUNDER_DAMAGE = 3
THUNDER_OVERSHOOT_PX = HEAVY_KNOCKBACK_PX  #the blast throws every monster to the ring's edge plus this (ground px): near
                                          #ones fly further, catch the ones further out and chain into them
THUNDER_KNOCKBACK_PX = HEAVY_KNOCKBACK_PX * 1.5  #a chained launch (one monster thrown into another)
THUNDER_FLASH_STUN_SECONDS = 0.8  #the flash dazzles (stuns) every monster that can see the hero, in the ring or not
THUNDER_CHAIN = 2            #a thunder-launched monster that hits another launches it heavily too, for this many links
INVISIBILITY_SECONDS = 15    #invisibility elixir: how long the cloak lasts (it breaks earlier on attacks, pickups, contact...)
SLAM_BLAST_RADIUS = (100, 55)  #map px (rx, ry): the Slam blast card hurts the other monsters this close to a slam
STUN_BONUS_MULT = 1.5  #hero projectiles hitting a stunned monster
AMMO_CAP = 200  #most ammo the hero carries per weapon (pickups and the gold shop)
#Damage kinds: what a hero -> monster hit is (Monster.take_damage kind=), read by the elite defense affixes
DMG_MELEE = "melee"
DMG_PROJECTILE = "projectile"
DMG_SLAM = "slam"
DMG_THUNDER = "thunder"
DMG_BLACK_HOLE = "black_hole"
DMG_AOE = "aoe"
DMG_AUTO_KILL = "auto_kill"  #the win auto-kill (cutscene_manager): no elite rewards or death affixes

VOLATILE_FLASH_INTERVAL = 0.2  #s between the corpse's white flashes during the fuse
SECONDS_PER_FRAME = 0.01667  #t_ctrl.dt is about 1 per frame at 60 fps: timer += SECONDS_PER_FRAME * dt counts seconds
