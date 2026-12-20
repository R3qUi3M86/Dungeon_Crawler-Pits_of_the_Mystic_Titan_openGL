import pygame
import random
import math
import numpy as np
from settings import *
from sounds import sound_player
from utilities import util
from utilities import combat_manager
from utilities import entity_manager
from utilities import level_painter
from utilities import monster_ai
from utilities import cutscene_manager
from utilities import t_ctrl
from utilities import collision_manager
from utilities import arena_manager
from utilities import feedback
from utilities import run_state
from utilities import elites
from utilities import far_rules
from utilities.lighting import GROUND_SQUASH
from utilities.constants import *
from utilities.level_painter import TILE_SIZE
from images.characters.ettin_images import *
from images.characters.dark_bishop_images import *
from images.characters.iron_lich_images import *
from images.effects.effects_images import *
from entities.characters.ability import Ability
from entities.colliders.collider import Collider
from entities.items.item import Item
from entities.effect import Effect, ThunderWave
from utilities.profile import profile

MONSTER_IMAGE_DISPLAY_CORRECTION = {ETTIN:85, DARK_BISHOP:88, IRON_LICH:88}
MONSTER_SHADOW_SIZE = {ETTIN:SIZE_MEDIUM, DARK_BISHOP:SIZE_SMALL, IRON_LICH:SIZE_LARGE}
#Shadow centre offset (px, up) from the ground point: restores the sprite-to-shadow placement of the pygame version
MONSTER_SHADOW_OFFSET_Y = {ETTIN:0, DARK_BISHOP:0, IRON_LICH:2}
#Monsters an overkill vaporises (nothing is left on the ground): their shadows fade out over the first
#VAPORIZE_SHADOW_FRAMES overkill frames, while the body turns to smoke
VAPORIZED_BY_OVERKILL = [DARK_BISHOP]
VAPORIZE_SHADOW_FRAMES = 2
#Iron Lich eyes: two red lights in front of its face while attacking; they ramp up while the spell charges and fade quickly once it is cast
LICH_EYE_LIGHT_COLOR = (1.0, 0.15, 0.1)
LICH_EYE_LIGHT_RADIUS = 220
LICH_EYE_LIGHT_INTENSITY = 1.2
LICH_EYE_HEIGHT = 105        #px above the Lich's ground point
LICH_EYE_FORWARD = 14        #ground px in front of the face, along the facing direction
LICH_EYE_SPACING = 7         #ground px from the face centre line to each eye
LICH_EYE_FADE_LENGTH = 0.5   #attack-animation units after the cast over which the glow fades out (the cast-to-end span is 1.0)
#Death bursts: name -> (light_radius, peak intensity, colour, height above the ground point, envelope keyed by death
#animation frame). Iron Lich: a big fiery explosion peaking on frame 2; Dark Bishop: a smaller green burst on frame 3
DEATH_LIGHT_DICT = {IRON_LICH: (650, 1.7, (1.0, 0.62, 0.28), 90, [0.15, 0.35, 1.0, 0.75, 0.4, 0.12, 0.0]),
                    DARK_BISHOP: (280, 1.05, (0.45, 1.0, 0.5), 50, [0.1, 0.3, 0.55, 1.0, 0.8, 0.55, 0.3, 0.08, 0.0, 0.0])}
MAX_HEALTH_DICT = {ETTIN:24, DARK_BISHOP:10, IRON_LICH:1666}  #Ettin 24: survives a full sword combo plus a slam
BASE_DAMAGE_DICT = {ETTIN:2, DARK_BISHOP:0, IRON_LICH:0}
X_MELEE_RANGE_DICT = {ETTIN:65, DARK_BISHOP:50, IRON_LICH:50}  #Ettin +30% (combat-feel), matching the hero's longer reach
Y_MELEE_RANGE_DICT = {ETTIN:35, DARK_BISHOP:27, IRON_LICH:27}
X_SIZE_DICT = {ETTIN:20, DARK_BISHOP:20, IRON_LICH:30}
Y_SIZE_DICT = {ETTIN:11, DARK_BISHOP:11, IRON_LICH:17}
INTERRUPT_CHANCE_DICT = {ETTIN:50, DARK_BISHOP:70, IRON_LICH:10}
SELECTED_WEAPON_DICT = {ETTIN:ETTIN_MACE, DARK_BISHOP:BISHOP_MAGIC_MISSILE, IRON_LICH:SPIKE_BALL_SPELL}
WEAPON_NAMES_DICT = {ETTIN:[ETTIN_MACE], DARK_BISHOP:[BISHOP_MAGIC_MISSILE], IRON_LICH:[SPIKE_BALL_SPELL,WHIRLWIND_SPELL,RED_ORB_SPELL]}
ABILITIES_DICT = {ETTIN:[None], DARK_BISHOP:[FLYING, TELEPORT_BLUR], IRON_LICH:[FLYING, SUMMON_MONSTER]}
SPEED_DICT = {ETTIN:2.4, DARK_BISHOP:1.5, IRON_LICH:1.8}  #Ettin 1.7 -> 2.4 (combat-feel): it closes in, the hero (3.5) can still outrun it
#Knockback physics. Every hero hit pushes a monster a little; heavy hits launch it into walls, other monsters or lava
KNOCKBACK_RESISTANCE_DICT = {ETTIN:1.0, DARK_BISHOP:1.2, IRON_LICH:0.15}  #multiplier on the distance received
STUNNABLE_DICT = {ETTIN:True, DARK_BISHOP:True, IRON_LICH:False}
LIGHT_KNOCKBACK_DURATION = 0.12  #s
BLACK_HOLE_HOLD_REFRESH = 0.1    #s: a black hole's hold outlasts one frame, then ends on its own when the hole is gone
HEAVY_KNOCKBACK_DURATION = 0.25  #s
STUN_DURATION = 1.0            #s
LAVA_DROP_PX = 40              #px the body falls into the lava (accelerating) while it slides from the border to its spot
LAVA_SINK_DURATION = 1.2       #s: once it has dropped and landed, it melts and slowly goes under
LAVA_MELT_RAMP = 0.3           #s for the melt (rippling surface, glow climbing the body) to reach full strength
LAVA_FALL_MIN_DURATION = 0.25  #s: the body slides from the bank onto a lava tile before it starts to sink,
LAVA_FALL_SPEED = 500          #px/s on top of the minimum, so longer slides take longer
LAVA_FALL_SEARCH = 3           #tiles around the touched lava tile searched for where the body lands
LAVA_SINK_EFFECT = 5           #shader effect: procedural sink (utilities/shader.py)
LAVA_SINK_LIGHT = (260, 1.6, (1.0, 0.45, 0.12), 20)  #radius, peak intensity, colour, height of the splash light
#Telegraphs and recovery: a readable wind-up (Ettin holds its raised club, Bishop's hands glow green, Lich's eyes),
#a fast strike, then a recovery window where the monster is open
WINDUP_DICT = {ETTIN:0.6, DARK_BISHOP:0.55, IRON_LICH:0.45}  #s
RECOVERY_DICT = {ETTIN:0.6, DARK_BISHOP:0.6, IRON_LICH:0.6}  #s
RECOVERY_DAMAGE_MULT = 1.5
WINDUP_POSE = [ETTIN]  #monsters that hold their first attack frame during the wind-up
BISHOP_HAND_LIGHT_COLOR = (0.45, 1.0, 0.5)
BISHOP_HAND_LIGHT_RADIUS = 170
BISHOP_HAND_LIGHT_INTENSITY = 1.15
BISHOP_HAND_HEIGHT = 55      #px above the Bishop's ground point
ELITE_AURA_LIGHT = (110, 0.55, 25)  #radius, intensity, height above the ground point; colour = the elite's family tint
ELITE_GOLD_PER_TIER = 10            #gold coins an elite drops per tier
ELITE_CONSUMABLE_MIN_TIER = 5       #from this tier an elite also drops one random shop consumable
ELITE_CONSUMABLE_DROP_OFFSET = (18, 1)  #px from the body, so the consumable doesn't sit under the coins
ELITE_TINT_STRENGTH = 0.35          #base tint mix (shader.py pulses it by ELITE_TINT_PULSE)
#Mobility affixes (values by rank 1/2/3)
SWIFT_SPEED_MULT = (1.4, 1.5, 1.6)
SWIFT_WINDUP_MULT = (0.7, 0.65, 0.6)
SWIFT_TRAIL_STRENGTH = 0.35         #dash-trail shader effect 6 at low strength: the swift tell while it moves
DASH_TRAIL_EFFECT = 6
ANCHORED_EXTRA_SCALE = 0.1          #over its tier scale
BLINKER_COOLDOWN = (4.0, 3.5, 3.0)  #s
BLINKER_VANISH = 0.4                #s out of the world before it reappears
BLINKER_DISTANCE = (60, 90)         #ground px from the hero where it reappears, beside or behind
BLINKER_TRIES = 16
PHASING_OFF = 4.0                   #s solid between phases
PHASING_ON = (1.0, 1.2, 1.4)        #s intangible
PHASING_ALPHA = 0.35
#Assault affixes
BERSERK_HEALTH = 0.5                #fraction of max health below which it goes berserk (once)
BERSERK_SCALE = 1.15
BERSERK_COOLDOWN_MULT = 0.6         #weapon cooldown
BERSERK_ATTACK_SPEED_MULT = 1.4
BERSERK_TINT_STRENGTH = 0.6
VOLLEY_FAN = {1: (-15, 15), 2: (-15, 15), 3: (-24, -12, 12, 24)}  #Bishop: extra missiles' angle offsets, degrees
VOLLEY_THROW_RANGE = (150, 350)     #Ettin: px to the hero within which it throws a spike ball
VOLLEY_THROW_COOLDOWN = 5.0         #s
VOLLEY_THROW_TELL = 0.3             #s of hand glow before the throw
VOLLEY_TELL_LIGHT = (140, 1.1, (1.0, 0.35, 0.2), 55)  #radius, intensity, colour, height
REPULSOR_HITS = {1: 3, 2: 3, 3: 2}  #melee hits taken before the shockwave
REPULSOR_RADIUS = 120               #px: the hero within it is thrown back
REPULSOR_PUSH = 150                 #px, heavy
#Defense affixes
BULWARK_BLOCKED = (DMG_MELEE, DMG_PROJECTILE)  #hit kinds its front stops; slam, thunder, black hole and aoe get through
BLOCK_FLASH_SECONDS = 0.3           #blue flash when Bulwark blocks
BULWARK_TURN_SECONDS = 0.35         #it turns one sector (45 degrees) per this, 180 degrees in 1.4 s: the sprite and the
                                    #guarded front follow guard_facing, so circling or dashing past it gets a hit behind it
WARD_CHARGES_BY_RANK = (3, 4, 5)
WARD_RECHARGE_SECONDS = 4.0         #without being hit, the ward refills
WARD_FLASH_SECONDS = 0.35
WARD_BUBBLE = {ETTIN: (124, 140, 46), DARK_BISHOP: (100, 124, 42), IRON_LICH: (140, 170, 55)}  #width, height, centre lift (px at scale 1)
#Iron Lich phases
LICH_PHASE_HEALTH = {2: 0.66, 3: 0.33}   #phase -> fraction of max health it starts below
LICH_TRANSITION_SECONDS = 0.8           #invulnerable while it roars
LICH_TRANSITION_SUMMONS = 2
LICH_TRANSITION_WAVE = 220              #px: the thunder ring of a transition (visual only)
LICH_WARD_CHARGES = 5                   #from phase 2
LICH_WARD_RECHARGE = 2.0                #s per charge, only while one of its summons lives
LICH_WARD_COLOR = (0.7, 0.35, 1.0)      #purple
LICH_BLINK_COOLDOWN = 5.0               #phase 3
LICH_BLINK_DISTANCE = (120, 180)
THORNS_DAMAGE = (1, 1, 2)
#Pack affixes
COMMANDER_RADIUS = 250              #px
COMMANDER_SCAN_SECONDS = 1.0
COMMANDED_SECONDS = 1.2             #a scan's boost outlasts the next scan a little
COMMANDED_MULT = 1.25               #speed and weapon cooldown rate of commanded monsters
COMMANDER_FLEE_SECONDS = 2.0        #its pack runs from the hero when it dies
COMMANDER_AURA_BOOST = 1.8          #its aura light is brighter (the tell)
#Death affixes
VOLATILE_FUSE = 0.8                 #s
VOLATILE_RADIUS = 180               #ground px
VOLATILE_DAMAGE = (6, 8, 10)
SPLINTER_SHARDS = 12
SPLINTER_SHARD_DAMAGE = 2           #x its damage multiplier
UNDYING_FALL_SECONDS = 2.0          #down before it rises at half health
BISHOP_HAND_FORWARD = 12     #ground px in front of it, along the facing direction

monster_sheet_index_map = {ETTIN: ettin_sheet_index_map, DARK_BISHOP: bishop_sheet_index_map, IRON_LICH: lich_sheet_index_map}
anim_texture_offset = {ETTIN: ettin_anim_texture_offset, DARK_BISHOP: bishop_anim_texture_offset, IRON_LICH: lich_anim_texture_offset}
char_tex_index_start = {ETTIN: 73, DARK_BISHOP: 154, IRON_LICH: 220}

monster_walk = {ETTIN:ettin_walk, DARK_BISHOP:dark_bishop_walk, IRON_LICH:iron_lich_walk}
monster_attack = {ETTIN:ettin_attack, DARK_BISHOP:dark_bishop_attack, IRON_LICH:iron_lich_attack}
monster_death = {ETTIN:ettin_death, DARK_BISHOP:dark_bishop_death, IRON_LICH:iron_lich_death}
monster_overkill = {ETTIN:ettin_overkill, DARK_BISHOP:dark_bishop_overkill, IRON_LICH:iron_lich_overkill}
monster_pain = {ETTIN:ettin_pain, DARK_BISHOP:dark_bishop_pain, IRON_LICH:iron_lich_pain}

QUAD_SIZE = 256  #px: a monster sprite's quad at scale 1

class Monster(pygame.sprite.Sprite):
    def __init__(self,tile_index, name, facing_direction=SECTOR_S, elite=None):
        """elite: an elites.Elite (tier, affixes) or None."""
        super().__init__()
        ###Constants###
        self.NAME = name
        self.TYPE = MONSTER

        ###Elite###
        self.elite = elite
        self.elite_scale = (elite.scale + (ANCHORED_EXTRA_SCALE if elites.ANCHORED in elite.affixes else 0)) if elite else 1.0
        #a bigger quad needs a proportionally bigger offset from its centre to the feet, or it would float
        self.IMAGE_DISPLAY_CORRECTION = MONSTER_IMAGE_DISPLAY_CORRECTION[name] * self.elite_scale
        self.scale_vector = [QUAD_SIZE * self.elite_scale, QUAD_SIZE * self.elite_scale, 1, 0]
        #instance_renderer.character_instance reads these: None = no tint
        self.elite_tint = elite.tint if elite else None
        self.elite_tint_strength = ELITE_TINT_STRENGTH
        self.base_tint = self.elite_tint                 #Berserker turns it red; the elite_* pair above is what is drawn
        self.base_tint_strength = ELITE_TINT_STRENGTH    #(update_defense_affixes may flash it blue)

        ###Per-instance stats an affix may change (read here, never from the dicts at use time)###
        self.knockback_resistance = KNOCKBACK_RESISTANCE_DICT[name]
        self.stunnable = STUNNABLE_DICT[name]
        self.recovery_time = RECOVERY_DICT[name]
        self.ability_names = [ability for ability in ABILITIES_DICT[name] if ability]
        if elite is not None and elites.SUMMONER in elite.affixes and SUMMON_MONSTER not in self.ability_names:
            self.ability_names.append(SUMMON_MONSTER)  #Summoner: the Lich's summon, capped (Ability.use_summon_monster_ability)
        self.is_flying = FLYING in self.ability_names
        self.summoned_by = None  #the monster whose SUMMON_MONSTER ability made it (persistent, unlike is_summoned)

        ###Position variables###
        self.tile_index = tile_index
        self.prevous_tile_index = tile_index
        self.current_tile_position = entity_manager.level_matrix[tile_index[0]][tile_index[1]].map_position
        self.previous_tile_position = self.current_tile_position
        self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
        self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)
        self.direct_proximity_monsters = []
        self.direct_proximity_items = []
        self.direct_proximity_projectiles = []
        self.map_position = entity_manager.level_matrix[tile_index[0]][tile_index[1]].map_position
        
        ### Graphics buffer variables###
        self.color = [0,0,0,1]
        self.shader_effect = [0, 0, 0, 0]
        self.texture_index = [1, facing_direction, 0, 0]
        self.texture_no = [self.texture_index[1] * monster_sheet_index_map[self.NAME][0] + char_tex_index_start[self.NAME], 0]
        self.alpha_thresh = 0
        self.translation_vector = [self.map_position[0],self.map_position[1]-self.IMAGE_DISPLAY_CORRECTION,0,0]
        self.model = np.array([self.translation_vector, [0,0,0,0], self.scale_vector, [0,0,0,0]], np.float32).flatten()

        ### Lights ###
        self.is_light_source = False
        self.extra_lights = []

        ### Shadows ###
        self.casts_shadow = True
        self.shadow_size = MONSTER_SHADOW_SIZE[self.NAME]
        self.shadow_offset_y = MONSTER_SHADOW_OFFSET_Y[self.NAME]

        ###Object ID###
        self.id = util.generate_entity_id()

        ###Animations###
        #Walk assets
        self.character_walk = monster_walk[name]
        self.character_walk_index = [6,0]
        
        #Attack assets
        self.character_attack = monster_attack[name]
        self.character_attack_index = [6,0]

        #Death assets
        self.character_death = monster_death[name]
        self.character_death_index = 0

        #Overkill assets
        self.character_overkill = monster_overkill[name]
        self.character_overkill_index = 0

        #Pain assets
        self.character_pain = monster_pain[name]
        self.character_pain_index = 0
        self.character_pain_timer = 0

        #Summon assets
        self.summon_flash_frames = 9
        self.summon_flash_index = 0
        self.summon_flash_timer = 0
        self.summon_flash_timer_limit = 1.5

        ###Owned sprites###
        #Colliders
        self.entity_collider_nw    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_NW)
        self.entity_collider_ne    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_NE)
        self.entity_collider_sw    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_SW)
        self.entity_collider_se    = Collider(self.map_position, self.id, ENTITY_SECTOR, SECTOR_SE)
        self.entity_collider_omni  = Collider(self.map_position, self.id, ENTITY_OMNI)

        #Colliders
        self.entity_colliders = [self.entity_collider_omni,self.entity_collider_nw,self.entity_collider_ne,self.entity_collider_sw,self.entity_collider_se]

        ###Initial sprite definition###
        self.monster_ai = self.get_monster_ai()

        #####General variables#####
        ###Status flags###
        self.is_preparing_attack = False
        self.is_attacking = False
        self.is_living = True
        self.is_dying = False
        self.is_overkilled = False
        self.is_in_pain = False
        self.is_dead = False
        self.is_corpse = False
        self.is_summoned = False
        self.kill_counted = False  #counted in the run's kills once, at the first moment it stops living
        self.auto_killed = False   #the win auto-kill (cutscene_manager): no elite bonus or drops
        self.has_los = False
        self.can_collide = False
        self.can_collide_with_player = True
        self.has_collided = False
        self.active = False
        
        ###Character properties###
        #General
        self.maxhealth = MAX_HEALTH_DICT[name] * (elite.hp_mult if elite else 1)
        self.health = self.maxhealth


        #Combat
        self.base_damage = BASE_DAMAGE_DICT[name]
        self.damage_mult = elite.dmg_mult if elite else 1  #on the whole hit (weapon + base damage), melee and ranged
        self.x_melee_range = X_MELEE_RANGE_DICT[name]
        self.y_melee_range = Y_MELEE_RANGE_DICT[name]
        self.melee_range = self.x_melee_range, self.y_melee_range
        self.x_size = X_SIZE_DICT[name]
        self.y_size = Y_SIZE_DICT[name]
        self.size = self.x_size, self.y_size
        self.attack_interruption_chance = INTERRUPT_CHANCE_DICT[name]
        self.attack_can_be_interrupted = True
        self.selected_weapon = SELECTED_WEAPON_DICT[name]

        #Abilities and weapons list
        self.abilities = self.get_abilities_dict()
        self.weapons = self.get_weapons_dict()

        #Movement
        self.facing_direction = facing_direction
        self.speed = SPEED_DICT[name]
        self.speed_vector = 0,0
        self.noise_timer = 0
        self.noise_timer_limit = 3

        #Knockback, stun, lava sink
        self.knockback_vector = 0,0     #initial px per frame (60 fps), decays linearly to 0 over the duration
        self.knockback_timer = 0
        self.knockback_duration = 0
        self.knockback_heavy = False
        self.knockback_chain = 0        #thunder stone: heavy launches this flier still passes on to monsters it hits
        self.is_stunned = False
        self.stun_timer = 0
        self.is_sinking = False
        self.sink_timer = 0
        #near or far from the hero (utilities/far_manager.py keeps it; a new monster starts from where it stands)
        self.is_far = not far_rules.is_near(tile_index, entity_manager.hero.tile_index, was_near=False)
        self.far_settled = False      #left near and was deactivated once (leave_near)
        self.is_far_chasing = False   #one of the far monsters stepping towards the hero
        self.far_next_cell = None     #(row, col) of the step in progress
        self.far_previous_cell = None #the cell it stepped from (no step straight back)
        self.far_step_timer = 0       #s into the step in progress
        self.far_wait_timer = 0       #s a chaser has found no free way on (far_rules.CHASER_WAIT_SECONDS)
        self.far_rest_timer = 0       #s left before a chaser that gave its slot up may be picked again
        self.bh_pull_vector = 0,0    #black hole pull, px per frame (60 fps), refreshed by the hole every frame
        self.bh_held_timer = 0       #> 0 while a black hole holds the monster; runs out on its own once the hole is gone

        #Elite affix state (see apply_elite_stats / update_elite_affixes)
        self.blink_cooldown = 0      #s until Blinker can vanish again
        self.blink_timer = 0         #> 0 while vanished
        self.phase_timer = 0         #Phasing: s into the current solid / intangible stretch
        self.is_phased = False
        self.is_berserk = False
        self.volley_cooldown = VOLLEY_THROW_COOLDOWN / 2  #Ettin Volley: the first throw comes a little sooner
        self.volley_tell_timer = 0   #> 0 while the hand glows before a throw
        self.volley_weapon = None
        self.repulsor_hits = 0
        self.block_flash = 0         #Bulwark: 1 when it blocks, fades over BLOCK_FLASH_SECONDS
        self.guard_facing = facing_direction  #Bulwark: the sector its guard covers, trails facing_direction
        self.guard_turn_timer = 0
        self.ward_charges_max = 0    #Warded (set in apply_elite_stats)
        self.ward_charges = 0
        self.ward_flash = 0.0
        self.ward_peace = 0          #s since it was last hit
        self.commander_scan = 0      #Commander: s to its next scan
        self.commanded_timer = 0     #> 0 while a Commander drives it (any monster)
        self.flee_timer = 0          #> 0 while it runs from the hero after its Commander died (any monster)
        self.phase = 1               #Iron Lich: boss phase 1-3 (also sets its summons' tiers)
        self.phase_invulnerable = 0  #s left of a phase transition
        self.ward_recharge = 0       #Iron Lich: s towards the next ward charge
        self.ward_color = LICH_WARD_COLOR if name is IRON_LICH else None  #None: instance_renderer.ELITE_WARD_COLOR
        self.is_fallen = False       #Undying: down after its first death, rises after fall_timer
        self.fall_timer = 0
        self.undying_used = False

        #Telegraph and recovery
        self.windup = WINDUP_DICT[name]
        self.is_recovering = False
        self.recovery_timer = 0
        self.sink_drift = 0,0       #render offset while sinking: landing slide + depth below the surface
        self.lava_landing = 0,0

        self.apply_elite_stats()
        self.base_speed = self.speed  #after the affixes; a Commander's boost is applied on top every frame

    #Update functions
    def update(self):
        #is_far: utilities/far_manager.py, before the monsters update. A far monster that isn't busy only keeps its timers
        #there (recover_far, and a chaser's steps); here it only moves its sprite and lights after a step
        if (not self.is_far or self.is_busy()) and not cutscene_manager.playing_cutscene:
            self.activate()
            
            self.increment_all_weapons_cooldown()
            self.update_abilities()

            if not self.is_summoned:
                if self.is_sinking:
                    self.update_lava_sink()
                    if self.is_dead:
                        return
                elif self.is_vanished():
                    self.speed_vector = 0,0  #Blinker: out of the world until it reappears (update_blink)
                elif not self.is_dead and self.knockback_timer > 0:
                    self.update_knockback()
                elif not self.is_dead and self.is_held_by_black_hole():
                    #a black hole drags the monster as its own movement step; it keeps walking, attacking and casting
                    self.update_black_hole_pull()
                    self.update_position_and_detect_collisions()
                    self.update_decisions()
                elif not self.is_dead:
                    self.update_position_and_detect_collisions()
                    self.update_decisions()

                self.update_pack_timers()
                if self.elite is not None and not self.is_sinking:
                    self.update_elite_affixes()
                elif self.NAME is IRON_LICH:
                    self.update_lich()

                if self.is_dead and not self.is_corpse and not self.is_fallen:  #Undying: a fallen body is no corpse
                    self.is_corpse = True
                    if self.NAME is DARK_BISHOP and self.is_overkilled:
                        entity_manager.remove_monster_from_the_game(self)
                    else:
                        entity_manager.fix_all_dead_objects_to_pixel_accuracy()
                        if self.NAME is IRON_LICH:
                            entity_manager.drop_item(self, LICH_EYE)
            
            if not self.monster_ai.is_using_ability:
                self.update_animation()
            self.update_render_model()
            self.update_eye_lights()

        elif cutscene_manager.playing_cutscene:
            self.deactivate()
        else:
            self.update_render_model()  #far: a chaser's step moved it
            self.update_eye_lights()

    def update_position(self, vector=None):
        if vector:
            self.map_position = self.map_position[0]+vector[0], self.map_position[1]+vector[1]
        self.update_owned_sprites_position()

    def update_eye_lights(self):
        self.update_own_lights()
        if self.elite is not None and self.is_living and not self.is_sinking and not self.is_vanished():
            #a soft glow in the family colour under a living elite: the tell in dark corridors
            radius, intensity, height = ELITE_AURA_LIGHT
            if self.has_affix(elites.COMMANDER):
                intensity *= COMMANDER_AURA_BOOST
            self.extra_lights = self.extra_lights + [((self.map_position[0], self.map_position[1], radius, height), (*self.elite_tint, intensity))]
            if self.volley_tell_timer > 0:
                #Ettin Volley tell: its hand glows just before the spike ball throw
                radius, intensity, color, height = VOLLEY_TELL_LIGHT
                self.extra_lights = self.extra_lights + [((self.map_position[0], self.map_position[1], radius, height), (*color, intensity))]

    def update_own_lights(self):
        #Iron Lich: eyes glow red towards the aim direction while attacking.
        #Attack index runs 0 -> 2 while charging (eased ramp-up), the spell is cast at 2, then 2 -> 3 (quick fade-out).
        if self.is_sinking:
            radius, intensity, color, height = LAVA_SINK_LIGHT
            #the splash flares once the drop ends (when it starts to burn), then fades while it melts
            melting = self.sink_timer - self.get_lava_melt_start()
            if melting <= 0:
                self.extra_lights = []
                return
            envelope = min(melting / LAVA_MELT_RAMP, 1) * max(1 - melting / LAVA_SINK_DURATION, 0)
            splash_x = self.map_position[0] + self.lava_landing[0]  #on the lava surface where the body landed
            splash_y = self.map_position[1] + self.lava_landing[1]
            self.extra_lights = [((splash_x, splash_y, radius, height), (*color, intensity * envelope))]
            return
        if self.is_dying:
            self.extra_lights = self.get_death_light()
            return
        if self.NAME is DARK_BISHOP:
            self.extra_lights = self.get_bishop_hand_light()
            return
        if self.NAME is not IRON_LICH or not self.is_attacking or not self.is_living:
            self.extra_lights = []
            return

        attack_progress = self.character_attack_index[1]
        if attack_progress < 2:
            envelope = (attack_progress / 2) ** 2
        else:
            envelope = max(1 - (attack_progress - 2) / LICH_EYE_FADE_LENGTH, 0) ** 2
        if envelope <= 0:
            self.extra_lights = []
            return
        intensity = LICH_EYE_LIGHT_INTENSITY * envelope

        angle = math.radians(self.facing_direction * 45)
        forward_x, forward_y = math.cos(angle), math.sin(angle)
        side_x, side_y = -forward_y, forward_x
        self.extra_lights = []
        for side in (-1, 1):
            ground_x = forward_x * LICH_EYE_FORWARD + side_x * LICH_EYE_SPACING * side
            ground_y = forward_y * LICH_EYE_FORWARD + side_y * LICH_EYE_SPACING * side
            eye_x = self.map_position[0] + ground_x
            eye_y = self.map_position[1] + ground_y * GROUND_SQUASH
            self.extra_lights.append(((eye_x, eye_y, LICH_EYE_LIGHT_RADIUS, LICH_EYE_HEIGHT), (*LICH_EYE_LIGHT_COLOR, intensity)))

    def get_bishop_hand_light(self):
        #Dark Bishop tell: a green glow builds in its hands through the wind-up, holds until the volley, then fades
        if not self.is_living:
            return []
        if self.is_preparing_attack:
            envelope = min(self.monster_ai.attack_decision_timer / self.windup, 1) ** 2
        elif self.is_attacking:
            attack_progress = self.character_attack_index[1]
            envelope = 1 if attack_progress < 2 else max(1 - (attack_progress - 2) / LICH_EYE_FADE_LENGTH, 0)
        else:
            return []
        if envelope <= 0:
            return []
        angle = math.radians(self.shown_facing() * 45)  #on the sprite: a Bulwark shows its guard
        hand_x = self.map_position[0] + math.cos(angle) * BISHOP_HAND_FORWARD
        hand_y = self.map_position[1] + math.sin(angle) * BISHOP_HAND_FORWARD * GROUND_SQUASH
        return [((hand_x, hand_y, BISHOP_HAND_LIGHT_RADIUS, BISHOP_HAND_HEIGHT), (*BISHOP_HAND_LIGHT_COLOR, BISHOP_HAND_LIGHT_INTENSITY * envelope))]

    def get_shadow_factor(self):
        if self.is_sinking:
            return 0
        #1 = full shadow; a vaporising overkill (sheet row 9, also after the animation ends, e.g. during the boss
        #cutscene where dead monsters are not removed yet) fades it to 0
        if self.NAME in VAPORIZED_BY_OVERKILL and self.texture_index[1] == 9:
            return max(1 - self.character_overkill_index / VAPORIZE_SHADOW_FRAMES, 0)
        return 1

    def get_death_light(self):
        #Death burst following the death animation: envelope interpolated between the per-frame keys
        if self.NAME not in DEATH_LIGHT_DICT:
            return []
        radius, intensity, color, height, envelope_keys = DEATH_LIGHT_DICT[self.NAME]
        frame = min(max(self.character_death_index, 0), len(envelope_keys) - 1)
        key = int(frame)
        next_key = min(key + 1, len(envelope_keys) - 1)
        envelope = envelope_keys[key] + (envelope_keys[next_key] - envelope_keys[key]) * (frame - key)
        if envelope <= 0:
            return []
        return [((self.map_position[0], self.map_position[1], radius, height), (*color, intensity * envelope))]

    def update_render_model(self):
        self.translation_vector = [self.map_position[0]+self.sink_drift[0],self.map_position[1]+self.sink_drift[1]-self.IMAGE_DISPLAY_CORRECTION,0,0]
        self.model = [self.translation_vector[0], self.translation_vector[1], self.translation_vector[2], 0, 0,0,0,0, self.scale_vector[0],self.scale_vector[1],self.scale_vector[2],0,0,0,0,0]
    
    def update_position_and_detect_collisions(self):
        traveled_distance_x = 0
        traveled_distance_y = 0
        frame_travel_x = self.speed_vector[0] * t_ctrl.dt
        frame_travel_y = self.speed_vector[1] * t_ctrl.dt
        x_travel = self.speed_vector[0]
        y_travel = self.speed_vector[1]

        if abs(x_travel) > 6 and abs(x_travel) > abs(y_travel):
            proportion = y_travel/x_travel
            if x_travel > 0:
                x_travel = 6
            else:
                x_travel = -6
            y_travel = x_travel * proportion
        
        elif abs(y_travel) > 3 and abs(y_travel) > abs(x_travel):
            proportion = x_travel/y_travel
            if y_travel > 0:
                y_travel = 3
            else:
                y_travel = -3
            x_travel = y_travel * proportion
        
        while 1:
            if abs(frame_travel_x) - abs(traveled_distance_x) <= abs(x_travel):
                x_travel = frame_travel_x - traveled_distance_x
            if abs(frame_travel_y) - abs(traveled_distance_y) <= abs(y_travel):
                y_travel = frame_travel_y - traveled_distance_y

            traveled_distance_x += x_travel
            traveled_distance_y += y_travel

            self.map_position = self.map_position[0]+x_travel, self.map_position[1]+y_travel
            self.update_owned_sprites_position()

            self.update_tile_index()

            collision_manager.monster_vs_monster_collision(self)
            collision_manager.character_vs_level_collision(self)
            collision_manager.character_vs_arena_field(self)
            collision_manager.monster_vs_impassable_item_collison(self)
            for projectile in self.direct_proximity_projectiles:
                if projectile.launched_by == PLAYER:
                    collision_manager.projectile_vs_entity_collision(projectile)

            if (not self.is_living and not self.is_knocked_back()) or self.has_collided or (abs(traveled_distance_x) >= abs(frame_travel_x) and abs(traveled_distance_y) >= abs(frame_travel_y)):
                break

        self.has_collided = False

    def update_tile_index(self):
        self.tile_index = util.get_tile_index(self.map_position)
        
        if self.tile_index != self.prevous_tile_index:
            self.previous_tile_position = self.current_tile_position
            self.current_tile_position = entity_manager.level_matrix[self.tile_index[0]][self.tile_index[1]].map_position
            self.refresh_proximity_lists()
            entity_manager.move_entity_in_all_matrices(self, self.prevous_tile_index, self.tile_index)
            self.prevous_tile_index = self.tile_index

    def refresh_proximity_lists(self):
        """Its own 3x3 lists, and the monster lists of the monsters around it."""
        self.direct_proximity_index_matrix = util.get_vicinity_matrix_indices_for_index(self.tile_index)
        self.direct_proximity_collision_tiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix)
        self.direct_proximity_items = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, ITEM)
        self.direct_proximity_projectiles = entity_manager.get_direct_proximity_objects_list(self.direct_proximity_index_matrix, PROJECTILE)
        entity_manager.update_all_nearby_monsters_and_self_direct_proximity_monsters_lists(self.direct_proximity_index_matrix)

    def update_decisions(self):
        if self.is_living and self.is_stunned:
            self.speed_vector = 0,0
            self.is_preparing_attack = False
            if self.is_attacking:
                self.interrupt_attack()
            self.monster_ai.reset_obstacle_avoidance_flags()
            self.monster_ai.end_pathfinding()
            self.stun_timer -= SECONDS_PER_FRAME * t_ctrl.dt
            if self.stun_timer <= 0:
                self.is_stunned = False
                self.stun_timer = 0

        elif self.is_living and self.is_recovering:
            #open after its strike: no moving, attacking or abilities
            self.speed_vector = 0,0
            self.recovery_timer -= SECONDS_PER_FRAME * t_ctrl.dt
            if self.recovery_timer <= 0:
                self.is_recovering = False
                self.recovery_timer = 0

        elif self.is_living:
            
            if not self.weapons[self.selected_weapon].is_ready_to_use and len(self.weapons) > 1:
                self.switch_weapons()

            if entity_manager.hero.is_living and self.monster_ai.is_idle:
                if not self.monster_ai.is_waking_up:
                    if not entity_manager.hero.is_cloaked():  #a cloaked hero is never seen
                        self.monster_ai.increment_los_emmision_timer()
                    self.monster_ai.increment_direction_change_decision_timer()
                else:
                    self.monster_ai.increment_waking_up_timer()

            elif not entity_manager.hero.is_living:
                self.speed_vector = 0,0
                self.monster_ai.increment_direction_change_decision_timer()
                self.monster_ai.reset_obstacle_avoidance_flags()
                self.monster_ai.end_pathfinding()

            elif self.is_far and not arena_manager.holds(self) and not self.is_attacking and not (self.is_preparing_attack and self.weapons[self.selected_weapon].is_ready_to_use and (self.monster_ai.monster_can_melee_attack_player() or self.monster_ai.monster_can_range_attack_player())):
                #far and busy: it finishes what it is in (a strike already started, or a wind-up it can still land), nothing new
                if self.is_preparing_attack:
                    self.is_preparing_attack = False  #a wind-up it can't land: cancelled (as in drop_aggro)
                    self.monster_ai.attack_decision_timer = 0
                self.speed_vector = 0,0

            elif self.flee_timer > 0:
                self.flee_from_hero()  #its Commander died

            elif self.monster_ai.hero_is_hidden():
                self.wander()

            elif self.weapons[self.selected_weapon].is_ready_to_use and not self.monster_ai.is_using_ability and (self.monster_ai.monster_can_melee_attack_player() or self.monster_ai.monster_can_range_attack_player()):
                self.initialize_attack_sequence()
            
            else:
                self.monster_ai.use_ability_if_able()        
                self.start_walking()
                self.increment_make_noise_timer()
        
        elif not self.is_dead:
            self.speed_vector = 0,0
            self.interrupt_attack()
            self.is_in_pain = False
            self.monster_ai.reset_obstacle_avoidance_flags()
            self.monster_ai.end_pathfinding()

            if self.is_overkilled:
                self.is_dying = False

    def update_animation(self):
        if self.is_living:
            self.set_character_animation_direction_indices()
        
        if not self.is_summoned:
            if self.is_living:
                self.character_walk_forward_animation()
                self.texture_index[2] = 0
                if self.NAME is not IRON_LICH:
                    self.texture_index[3] = int(self.character_walk_index[1])
                else:
                    self.texture_index[3] = 0
            
            if self.is_living and self.is_stunned:
                self.texture_index[2] = 1
                self.texture_index[3] = 0

            elif self.is_in_pain and not self.is_attacking:
                self.character_pain_animation()
                self.texture_index[2] = 1
                self.texture_index[3] = 0 

            elif self.is_living and self.is_preparing_attack and self.NAME in WINDUP_POSE:
                self.texture_index[2] = 2  #tell: hold the first attack frame (raised club) through the wind-up
                self.texture_index[3] = 0

            elif self.is_living and self.is_recovering:
                self.texture_index[2] = 2  #open: hold the last attack frame
                self.texture_index[3] = 0 if self.NAME is IRON_LICH else self.character_attack[0] - 1

            elif self.is_attacking:
                self.character_attack_animation()
            
            elif self.is_dying:
                self.character_death_animation()
                self.texture_index[1] = 8
                self.texture_index[2] = 0
                self.texture_index[3] = int(self.character_death_index)


            elif self.is_overkilled:
                self.character_overkill_animation()
                self.texture_index[1] = 9
                self.texture_index[2] = 0
                self.texture_index[3] = int(self.character_overkill_index)
        
        else:
            self.character_summon_animation()
            self.texture_index[2] = 0
            self.texture_index[3] = int(self.character_walk_index[1])

        self.update_texture_no()
    
    def update_texture_no(self):
        self.texture_no[0] = self.texture_layer(self.texture_index[1], self.texture_index[2], self.texture_index[3])

    def texture_layer(self, row, anim, frame):
        """Texture array layer for a sheet row (direction 0-7, death 8, overkill 9), animation type and frame.
        Shared by the sprite and its silhouette shadows (which pick the row the light sees)."""
        if row < 8:
            row_offset = row * monster_sheet_index_map[self.NAME][0]
        elif row == 8:
            row_offset = anim_texture_offset[self.NAME][DEATH_OFFSET]
        elif row == 9:
            row_offset = anim_texture_offset[self.NAME][OVERKILL_OFFSET]

        col_offset = frame

        if anim == 1:
            col_offset += anim_texture_offset[self.NAME][PAIN_OFFSET]
        elif anim == 2:
            col_offset += anim_texture_offset[self.NAME][ATTACK_OFFSET]

        return row_offset + col_offset + char_tex_index_start[self.NAME]

    def update_owned_sprites_position(self):
        for collider in self.entity_colliders:
            collider.tile_index = self.tile_index
            collider.update_position(self.map_position)
    
    def update_abilities(self):
        for ability in self.abilities:
            if self.abilities[ability] and self.abilities[ability].is_usable:
                self.abilities[ability].update()

    #Getters
    def get_monster_ai(self):
        pathfinding_matrix = None
        
        if self.is_flying:
            pathfinding_matrix = level_painter.pathfinding_flying_matrix
        else:
            pathfinding_matrix = level_painter.pathfinding_matrix
        
        return monster_ai.Ai(self, pathfinding_matrix, self.tile_index)

    def get_item_by_name(self, item_name):
        for item in self.items:
            if item.NAME is item_name:
                return item


    def get_weapons_dict(self):
        weapon_names_list = WEAPON_NAMES_DICT[self.NAME]
        weapons_dict = {}

        for weapon_name in weapon_names_list:
            weapon = Item(self.tile_index, weapon_name)
            weapons_dict[weapon_name] = weapon

        return weapons_dict

    def get_abilities_dict(self):
        abilities_dict = {}

        for ability_name in self.ability_names:
            abilities_dict[ability_name] = Ability(self, ability_name)

        return abilities_dict

    #Animations
    def character_pain_animation(self):
        self.character_pain_timer += 0.05 * t_ctrl.dt
        if self.character_pain_timer >= 1:
            self.is_in_pain = False
            self.character_pain_timer = 0

    def character_death_animation(self):
        self.character_death_index += 0.1 * t_ctrl.dt
        if self.character_death_index >= self.character_death-1:
            self.character_death_index = self.character_death-1
            self.is_dying = False
            self.is_dead = True

    def character_overkill_animation(self):
        self.character_overkill_index += 0.1 * t_ctrl.dt
        if self.character_overkill_index >= self.character_overkill-1:
            self.character_overkill_index = self.character_overkill-1
            self.is_overkilled = False
            self.is_dead = True     

    def character_walk_forward_animation(self):
        if self.speed_vector[0] != 0 or self.speed_vector[1] != 0:
            self.character_walk_index[1] += 0.1 * t_ctrl.dt
            if self.character_walk_index[1] >= self.character_walk[0]:
                self.character_walk_index[1] = 0

    def character_attack_animation(self):
        if self.character_attack_index[1] == 0:
            sound_player.play_monster_atk_prep_sound(self.NAME)
        
        weapon = self.weapons[self.selected_weapon]
        self.character_attack_index[1] += 0.02 * weapon.attack_speed * t_ctrl.dt
        self.texture_index[2] = 2
        if self.NAME is not IRON_LICH:
            self.texture_index[3] = int(self.character_attack_index[1])
        else:
            self.texture_index[3] = 0

        if self.character_attack_index[1] >= 3:
            self.interrupt_attack()
            self.is_recovering = True
            self.recovery_timer = self.recovery_time
            if self.has_affix(elites.APPRENTICE):
                self.rotate_to_ready_weapon()
        else: 
            if self.character_attack_index[1] >= 2 and weapon.chainfire > 0:
                if weapon.chainfire_cooldown >= weapon.chainfire_cooldown_limit:
                    if self.weapons[self.selected_weapon].attack_type is MELEE:
                        combat_manager.attack_player_with_melee_attack(self, weapon)
                    elif self.weapons[self.selected_weapon].attack_type is RANGED:
                        fan = ()
                        if self.has_affix(elites.VOLLEY) and weapon.NAME is BISHOP_MAGIC_MISSILE and weapon.chainfire == weapon.base_chainfire:
                            fan = VOLLEY_FAN[self.affix_rank(elites.VOLLEY)]  #the first missile of the volley fans out
                        combat_manager.attack_player_with_ranged_attack(self, weapon, fan)
                    weapon.chainfire_cooldown = 0
                    weapon.chainfire -= 1
                else:
                    weapon.increment_chainfire_cooldown()
                
                self.character_attack_index[1] = 2
                if self.NAME is not IRON_LICH:
                    self.texture_index[3] = int(self.character_attack_index[1])
                else:
                    self.texture_index[3] = 0

    def character_summon_animation(self):
        self.color[3] = (self.summon_flash_timer/self.summon_flash_timer_limit)
        
        self.summon_flash_timer += 0.02 * t_ctrl.dt
        self.summon_flash_index = (self.summon_flash_frames-1)*self.summon_flash_timer/self.summon_flash_timer_limit
        if self.summon_flash_timer >= self.summon_flash_timer_limit:
            self.is_summoned = False

    def set_character_animation_direction_indices(self):
        shown = self.shown_facing()
        for sector in SECTORS:
            if sector == shown:
                self.texture_index[1] = sector
                self.character_walk_index[0] = sector
                self.character_attack_index[0] = sector
                self.character_pain_index = sector           

    #Walking functions
    def wander(self):
        """Lost track of the hero (searching, see entity_manager.drop_all_aggro) or the hero is cloaked: walk on in random
        directions, with no pathfinding, abilities or attacks. Once the cloak is gone, sight wakes a searching monster
        again (emit_los_particle_and_wake_up_if_player_is_seen) and it chases as usual."""
        if self.monster_ai.is_waking_up:
            self.speed_vector = 0,0  #it has spotted the hero: a short beat, then it turns and chases
            self.monster_ai.increment_waking_up_timer()
            return
        if self.monster_ai.is_using_ability:
            return  #an ability started before the hero vanished (e.g. a teleport blur) owns the movement until it ends
        if not entity_manager.hero.is_cloaked():
            self.monster_ai.increment_los_emmision_timer()
        self.monster_ai.increment_direction_change_decision_timer()
        self.set_speed_vector()
        self.increment_make_noise_timer()

    def drop_aggro(self):
        """The hero drank the invisibility elixir: cancel the wind-up and attack and stop chasing. A monster that was
        awake starts searching (it wanders); an idle one stays idle and stops waking up."""
        self.is_preparing_attack = False
        self.monster_ai.attack_decision_timer = 0
        if self.is_attacking:
            self.interrupt_attack()
        if self.monster_ai.is_idle:
            #no path or avoidance to drop; resetting them would set is_roaming, and an idle monster with is_roaming
            #turns far more often (increment_direction_change_decision_timer), sweeping its sight cone
            self.monster_ai.is_waking_up = False
            self.monster_ai.waking_up_timer = 0
        else:
            self.monster_ai.end_pathfinding()
            self.monster_ai.reset_obstacle_avoidance_flags()
            self.monster_ai.is_searching = True

    def start_walking(self):
        if not self.monster_ai.is_using_ability:
            if not self.monster_ai.is_following_path and not self.monster_ai.is_path_finding:
                self.monster_ai.keep_chase_on_hero()
                self.monster_ai.increment_direction_change_decision_timer()
                self.monster_ai.increment_pathfinding_prepare_timer()
                self.set_speed_vector()
            
            else:
                self.use_pathfinding_logic()

    def use_pathfinding_logic(self):
        if self.monster_ai.is_path_finding and not self.monster_ai.is_following_path:
            if arena_manager.is_shut_out(self):
                #the hero is sealed in an arena: A* would search the whole floor for nothing
                self.monster_ai.end_pathfinding()
                return
            self.monster_ai.pathfinder.monster_tile_index = self.prevous_tile_index
            self.monster_ai.pathfinder.create_path()
            if not self.monster_ai.pathfinder.path:
                #no route (e.g. knocked into a dead end): drop pathfinding and walk on with obstacle avoidance
                self.monster_ai.end_pathfinding()
                return
            self.monster_ai.next_tile_pos_x = entity_manager.level_matrix[self.monster_ai.pathfinder.path[0][1]][self.monster_ai.pathfinder.path[0][0]].map_position[0]
            self.monster_ai.next_tile_pos_y = entity_manager.level_matrix[self.monster_ai.pathfinder.path[0][1]][self.monster_ai.pathfinder.path[0][0]].map_position[1]
            self.monster_ai.is_path_finding = False
            self.monster_ai.is_following_path = True
        
        elif self.monster_ai.is_following_path and len(self.monster_ai.pathfinder.path) != 0:
            self.monster_ai.change_to_next_point_direction()

    def set_speed_vector(self):
        if self.is_in_pain or self.is_recovering:
            self.speed_vector = 0,0  #pain staggers, recovery holds still
            return
        if self.is_living and not self.is_preparing_attack and not self.is_attacking:
            if self.facing_direction == SECTOR_E:
                self.speed_vector = self.speed,0
            elif self.facing_direction == SECTOR_NE:
                self.speed_vector = 0.7*self.speed,0.41*self.speed
            elif self.facing_direction == SECTOR_N:
                self.speed_vector = 0,0.55*self.speed
            elif self.facing_direction == SECTOR_NW:
                self.speed_vector = -0.7*self.speed,0.41*self.speed
            elif self.facing_direction == SECTOR_W:
                self.speed_vector = -self.speed,0
            elif self.facing_direction == SECTOR_SW:
                self.speed_vector = -0.7*self.speed,-0.41*self.speed
            elif self.facing_direction == SECTOR_S:
                self.speed_vector = 0,-0.55*self.speed
            elif self.facing_direction == SECTOR_SE:
                self.speed_vector = 0.7*self.speed,-0.41*self.speed
            
    #Combat functions
    def initialize_attack_sequence(self):
        self.speed_vector = 0,0
                
        if not self.is_preparing_attack and not self.is_attacking:
            self.is_preparing_attack = True
            self.facing_direction = util.get_facing_direction(self.map_position,entity_manager.hero.map_position)
            self.monster_ai.reset_obstacle_avoidance_flags()
            self.monster_ai.end_pathfinding()

        elif self.is_preparing_attack:
            self.monster_ai.increment_attack_decision_timer()
        
        if self.is_attacking and self.is_in_pain and self.attack_can_be_interrupted and self.attack_interupted():
                self.interrupt_attack()

    def take_damage(self, damage, with_feedback=True, heavy=False, stagger=True, kind=None, direction=None):
        """stagger=False (black hole bites): the damage, wake-up and death, but no pain state, stop or pain sound.
        kind: a DMG_* constant (what the hit is); direction: map-space vector from its source to this monster (None:
        no direction, e.g. its own slam into a wall). Both are read by the elite affixes."""
        if self.is_sinking:
            return  #already going under in the lava: out of the fight
        if self.is_fallen:
            if kind == DMG_AUTO_KILL:
                #the win auto-kill ends a fallen Undying for good: counted (no rewards or death affixes), stays down
                self.auto_killed = True
                self.is_fallen = False
                self.count_kill()
            return  #Undying down: no damage, overkill or push until it rises
        if kind == DMG_AUTO_KILL:
            #the win auto-kill reaches everything: back into the world from a blink or a phase
            self.blink_timer = 0
            if self.is_phased:
                self.set_phased(False)
            self.color[3] = 1
        if self.is_untargetable():
            return  #Blinker vanished or Phasing intangible: nothing lands
        if self.phase_invulnerable > 0 and kind != DMG_AUTO_KILL:
            return  #Iron Lich phase transition
        if not self.is_summoned:
            self.auto_killed = kind == DMG_AUTO_KILL
            if (self.elite is not None or self.ward_charges > 0) and not self.auto_killed and self.elite_blocks_hit(damage, kind, direction, with_feedback, heavy):
                return  #Bulwark front or a Warded charge took it
            if self.is_recovering:
                damage = damage * RECOVERY_DAMAGE_MULT  #punished while open after its strike
            self.health -= damage
            if with_feedback:
                feedback.monster_hit(self, killed=self.health <= 0, heavy=heavy)
            
            if self.monster_ai.is_idle or (self.monster_ai.is_searching and not entity_manager.hero.is_cloaked()):
                self.monster_ai.is_waking_up = True  #a searching monster hit by a visible hero chases again

            if self.health > 0:
                if self.NAME is IRON_LICH:
                    self.check_lich_phase()
                if self.elite is not None or self.NAME is IRON_LICH:
                    self.on_elite_hit(kind)
                if not stagger or self.has_affix(elites.SWIFT) or self.is_vanished():
                    return  #Swift: never staggered by hits
                self.is_in_pain = True
                self.speed_vector = 0,0  #stagger at once: a path-following monster only refreshes its speed every ~25 frames
                if random.choice(range(4)) == 0:
                    sound_player.play_monster_pain_sound(self.NAME)
            else:
                sound_player.stop_monster_pain_sound(self.NAME)
                if self.can_fall(kind):
                    self.fall()  #Undying: the first death doesn't count
                    return
                self.count_kill()
                if not self.is_dying:
                    sound_player.play_monster_death_sound(self.NAME)
                    self.is_living = False
                    self.is_in_pain = False
                    self.is_dying = True
                
                if -(self.maxhealth//2) >= self.health:
                    sound_player.stop_monster_death_sound(self.NAME)
                    if not self.is_overkilled:
                        sound_player.play_monster_overkill_sound(self.NAME)
                    
                    self.is_living = False
                    self.is_in_pain = False
                    self.is_dying = False
                    self.is_overkilled = True

    def count_kill(self):
        """Add this monster to the run's kills, once, whatever killed it (player damage, lava, the win auto-kill)."""
        if not self.kill_counted:
            self.kill_counted = True
            pays = self.elite_pays_rewards()
            run_state.record_kill(self.NAME, self.elite.tier if pays else 0)
            if pays and not self.is_sinking:
                self.grant_elite_rewards()  #a lava kill still pays the score, but a drop would land in the lava
            if self.elite is not None and not self.auto_killed:
                self.trigger_death_affixes()

    def elite_pays_rewards(self):
        """An elite pays out when it was not summoned (by an ability) and not removed by the win auto-kill."""
        return self.elite is not None and self.summoned_by is None and not self.auto_killed

    def grant_elite_rewards(self):
        """Gold (ELITE_GOLD_PER_TIER x tier, the greed idol applies) and from ELITE_CONSUMABLE_MIN_TIER a random shop
        consumable, dropped at the body."""
        entity_manager.drop_item(self, GOLD_COINS, quantity=ELITE_GOLD_PER_TIER * self.elite.tier)
        if self.elite.tier >= ELITE_CONSUMABLE_MIN_TIER:
            entity_manager.drop_item(self, random.choice(CONSUMABLES), offset=ELITE_CONSUMABLE_DROP_OFFSET)

    def interrupt_attack(self):
        self.is_attacking = False
        self.character_attack_index[1] = 0
        self.texture_index[2] = 0
        self.texture_index[3] = 0
        self.weapons[self.selected_weapon].is_ready_to_use = False

    def attack_interupted(self):
        if random.choice(range(1,101)) <= self.attack_interruption_chance:
            return True
        self.is_in_pain = False
        self.attack_can_be_interrupted = False
        return False
    
    def emit_los_particle_and_wake_up_if_player_is_seen(self):
        if util.monster_has_line_of_sight(self.map_position):
            hero_sector = util.get_facing_direction(self.map_position,entity_manager.hero.map_position)

            if self.monster_ai.is_idle or self.monster_ai.is_searching:  #searching: the hero has to be seen again
                if self.facing_direction+1 == 8 and hero_sector in [7,0,1]:
                    self.monster_ai.direction_change_decision_timer_limit = 50
                    self.monster_ai.is_waking_up = True
                
                elif self.facing_direction+2 == 8 and hero_sector in [6,7,0]:
                    self.monster_ai.direction_change_decision_timer_limit = 50
                    self.monster_ai.is_waking_up = True
                
                elif hero_sector in [self.facing_direction-1,self.facing_direction,self.facing_direction+1]:
                    self.monster_ai.direction_change_decision_timer_limit = 50
                    self.monster_ai.is_waking_up = True

    def increment_all_weapons_cooldown(self):
        for weapon_name in self.weapons:
            weapon = self.weapons[weapon_name]
            if weapon and not weapon.is_ready_to_use:
                if self.commanded_timer > 0:
                    weapon.use_cooldown += 0.01667 * t_ctrl.dt * (COMMANDED_MULT - 1)  #a Commander's pack recovers faster
                weapon.increment_item_cooldown_timer()

    def rotate_to_ready_weapon(self):
        """Lich's apprentice: after an attack, take the other weapon if it is ready. switch_weapons alone only swaps
        when the current one is still cooling down, and the Ettin's mace (0.4 s) is ready again before its recovery
        (0.6 s) ends, so the spell would never be picked."""
        for weapon_name, weapon in self.weapons.items():
            if weapon_name != self.selected_weapon and weapon.is_ready_to_use:
                self.selected_weapon = weapon_name
                return

    def switch_weapons(self):
        smallest_eta_use = None
        smallest_eta_use_weap_name = None

        for weapon_name in self.weapons:
            weapon = self.weapons[weapon_name]
            eta_use = weapon.use_cooldown_limit - weapon.use_cooldown
            
            if weapon.is_ready_to_use:
                smallest_eta_use = 0
                smallest_eta_use_weap_name = weapon_name

            elif smallest_eta_use == None or smallest_eta_use > eta_use:
                smallest_eta_use = eta_use
                smallest_eta_use_weap_name = weapon_name

        self.selected_weapon = smallest_eta_use_weap_name

    #Knockback, stun, lava sink
    def apply_knockback(self, direction, distance, heavy=False, chain=0):
        """Push the monster along a map-space direction (any length) by `distance` ground px, scaled by its resistance.
        Light pushes leave a running attack alone; heavy launches cancel it and can slam into walls, monsters or lava.
        A monster the hit just killed (dying or overkilled) still flies: its body slides during the death animation.
        chain: thunder stone links left (a heavy flier hitting a monster launches it heavily with chain - 1)."""
        if self.is_summoned or self.is_sinking or self.is_dead or self.has_affix(elites.ANCHORED) or self.is_untargetable():
            return  #Anchored: never moved by hits; vanished or intangible: nothing to push
        ground_x = direction[0]
        ground_y = direction[1] / GROUND_SQUASH
        length = math.hypot(ground_x, ground_y)
        if length == 0:
            return
        distance *= self.knockback_resistance
        duration = HEAVY_KNOCKBACK_DURATION if heavy else LIGHT_KNOCKBACK_DURATION
        initial_speed = 2 * distance / (duration * 60)  #linear decay to 0 covers `distance` over `duration`
        self.knockback_vector = ground_x / length * initial_speed, ground_y / length * initial_speed * GROUND_SQUASH
        self.knockback_duration = duration
        self.knockback_timer = duration
        self.knockback_heavy = heavy and self.is_stunnable()
        self.knockback_chain = chain if self.knockback_heavy else 0
        if self.knockback_heavy:
            self.is_preparing_attack = False
            self.monster_ai.attack_decision_timer = 0
            if self.is_attacking:
                self.interrupt_attack()
        self.monster_ai.reset_obstacle_avoidance_flags()
        self.monster_ai.end_pathfinding()

    def update_knockback(self):
        decay = self.knockback_timer / self.knockback_duration
        self.speed_vector = self.knockback_vector[0] * decay, self.knockback_vector[1] * decay
        self.update_position_and_detect_collisions()
        self.speed_vector = 0,0
        self.knockback_timer -= SECONDS_PER_FRAME * t_ctrl.dt
        if self.knockback_timer <= 0:
            self.end_knockback()

    def end_knockback(self):
        self.knockback_timer = 0
        self.knockback_heavy = False
        self.knockback_chain = 0
        self.speed_vector = 0,0

    #Black hole
    def apply_black_hole_pull(self, vector):
        """Called by an open black hole every frame: drift along a map-space vector (px per frame), scaled by the
        knockback resistance, on top of the monster's own movement (it still walks, attacks and casts)."""
        if self.is_summoned or self.is_sinking or self.is_dead or not self.is_living or self.has_affix(elites.ANCHORED) or self.is_untargetable():
            return
        resistance = self.knockback_resistance
        self.bh_pull_vector = vector[0] * resistance, vector[1] * resistance
        self.bh_held_timer = BLACK_HOLE_HOLD_REFRESH

    def update_black_hole_pull(self):
        """One drift step towards the hole through the normal collision (walls and monsters stop it, as in update_knockback).
        The monster's own speed_vector (set by its AI last frame) is kept for its walking step that follows."""
        own_speed = self.speed_vector
        self.speed_vector = self.bh_pull_vector
        self.update_position_and_detect_collisions()
        self.speed_vector = own_speed
        self.bh_held_timer -= SECONDS_PER_FRAME * t_ctrl.dt
        if self.bh_held_timer <= 0:
            self.release_black_hole()

    def release_black_hole(self):
        self.bh_held_timer = 0
        self.bh_pull_vector = 0,0

    def is_held_by_black_hole(self):
        return self.bh_held_timer > 0

    def is_knocked_back(self):
        return self.knockback_timer > 0

    def is_stunnable(self):
        return self.stunnable

    def stun(self, seconds=STUN_DURATION):
        if not self.is_stunnable() or not self.is_living or self.is_untargetable():
            return  #Blinker vanished or Phasing intangible: the slam's stun misses too
        if not self.is_stunned:
            entity_manager.hero.followup_used = False  #a new stun earns a new swap follow-up
        self.is_stunned = True
        self.stun_timer = max(self.stun_timer, seconds)
        self.is_recovering = False
        self.is_preparing_attack = False
        self.monster_ai.attack_decision_timer = 0
        if self.is_attacking:
            self.interrupt_attack()

    def slam(self):
        """Heavy launch ended against a wall or another monster: damage, stun, stop."""
        self.end_knockback()
        sound_player.play_slam_impact_sound()
        self.take_damage(SLAM_DAMAGE, heavy=True, kind=DMG_SLAM)
        self.stun()
        self.slam_blast()

    def slam_blast(self):
        """Slam blast card: every slam (any heavy launch ending against a wall or a monster) sends out a ground
        shockwave. The slammed monster takes the blast too; every other monster in a SLAM_BLAST_RADIUS ellipse takes
        it, is stunned and is pushed lightly outward. A light push never slams, so blasts never chain; a monster
        still flying from its own heavy launch is not pushed (that would cut its launch short). Never the hero."""
        blast = entity_manager.hero.stats.get("slam_blast")
        if blast <= 0:
            return
        entity_manager.effect_list.append(Effect(self.tile_index, SLAM_EFF, self.map_position))
        sound_player.play_slam_blast_sound()
        self.take_damage(blast, with_feedback=False, kind=DMG_SLAM)  #the slam itself already flashed heavy
        rx, ry = SLAM_BLAST_RADIUS
        for monster in list(entity_manager.all_monsters):
            if monster is self or not monster.is_living or monster.is_summoned or monster.is_sinking or monster.is_dead:
                continue
            offset_x = monster.map_position[0] - self.map_position[0]
            offset_y = monster.map_position[1] - self.map_position[1]
            if (offset_x / rx) ** 2 + (offset_y / ry) ** 2 > 1:
                continue
            monster.take_damage(blast, kind=DMG_SLAM, direction=(offset_x, offset_y))
            if not monster.is_living:
                continue
            monster.stun()
            if not (monster.knockback_heavy and monster.knockback_timer > 0):
                if offset_x == 0 and offset_y == 0:
                    angle = random.uniform(0, 2 * math.pi)
                    offset_x, offset_y = math.cos(angle), math.sin(angle) * GROUND_SQUASH
                monster.apply_knockback((offset_x, offset_y), LIGHT_KNOCKBACK_PX)

    def can_sink_in_lava(self):
        return self.knockback_heavy and FLYING not in self.abilities and not self.is_sinking and not self.has_affix(elites.ANCHORED)

    def start_lava_sink(self, lava_tile):
        """Launched onto lava: the body first slides off the bank onto a whole lava tile (render offset; the collider
        stops it at the lava's edge), then sinks."""
        target = self.get_lava_landing_tile(lava_tile).map_position
        self.lava_fall_offset = target[0] - self.map_position[0], target[1] - self.map_position[1]
        self.lava_fall_duration = LAVA_FALL_MIN_DURATION + math.hypot(*self.lava_fall_offset) / LAVA_FALL_SPEED
        self.end_knockback()
        if self.is_phased:
            self.set_phased(False)  #sinks fully visible
        self.is_sinking = True
        self.sink_timer = 0
        self.can_collide = False
        self.can_collide_with_player = False
        self.count_kill()
        self.is_living = False
        self.is_dying = False       #the sink is its own final state: death/overkill animations freeze on the current frame
        self.is_overkilled = False
        self.is_in_pain = False
        self.is_stunned = False
        self.is_preparing_attack = False
        if self.is_attacking:
            self.interrupt_attack()
        self.monster_ai.reset_obstacle_avoidance_flags()
        self.monster_ai.end_pathfinding()
        sound_player.play_monster_overkill_sound(self.NAME)
        feedback.hit_stop(feedback.HITSTOP_KILL_MS)
        feedback.shake(feedback.SHAKE_KILL)

    def get_lava_landing_tile(self, touched_tile):
        """The lava tile the body lands in: nearby, ahead along its flight, preferring interior tiles (lava on all 8
        sides) whose whole surface is lava; the touched tile if nothing better is found."""
        level = entity_manager.level_matrix
        rows, cols = len(level), len(level[0])
        row0, col0 = touched_tile.tile_index
        direction = self.knockback_vector

        #only lava reachable from the touched tile through lava (4-connected flood fill within the search box), so the
        #body never slides over a wall or bank into a neighbouring pool
        connected = {(row0, col0)}
        frontier = [(row0, col0)]
        while frontier:
            row, col = frontier.pop()
            for next_row, next_col in ((row - 1, col), (row + 1, col), (row, col - 1), (row, col + 1)):
                if ((next_row, next_col) in connected or abs(next_row - row0) > LAVA_FALL_SEARCH or abs(next_col - col0) > LAVA_FALL_SEARCH
                        or not (1 <= next_row < rows - 1 and 1 <= next_col < cols - 1) or level[next_row][next_col].TYPE != LAVA):
                    continue
                connected.add((next_row, next_col))
                frontier.append((next_row, next_col))

        best, best_score = touched_tile, None
        for row, col in connected:
            tile = level[row][col]
            dx = tile.map_position[0] - self.map_position[0]
            dy = (tile.map_position[1] - self.map_position[1]) / GROUND_SQUASH
            if dx * direction[0] + dy * direction[1] / GROUND_SQUASH < 0:
                continue  #behind the body: it would slide back towards the hero
            interior = all(level[row + r][col + c].TYPE == LAVA for r in (-1, 0, 1) for c in (-1, 0, 1))
            score = math.hypot(dx, dy) - (1000 if interior else 0)
            if best_score is None or score < best_score:
                best, best_score = tile, score
        return best

    def get_lava_melt_start(self):
        #burning starts when the body lands: the drop ends with the slide
        return self.lava_fall_duration

    def update_lava_sink(self):
        self.sink_timer += SECONDS_PER_FRAME * t_ctrl.dt
        fall = min(self.sink_timer / self.lava_fall_duration, 1)
        fall = 1 - (1 - fall) ** 2  #ease out: it slows down as it lands in the lava
        self.lava_landing = self.lava_fall_offset[0] * fall, self.lava_fall_offset[1] * fall  #where the body lands on the lava
        #from the moment it crosses the lava border: a quick drop while it slides on, then (once dropped and landed) melting
        #while it slowly goes under. The lava surface stays at its feet line; depth is how far the body is below it, as a
        #fraction of the quad
        quad = self.scale_vector[1]
        feet = self.IMAGE_DISPLAY_CORRECTION / quad
        drop = min(self.sink_timer / self.lava_fall_duration, 1) ** 2  #falls with gravity, lands as the slide ends
        melting = max(self.sink_timer - self.get_lava_melt_start(), 0)
        progress = min(melting / LAVA_SINK_DURATION, 1)
        drop_depth = LAVA_DROP_PX / quad
        depth = drop_depth * drop + progress ** 1.6 * (1 - feet - drop_depth)  #at 1 - feet the quad top is under
        melt = min(melting / LAVA_MELT_RAMP, 1)
        self.sink_drift = self.lava_landing[0], self.lava_landing[1] - depth * quad
        self.shader_effect = [depth, feet, melt, LAVA_SINK_EFFECT]
        if progress >= 1:
            self.is_sinking = False
            self.is_dead = True
            self.is_corpse = True
            self.is_overkilled = True
            self.shader_effect = [0, 0, 0, 0]
            self.extra_lights = []
            entity_manager.remove_monster_from_the_game(self)

    #Elite
    def has_affix(self, affix):
        return self.elite is not None and affix in self.elite.affixes

    def affix_rank(self, affix):
        """The affix's rank (1-3), or 0 if this monster doesn't have it."""
        return self.elite.affixes.get(affix, 0) if self.elite is not None else 0

    def elite_text(self):
        """Console text, e.g. 'T3 Swift Ettin (swift 2)'; the plain name for a normal monster."""
        return self.elite.describe(self.NAME) if self.elite is not None else self.NAME

    def set_elite_scale(self, scale):
        """Resize the sprite keeping its feet on the ground (the feet offset grows with the quad)."""
        self.elite_scale = scale
        self.IMAGE_DISPLAY_CORRECTION = MONSTER_IMAGE_DISPLAY_CORRECTION[self.NAME] * scale
        self.scale_vector = [QUAD_SIZE * scale, QUAD_SIZE * scale, 1, 0]

    def apply_elite_stats(self):
        """Construction-time affix stats (end of __init__)."""
        if self.elite is None:
            return
        rank = self.affix_rank(elites.SWIFT)
        if rank:
            self.speed *= SWIFT_SPEED_MULT[rank - 1]
            self.windup *= SWIFT_WINDUP_MULT[rank - 1]
        if self.has_affix(elites.ANCHORED):
            self.knockback_resistance = 0
            self.stunnable = False
        if self.has_affix(elites.VOLLEY) and self.NAME is ETTIN:
            self.volley_weapon = Item(self.tile_index, SPIKE_BALL_SPELL)  #the Lich's spike ball, thrown at mid range
        rank = self.affix_rank(elites.WARDED)
        if rank:
            self.ward_charges_max = self.ward_charges = WARD_CHARGES_BY_RANK[rank - 1]
        if self.has_affix(elites.APPRENTICE):
            #Lich's apprentice: a second weapon from the Lich's spells; switch_weapons rotates the two by readiness
            spell = RED_ORB_SPELL if self.NAME is DARK_BISHOP else SPIKE_BALL_SPELL
            self.weapons[spell] = Item(self.tile_index, spell)

    def get_ward_bubble(self):
        """(width, height, centre lift) of its ward bubble, scaled with the sprite."""
        width, height, lift = WARD_BUBBLE.get(self.NAME, WARD_BUBBLE[ETTIN])
        return width * self.elite_scale, height * self.elite_scale, lift * self.elite_scale

    def update_elite_affixes(self):
        """Per-frame affix behaviour (Monster.update, outside the summon animation and the lava sink)."""
        seconds = SECONDS_PER_FRAME * t_ctrl.dt
        if self.is_fallen:
            self.fall_timer -= seconds
            if self.fall_timer <= 0:
                self.rise()
            return
        self.update_defense_affixes(seconds)
        if self.has_affix(elites.COMMANDER) and self.is_living:
            self.commander_scan -= seconds
            if self.commander_scan <= 0:
                self.commander_scan = COMMANDER_SCAN_SECONDS
                for monster in self.pack_around():
                    if monster.elite is None:
                        monster.commanded_timer = COMMANDED_SECONDS
        if self.has_affix(elites.BLINKER):
            self.update_blink(seconds)
        if self.has_affix(elites.PHASING):
            self.update_phasing(seconds)
        if self.volley_weapon is not None:
            self.update_volley_throw(seconds)
        if self.has_affix(elites.SWIFT):
            self.update_swift_trail()

    def heal(self, amount):
        self.health = min(self.health + amount, self.maxhealth)

    #Pack
    def update_pack_timers(self):
        """Any monster: a Commander's boost and the flight after its death wear off; the speed follows the boost."""
        seconds = SECONDS_PER_FRAME * t_ctrl.dt
        if self.commanded_timer > 0:
            self.commanded_timer -= seconds
        if self.flee_timer > 0:
            self.flee_timer -= seconds
        self.speed = self.base_speed * (COMMANDED_MULT if self.commanded_timer > 0 else 1)

    def pack_around(self):
        """Living monsters (not this one, not mid-summon) within COMMANDER_RADIUS."""
        return [monster for monster in entity_manager.all_monsters
                if monster is not self and monster.is_living and not monster.is_summoned
                and util.get_absolute_distance(self.map_position, monster.map_position) <= COMMANDER_RADIUS]

    def flee_from_hero(self):
        """Run straight away from the hero, no attacks (the Commander that drove it died)."""
        self.is_preparing_attack = False
        self.monster_ai.attack_decision_timer = 0
        if self.is_attacking:
            self.interrupt_attack()
        self.monster_ai.end_pathfinding()
        self.monster_ai.reset_obstacle_avoidance_flags()
        self.facing_direction = util.get_facing_direction(entity_manager.hero.map_position, self.map_position)
        self.set_speed_vector()

    def live_summon_count(self):
        return sum(1 for monster in entity_manager.all_monsters if monster.summoned_by is self and (monster.is_living or monster.is_fallen))

    #Death affixes
    def trigger_death_affixes(self):
        """On its final death (count_kill), never on the win auto-kill. A lava sink only breaks up the pack."""
        if self.has_affix(elites.COMMANDER):
            for monster in self.pack_around():
                monster.flee_timer = COMMANDER_FLEE_SECONDS
        if self.is_sinking:
            return
        rank = self.affix_rank(elites.VOLATILE)
        if rank:
            entity_manager.register_volatile_blast(self, VOLATILE_DAMAGE[rank - 1], VOLATILE_RADIUS, VOLATILE_FUSE)
        if self.has_affix(elites.SPLINTER):
            entity_manager.launch_shard_ring(self.map_position, self.tile_index, SPLINTER_SHARDS, MONSTER, SPLINTER_SHARD_DAMAGE * self.damage_mult)

    #Undying
    def can_fall(self, kind):
        """The first death of an Undying elite, unless it is an overkill (a vaporise) or the win auto-kill."""
        return (self.has_affix(elites.UNDYING) and not self.undying_used and kind != DMG_AUTO_KILL
                and self.health > -(self.maxhealth // 2))

    def fall(self):
        """Down for UNDYING_FALL_SECONDS (the death animation plays): not living, not hittable, not counted."""
        self.is_fallen = True
        self.undying_used = True
        self.can_collide = False  #not collidable while down (activate keeps it off)
        self.can_collide_with_player = False
        if self.shader_effect[3] == DASH_TRAIL_EFFECT:
            self.shader_effect = [0, 0, 0, 0]  #Swift: no trail on the body while it lies there
        self.fall_timer = UNDYING_FALL_SECONDS
        sound_player.play_monster_death_sound(self.NAME)
        self.is_living = False
        self.is_in_pain = False
        self.is_dying = True
        self.character_death_index = 0
        self.is_preparing_attack = False
        self.monster_ai.attack_decision_timer = 0
        if self.is_attacking:
            self.interrupt_attack()
        self.end_knockback()
        self.release_black_hole()

    def rise(self):
        """Back up at half health; the next death is a normal one."""
        self.is_fallen = False
        self.fall_timer = 0
        self.health = self.maxhealth / 2
        self.is_living = True
        self.is_dying = False
        self.can_collide = True
        self.can_collide_with_player = True
        self.is_dead = False
        self.is_overkilled = False
        self.character_death_index = 0
        self.texture_index[1] = self.facing_direction
        entity_manager.effect_list.append(Effect(self.tile_index, SUMMON_EFF, self.map_position))
        sound_player.portal_open_sound.play()
        self.monster_ai.is_waking_up = self.monster_ai.is_idle

    def elite_blocks_hit(self, damage, kind, direction, with_feedback, heavy):
        """Thorns answers every melee hit; then Bulwark (front) and Warded (charges) may stop the hit. True = blocked."""
        rank = self.affix_rank(elites.THORNS)
        if rank and kind == DMG_MELEE and entity_manager.hero.is_living:
            entity_manager.hero.take_damage(THORNS_DAMAGE[rank - 1], from_monster=True)  #the hero's ward absorbs it
        if self.has_affix(elites.WARDED):
            self.ward_peace = 0  #any hit attempt restarts the recharge wait
        if self.has_affix(elites.BULWARK) and kind in BULWARK_BLOCKED and direction is not None and self.hit_from_front(direction):
            self.block_flash = 1.0
            sound_player.play_ward_absorb_sound()
            return True
        if self.ward_charges > 0 and damage > 0:
            self.ward_charges -= 1
            self.ward_flash = 1.0
            sound_player.play_ward_absorb_sound()
            if with_feedback:
                feedback.monster_hit(self, killed=False, heavy=heavy)
            return True
        return False

    def hit_from_front(self, direction):
        """The hit's source (back along direction) lies in the facing sector or one either side."""
        if direction[0] == 0 and direction[1] == 0:
            return False
        source = self.map_position[0] - direction[0], self.map_position[1] - direction[1]
        sector = util.get_facing_direction(self.map_position, source)
        return (sector - self.guard_facing) % 8 in (0, 1, 7)

    def shown_facing(self):
        """The sector the sprite faces: a Bulwark shows its slow-turning guard, everyone else the facing."""
        return self.guard_facing if self.has_affix(elites.BULWARK) else self.facing_direction

    def guard_is_turning(self):
        """Bulwark: its guard (and sprite) hasn't come round to the facing yet; the attack wind-up waits for it."""
        return self.has_affix(elites.BULWARK) and self.guard_facing != self.facing_direction

    def turn_guard(self, seconds):
        """Bulwark: the guard swings toward the facing one sector at a time, the shorter way round."""
        if self.guard_facing == self.facing_direction:
            self.guard_turn_timer = 0
            return
        self.guard_turn_timer += seconds
        if self.guard_turn_timer >= BULWARK_TURN_SECONDS:
            self.guard_turn_timer -= BULWARK_TURN_SECONDS
            step = 1 if (self.facing_direction - self.guard_facing) % 8 <= 4 else -1
            self.guard_facing = (self.guard_facing + step) % 8

    def update_defense_affixes(self, seconds):
        if self.has_affix(elites.BULWARK):
            self.turn_guard(seconds)
        if self.block_flash > 0:
            self.block_flash = max(self.block_flash - seconds / BLOCK_FLASH_SECONDS, 0)
        if self.ward_flash > 0:
            self.ward_flash = max(self.ward_flash - seconds / WARD_FLASH_SECONDS, 0)
        self.recharge_warded(seconds)
        #the tint the renderer reads: the base one, pushed to the defense blue while a block flashes
        if self.block_flash > 0:
            self.elite_tint = elites.FAMILY_TINT[elites.DEFENSE]
            self.elite_tint_strength = self.base_tint_strength + (0.9 - self.base_tint_strength) * self.block_flash
        else:
            self.elite_tint = self.base_tint
            self.elite_tint_strength = self.base_tint_strength

    def recharge_warded(self, seconds):
        """Warded: the whole ward comes back after WARD_RECHARGE_SECONDS without a hit (also off-screen: recover_far)."""
        if self.has_affix(elites.WARDED) and self.is_living and self.ward_charges < self.ward_charges_max:
            self.ward_peace += seconds
            if self.ward_peace >= WARD_RECHARGE_SECONDS:
                self.ward_charges = self.ward_charges_max
                self.ward_flash = 1.0

    def on_elite_hit(self, kind):
        """A hit it survived (take_damage, health still above 0)."""
        if self.has_affix(elites.BERSERKER) and not self.is_berserk and self.health < self.maxhealth * BERSERK_HEALTH:
            self.go_berserk()
        if self.has_affix(elites.REPULSOR) and kind == DMG_MELEE:
            self.repulsor_hits += 1
            if self.repulsor_hits >= REPULSOR_HITS[self.affix_rank(elites.REPULSOR)]:
                self.repulsor_hits = 0
                self.repulse()
        if self.blinks() and (kind == DMG_PROJECTILE or (self.NAME is IRON_LICH and kind == DMG_MELEE)):
            self.try_blink()

    def is_vanished(self):
        return self.blink_timer > 0

    def blinks(self):
        """Blinker elites, and the Iron Lich in its third phase."""
        return self.has_affix(elites.BLINKER) or (self.NAME is IRON_LICH and self.phase >= 3)

    #Iron Lich
    def check_lich_phase(self):
        """Crossing LICH_PHASE_HEALTH starts the next phase, each once; a hit crossing both runs both in order."""
        while self.phase < 3 and self.health <= self.maxhealth * LICH_PHASE_HEALTH[self.phase + 1]:
            self.enter_phase(self.phase + 1)

    def enter_phase(self, phase):
        """Roar, flash and a thunder ring (visual only), invulnerable for a moment, a burst of summons (capped).
        Phase 2: a purple ward that recharges only while its summons live. Phase 3: it blinks around the hero."""
        self.phase = phase
        self.phase_invulnerable = LICH_TRANSITION_SECONDS
        feedback.flash(self, 1.0, int(LICH_TRANSITION_SECONDS * 1000))
        feedback.shake(feedback.SHAKE_KILL)
        sound_player.play_monster_noise_sound(self.NAME)  #its roar
        entity_manager.thunder_waves.append(ThunderWave(tuple(self.map_position), LICH_TRANSITION_WAVE))
        if phase == 2:
            self.ward_charges_max = self.ward_charges = LICH_WARD_CHARGES
            self.ward_flash = 1.0
        summon = self.abilities.get(SUMMON_MONSTER)
        if summon is not None:
            for _ in range(LICH_TRANSITION_SUMMONS):
                summon.summon_one()

    def update_lich(self):
        seconds = SECONDS_PER_FRAME * t_ctrl.dt
        if self.phase_invulnerable > 0:
            self.phase_invulnerable -= seconds
        if self.ward_flash > 0:
            self.ward_flash = max(self.ward_flash - seconds / WARD_FLASH_SECONDS, 0)
        self.recharge_lich_ward(seconds)
        if self.blinks():
            self.update_blink(seconds)

    def recharge_lich_ward(self, seconds):
        """Phase 2 on: a charge back every LICH_WARD_RECHARGE while its summons live (also off-screen: recover_far)."""
        if self.ward_charges_max and self.is_living and self.ward_charges < self.ward_charges_max:
            if self.live_summon_count() > 0:
                self.ward_recharge += seconds
                if self.ward_recharge >= LICH_WARD_RECHARGE:
                    self.ward_recharge = 0
                    self.ward_charges += 1
                    self.ward_flash = 1.0
            else:
                self.ward_recharge = 0  #no summons alive: the ward only runs down

    def is_untargetable(self):
        """Vanished (Blinker), intangible (Phasing) or fallen (Undying): shots fly through, swings miss, nothing
        pushes it."""
        return self.blink_timer > 0 or self.is_phased or self.is_fallen

    #Swift
    def update_swift_trail(self):
        """A faint dash trail while it moves; never over another shader effect (teleport blur, lava sink)."""
        if self.shader_effect[3] not in (0, DASH_TRAIL_EFFECT):
            return
        moving = self.is_living and (self.speed_vector[0] != 0 or self.speed_vector[1] != 0) and not self.is_vanished()
        if moving:
            angle = math.degrees(math.atan2(-self.speed_vector[0], -self.speed_vector[1]))
            self.shader_effect = [SWIFT_TRAIL_STRENGTH, 0, angle, DASH_TRAIL_EFFECT]
        elif self.shader_effect[3] == DASH_TRAIL_EFFECT:
            self.shader_effect = [0, 0, 0, 0]

    #Blinker
    def try_blink(self):
        """Hit by a projectile and off cooldown: vanish, then reappear
        beside or behind the hero (update_blink -> end_blink)."""
        if self.blink_timer > 0 or self.blink_cooldown > 0 or not self.is_living:
            return
        self.blink_timer = BLINKER_VANISH
        self.blink_cooldown = LICH_BLINK_COOLDOWN if self.NAME is IRON_LICH else BLINKER_COOLDOWN[self.affix_rank(elites.BLINKER) - 1]
        entity_manager.effect_list.append(Effect(self.tile_index, SUMMON_EFF, self.map_position))
        sound_player.play_ability_use_sound(TELEPORT_BLUR)
        self.color[3] = 0
        self.can_collide_with_player = False
        self.speed_vector = 0,0
        self.is_in_pain = False
        self.is_preparing_attack = False
        self.monster_ai.attack_decision_timer = 0
        if self.is_attacking:
            self.interrupt_attack()
        self.end_knockback()
        self.release_black_hole()
        self.monster_ai.reset_obstacle_avoidance_flags()
        self.monster_ai.end_pathfinding()
        self.end_abilities_in_use()

    def end_abilities_in_use(self):
        """A blink cuts a running ability short (it keeps its cooldown): a teleport blur ending later would make the
        vanished monster collide with the hero again and reset its shader effect."""
        for ability in self.abilities.values():
            if ability and ability.is_being_used:
                ability.is_being_used = False
                ability.use_speed_timer = 0
                if ability.NAME is TELEPORT_BLUR:
                    self.shader_effect = [0, 0, 0, 0]
        self.monster_ai.is_using_ability = False

    def update_blink(self, seconds):
        if self.blink_timer > 0:
            self.blink_timer -= seconds
            if self.blink_timer <= 0:
                self.end_blink()
        elif self.blink_cooldown > 0:
            self.blink_cooldown -= seconds

    def end_blink(self):
        self.blink_timer = 0
        tile = self.find_blink_tile()
        if tile is not None:
            self.map_position = tile.map_position
            self.update_tile_index()
            self.update_owned_sprites_position()
        self.facing_direction = util.get_facing_direction(self.map_position, entity_manager.hero.map_position)
        entity_manager.effect_list.append(Effect(self.tile_index, SUMMON_EFF, self.map_position))
        sound_player.play_ability_use_sound(TELEPORT_BLUR)
        self.color[3] = 1
        self.can_collide_with_player = True

    def find_blink_tile(self):
        """A free floor tile (flyers: any non-wall tile) BLINKER_DISTANCE px from the hero, beside or behind them
        as seen from this monster; None if none is found (it reappears where it vanished)."""
        hero = entity_manager.hero
        level = entity_manager.level_matrix
        ground_x = hero.map_position[0] - self.map_position[0]
        ground_y = (hero.map_position[1] - self.map_position[1]) / GROUND_SQUASH
        away = math.atan2(ground_y, ground_x)  #from this monster through the hero: 0 = straight behind them
        for _ in range(BLINKER_TRIES):
            angle = away + math.radians(random.uniform(-100, 100))
            distance = random.uniform(*(LICH_BLINK_DISTANCE if self.NAME is IRON_LICH else BLINKER_DISTANCE))
            point = hero.map_position[0] + math.cos(angle) * distance, hero.map_position[1] + math.sin(angle) * distance * GROUND_SQUASH
            row, col = util.get_tile_index(point)
            if not (1 <= row < len(level) - 1 and 1 <= col < len(level[0]) - 1) or (row, col) == tuple(hero.tile_index):
                continue
            if self.is_free_landing_tile(row, col):
                return level[row][col]
        return None

    def is_free_landing_tile(self, row, col):
        tile_type = entity_manager.level_matrix[row][col].TYPE
        if tile_type in (WALL_LIKE if self.is_flying else IMPASSABLE_TILES):
            return False
        if not arena_manager.tile_allowed_for(self, (row, col)):
            return False  #a sealed arena: not onto or through its field
        for entity in entity_manager.all_entity_matrix[row][col]:
            if entity is self:
                continue
            if entity.TYPE is ITEM and entity.NAME in [FLAME_PEDESTAL1, SCULPTURE1, STALAG_S, STALAG_L, RUBY_PEDESTAL_EMPTY, RUBY_PEDESTAL_FULL, VASE]:
                return False
            if entity.TYPE is MONSTER and entity.is_living:
                return False
        return True

    #Phasing
    def update_phasing(self, seconds):
        if not self.is_living:
            if self.is_phased:
                self.set_phased(False)
            return
        self.phase_timer += seconds
        limit = PHASING_ON[self.affix_rank(elites.PHASING) - 1] if self.is_phased else PHASING_OFF
        if self.phase_timer >= limit:
            self.phase_timer = 0
            self.set_phased(not self.is_phased)

    def set_phased(self, phased):
        self.is_phased = phased
        self.color[3] = PHASING_ALPHA if phased else 1  #also fades its silhouette shadows

    #Berserker
    def go_berserk(self):
        """Once, below BERSERK_HEALTH: bigger, red, faster attacks, no longer interrupted."""
        self.is_berserk = True
        self.set_elite_scale(self.elite_scale * BERSERK_SCALE)
        self.attack_interruption_chance = 0
        for weapon in self.weapons.values():
            weapon.use_cooldown_limit *= BERSERK_COOLDOWN_MULT
            weapon.attack_speed *= BERSERK_ATTACK_SPEED_MULT
        self.base_tint = self.elite_tint = elites.FAMILY_TINT[elites.ASSAULT]
        self.base_tint_strength = self.elite_tint_strength = BERSERK_TINT_STRENGTH
        sound_player.play_monster_noise_sound(self.NAME)  #its roar
        feedback.shake(feedback.SHAKE_KILL)

    #Volley (Ettin)
    def update_volley_throw(self, seconds):
        """Ettin Volley: at mid range with the hero in sight, a short hand-glow tell, then a spike ball throw."""
        if not self.is_living or self.is_stunned or self.is_vanished():
            self.volley_tell_timer = 0
            return
        if self.volley_tell_timer > 0:
            self.volley_tell_timer -= seconds
            if self.volley_tell_timer <= 0:
                self.volley_tell_timer = 0
                self.throw_spike_ball()
            return
        if self.volley_cooldown > 0:
            self.volley_cooldown -= seconds
            return
        hero = entity_manager.hero
        if not hero.is_living or self.monster_ai.is_idle or self.monster_ai.hero_is_hidden():
            return
        if self.is_attacking or self.is_preparing_attack or self.is_recovering:
            return
        distance = util.get_absolute_distance(self.map_position, hero.map_position)
        if not VOLLEY_THROW_RANGE[0] <= distance <= VOLLEY_THROW_RANGE[1]:
            return
        if not util.monster_has_line_of_sight(self.map_position):
            self.volley_cooldown = 0.5  #look again a little later (the sight check is not free)
            return
        self.volley_tell_timer = VOLLEY_THROW_TELL

    def throw_spike_ball(self):
        hero = entity_manager.hero
        self.facing_direction = util.get_facing_direction(self.map_position, hero.map_position)
        angle = util.get_total_angle([self.map_position[0], hero.map_position[1]], [hero.map_position[0], self.map_position[1]])
        combat_manager.launch_projectile(self.tile_index, self.map_position, angle, self.volley_weapon, MONSTER, 0, self.damage_mult)
        sound_player.play_ranged_attack_sound(SPIKE_BALL_SPELL)
        self.volley_cooldown = VOLLEY_THROW_COOLDOWN

    #Repulsor
    def repulse(self):
        """After REPULSOR_HITS melee hits: a shockwave that throws a close hero back."""
        entity_manager.effect_list.append(Effect(self.tile_index, SLAM_EFF, self.map_position))
        sound_player.play_slam_blast_sound()
        hero = entity_manager.hero
        offset = hero.map_position[0] - self.map_position[0], hero.map_position[1] - self.map_position[1]
        if hero.is_living and util.get_absolute_distance(self.map_position, hero.map_position) <= REPULSOR_RADIUS:
            if offset == (0, 0):
                offset = (1, 0)
            hero.apply_knockback(offset, REPULSOR_PUSH, heavy=True)

    #Misc
    def activate(self):
        self.active = True
        self.can_collide = not self.is_sinking and not self.is_vanished() and not self.is_fallen  #a body sinking in lava (or a fallen Undying) no longer blocks anything

    def deactivate(self):
        self.speed_vector = 0,0
        self.can_collide = False
        self.active = False
        self.is_attacking = False
        self.is_preparing_attack = False
        self.weapons[self.selected_weapon].is_ready_to_use = False

        if not self.monster_ai.is_idle:
            self.monster_ai.end_pathfinding()
            self.monster_ai.reset_obstacle_avoidance_flags()

    #Far from the hero (utilities/far_manager.py)
    def leave_near(self):
        """Once, when it is far and not busy: stop what it was doing (the weapon goes on cooldown) and stop colliding."""
        self.deactivate()
        self.end_abilities_in_use()
        self.far_settled = True
        self.far_next_cell = None
        self.far_previous_cell = None
        self.far_step_timer = 0
        self.far_wait_timer = 0

    def arrive_near(self, next_cell=None):
        """Back near the hero: collide again and, if it was chasing, go on chasing at once (facing next_cell, the field's
        next cell towards the hero, then the normal pathfinding). An idle monster stays exactly as it was."""
        self.far_settled = False
        self.is_far_chasing = False
        self.far_next_cell = None
        self.far_previous_cell = None
        self.far_step_timer = 0
        self.far_wait_timer = 0
        self.far_rest_timer = 0
        self.activate()
        self.refresh_proximity_lists()
        ai = self.monster_ai
        if ai.is_idle or ai.hero_is_hidden() or not self.is_living or self.is_busy():
            return  #busy (knocked back, stunned, vanished...): its own update turns it when that ends
        if next_cell is not None:
            target = entity_manager.level_matrix[next_cell[0]][next_cell[1]].map_position
        else:
            target = entity_manager.hero.map_position
        self.facing_direction = util.get_facing_direction(self.map_position, target)
        ai.initialize_monster_path_finding()

    def recover_far(self, seconds):
        """Every frame while far and not busy: the timers run on (weapon and ability cooldowns, the recovery after a
        strike, the blink cooldown, the Warded and Iron Lich wards, a Commander's boost and the flight after it), nothing
        starts."""
        self.increment_all_weapons_cooldown()
        if self.is_recovering:
            self.recovery_timer -= seconds  #as in update_decisions
            if self.recovery_timer <= 0:
                self.is_recovering = False
                self.recovery_timer = 0
        self.update_abilities()  #abilities were ended (leave_near): only their cooldowns run
        if self.blink_timer <= 0 and self.blink_cooldown > 0:
            self.blink_cooldown -= seconds
        self.recharge_warded(seconds)
        if self.NAME is IRON_LICH:
            self.recharge_lich_ward(seconds)
        self.update_pack_timers()

    def step_to_cell(self, cell):
        """A far chaser's step: onto the centre of the next cell, facing the way it went."""
        target = entity_manager.level_matrix[cell[0]][cell[1]].map_position
        self.facing_direction = util.get_facing_direction(self.map_position, target)
        self.map_position = target
        self.update_tile_index()
        self.update_owned_sprites_position()

    def increment_make_noise_timer(self):
        if self.noise_timer == 0:
            self.noise_timer_limit += random.choice(range(6))
        self.noise_timer += 0.02 * t_ctrl.dt

        if self.noise_timer >= self.noise_timer_limit:
            self.noise_timer_limit = 5
            self.noise_timer = 0
            sound_player.play_monster_noise_sound(self.NAME)


    #Conditions
    def is_busy(self):
        """In the middle of something it finishes even far from the hero (Monster.update runs in full): a summon fade,
        a lava sink, a knockback, a black hole hold, a blink, a stun, pain, its death or overkill animation, fallen
        (Undying), or locked in the sealed arena."""
        return (self.is_summoned or self.is_sinking or self.is_knocked_back() or self.is_held_by_black_hole()
                or self.is_vanished() or self.is_stunned or self.is_in_pain or self.is_fallen
                or (not self.is_living and not self.is_dead) or arena_manager.holds(self))
