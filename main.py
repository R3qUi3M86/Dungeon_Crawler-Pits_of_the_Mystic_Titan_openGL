import os
import sys
import time
import random
import faulthandler
import traceback

#Packaged exe (PyInstaller, see build.ps1): every asset/save path is relative, so run from the exe's own folder
if getattr(sys, 'frozen', False):
    os.chdir(os.path.dirname(sys.executable))

#Crash log: a native crash (access violation in a C extension) closes the window with no traceback, so faulthandler
#writes the Python stack of every thread to crash.log; uncaught Python exceptions go there too. Set up before any
#pygame/OpenGL import, since the crashes happen during startup loading. *.log is ignored by git
CRASH_LOG_PATH = 'crash.log'
CRASH_LOG_MAX_BYTES = 200000
crash_log = open(CRASH_LOG_PATH, 'w' if os.path.exists(CRASH_LOG_PATH) and os.path.getsize(CRASH_LOG_PATH) > CRASH_LOG_MAX_BYTES else 'a')
crash_log.write("=== start " + time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
crash_log.flush()
faulthandler.enable(crash_log, all_threads=True)

def log_uncaught_exception(exc_type, exc_value, exc_traceback):
    traceback.print_exception(exc_type, exc_value, exc_traceback, file=crash_log)
    crash_log.flush()
    sys.__excepthook__(exc_type, exc_value, exc_traceback)
sys.excepthook = log_uncaught_exception

import pygame
import settings

from OpenGL.GL import *
from utilities.constants import *
from utilities import entity_manager
from utilities.gui_manager import GuiManager
from gui import gui_debug_minimap
from utilities import collision_manager
from utilities import level_painter
from utilities import floors
from utilities import util
from utilities import fade_overlay
from utilities import menu
from utilities import cutscene_manager
from utilities import t_ctrl
from utilities import shader
from utilities import instance_renderer
from utilities import gui_renderer
from utilities import lighting
from utilities import feedback
from utilities import run_state
from utilities import high_scores
from utilities import upgrades
from utilities import shop
from utilities import elites
from utilities import arena_manager
from utilities import far_manager
from sys import exit
from entities import cursor
from entities.items.item import Item
from sounds.sound_player import *
from utilities.profile import profile

pygame.init()
clock = pygame.time.Clock()
mouse_input_pause = False
mouse_input_pause_timer = 0
lmb_was_down = False
rmb_was_down = False
playing_cutscene = False
wall_drawing_mode = VISIBLE
game_won_delay = 0
game_won_delay_limit = 2
gui_manager: GuiManager = None

#Run end (permadeath): the dead body lingers, then the screen fades and the run is closed
death_linger = 0
DEATH_LINGER_LIMIT = 2      #~2 s, counted like game_won_delay
run_ending = False          #the run-ending fade has started: gameplay keys and ESC are ignored
restart_requested = False   #main_game_loop returns at the end of the frame; main() starts the next run
MAX_RUN_FRAME_TIME = 0.25   #a frame that ran a menu adds at most this much to the run clock
upgrade_rng = random.Random()  #floor upgrade offers (utilities/upgrades.py)
#Consumable hotkeys: select that type and use it (SPACE uses the selected one, the mouse wheel cycles). Kept here, not in
#constants: constants must stay importable without pygame for the headless checks
CONSUMABLE_HOTKEYS = {pygame.K_h: QUARTZ_FLASK, pygame.K_q: THUNDER_STONE, pygame.K_e: WARD_STONE, pygame.K_r: INVISIBILITY_ELIXIR}

#Smoke run: PITS_SMOKE=<frames> skips the menu, plays <frames> frames of a new game and exits 0
SMOKE_FRAMES = int(os.environ.get("PITS_SMOKE", "0") or 0)
smoke_frame_count = 0
smoke_frame_time_total = 0.0
smoke_shadow_time_total = 0.0

set_volume_for_all_sfx(SFX_VOLUME)
set_music_volume(MUSIC_VOLUME)
pygame.event.set_allowed([pygame.QUIT])

#Player inputs
def get_player_wsad_input():
    keys = pygame.key.get_pressed()

    hero_can_move = entity_manager.hero.is_living and not collision_manager.moving_to_next_level and not cutscene_manager.playing_cutscene
    if (entity_manager.hero.knockback_timer > 0 and not collision_manager.moving_to_next_level
            and not cutscene_manager.playing_cutscene):
        #pushed by a hit (black hole collapse): overrides dashing and walking until it decays; also throws a hero the
        #hit just killed, so the body slides during the death animation
        entity_manager.hero.speed_scalar = 0,0
        entity_manager.hero.speed_vector = entity_manager.hero.get_knockback_vector()
    elif hero_can_move and entity_manager.hero.is_dashing:
        #the dash overrides walking; walking resumes from standstill when it ends
        entity_manager.hero.speed_scalar = 0,0
        entity_manager.hero.speed_vector = entity_manager.hero.dash_vector
    elif hero_can_move and entity_manager.hero.lunge_timer > 0:
        #dash-attack: the dash ends in a short forward slide
        entity_manager.hero.speed_scalar = 0,0
        entity_manager.hero.speed_vector = entity_manager.hero.get_lunge_vector()
    elif entity_manager.hero.is_living and not collision_manager.moving_to_next_level and not cutscene_manager.playing_cutscene:
        if entity_manager.hero.dash_ended_freely:
            #a dash that ran its full length flows into walking at full speed in the held direction (the speed
            #clamps below cap diagonals); with no key held the hero stops as usual
            entity_manager.hero.dash_ended_freely = False
            entity_manager.hero.speed_scalar = 30.0 * (keys[pygame.K_d] - keys[pygame.K_a]), 30.0 * (keys[pygame.K_w] - keys[pygame.K_s])

        if keys[pygame.K_w] and entity_manager.hero.speed_scalar[Y] < 30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],entity_manager.hero.speed_scalar[Y]+1 * t_ctrl.dt

        if (not keys[pygame.K_w] or entity_manager.hero.is_attacking) and entity_manager.hero.speed_scalar[Y] > 0:
            if entity_manager.hero.speed_scalar[Y] < 3 * t_ctrl.dt:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],0
            else:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],entity_manager.hero.speed_scalar[Y]-3 * t_ctrl.dt
        
        if keys[pygame.K_s] and entity_manager.hero.speed_scalar[Y] > -30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],entity_manager.hero.speed_scalar[Y]-1 * t_ctrl.dt

        if (not keys[pygame.K_s] or entity_manager.hero.is_attacking) and entity_manager.hero.speed_scalar[Y] < 0:
            if entity_manager.hero.speed_scalar[Y] > -3 * t_ctrl.dt:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],0
            else:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X],entity_manager.hero.speed_scalar[Y]+3 * t_ctrl.dt

        if keys[pygame.K_a] and entity_manager.hero.speed_scalar[X] > -30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X]-1 * t_ctrl.dt,entity_manager.hero.speed_scalar[1]

        if (not keys[pygame.K_a] or entity_manager.hero.is_attacking) and entity_manager.hero.speed_scalar[X] < 0:
            if entity_manager.hero.speed_scalar[X] > -3 * t_ctrl.dt:
                entity_manager.hero.speed_scalar = 0,entity_manager.hero.speed_scalar[Y]
            else:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X]+3 * t_ctrl.dt,entity_manager.hero.speed_scalar[Y]
        
        if keys[pygame.K_d] and entity_manager.hero.speed_scalar[X] < 30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X]+1 * t_ctrl.dt,entity_manager.hero.speed_scalar[Y]

        if (not keys[pygame.K_d] or entity_manager.hero.is_attacking) and entity_manager.hero.speed_scalar[X] > 0:
            if entity_manager.hero.speed_scalar[X] < 3 * t_ctrl.dt:
                entity_manager.hero.speed_scalar = 0,entity_manager.hero.speed_scalar[Y]
            else:
                entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X]-3 * t_ctrl.dt,entity_manager.hero.speed_scalar[Y]

        if entity_manager.hero.speed_scalar[X] > 21.2 and entity_manager.hero.speed_scalar[Y] > 22.54:
            entity_manager.hero.speed_scalar = 21.2,22.54
        elif entity_manager.hero.speed_scalar[X] > 21.2 and entity_manager.hero.speed_scalar[Y] < -22.54:
            entity_manager.hero.speed_scalar = 21.2,-22.54
        elif entity_manager.hero.speed_scalar[X] < -21.2 and entity_manager.hero.speed_scalar[Y] > 22.54:
            entity_manager.hero.speed_scalar = -21.2,22.54
        elif entity_manager.hero.speed_scalar[X] < -21.2 and entity_manager.hero.speed_scalar[Y] < -22.54:
            entity_manager.hero.speed_scalar = -21.2,-22.54

        if entity_manager.hero.speed_scalar[X] > 30.0:
            entity_manager.hero.speed_scalar = 30.0, entity_manager.hero.speed_scalar[Y]
        elif entity_manager.hero.speed_scalar[X] < -30.0:
            entity_manager.hero.speed_scalar = -30.0, entity_manager.hero.speed_scalar[Y]
        if entity_manager.hero.speed_scalar[Y] > 30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X], 30.0
        elif entity_manager.hero.speed_scalar[Y] < -30.0:
            entity_manager.hero.speed_scalar = entity_manager.hero.speed_scalar[X], -30.0

        entity_manager.hero.speed_scalar = round(entity_manager.hero.speed_scalar[0],2),round(entity_manager.hero.speed_scalar[1],2)
        entity_manager.hero.speed_vector = round((entity_manager.hero.speed_scalar[X]/30)*entity_manager.hero.speed,2), round((entity_manager.hero.speed_scalar[Y]/30)*entity_manager.hero.speed*0.55,2)
    
    else:
        entity_manager.hero.speed_scalar = 0,0
        entity_manager.hero.speed_vector = 0,0
    
def get_player_mouse_input():
    global mouse_input_pause
    global mouse_input_pause_timer
    global lmb_was_down
    global rmb_was_down

    hero = entity_manager.hero
    mouse_pos = pygame.mouse.get_pos()
    hero.facing_direction = util.get_facing_direction((player_position[0], -player_position[1]),(mouse_pos[0], -mouse_pos[1]))
    
    lmb_down = pygame.mouse.get_pressed()[0]
    fresh_press = lmb_down and not lmb_was_down
    lmb_was_down = lmb_down

    #crossbow charged shot: fire (or cancel) on RMB release; polled, not an event, so a release is never missed
    rmb_down = pygame.mouse.get_pressed()[2]
    if rmb_was_down and not rmb_down and hero.is_charging:
        if mouse_input_pause or alt_attack_blocked():
            hero.cancel_charge()
        else:
            hero.release_charge()
    rmb_was_down = rmb_down

    if lmb_down and not mouse_input_pause and not cutscene_manager.playing_cutscene and hero.is_living and not hero.is_charging:
        hero.break_cloak()  #attacking reveals the hero (before the swing or shot wakes anyone)
        if fresh_press and hero.can_dash_attack():
            hero.start_dash_attack()  #attacking out of a dash lunges
        elif not hero.is_dashing:
            hero.is_in_pain = False
            hero.is_attacking = True
            if fresh_press:
                hero.attack_pressed = True  #fresh presses (not holds) continue the sword combo

    if mouse_input_pause:
        mouse_input_pause_timer += 1 * t_ctrl.dt
        if mouse_input_pause_timer >= 10:
            mouse_input_pause_timer = 0
            mouse_input_pause = False

def toggle_wall_drawing_mode():
    global wall_drawing_mode

    if wall_drawing_mode is VISIBLE:
        wall_drawing_mode = HIDDEN
    else:
        wall_drawing_mode = VISIBLE

def switch_weapon(weapon_index):
    weapon_name = HERO_WEAPONS[weapon_index]
    hero = entity_manager.hero
    if (hero.weapons[weapon_name] and weapon_name in RANGED_WEAPONS and weapon_name != hero.selected_weapon
            and hero.ammo[weapon_name] != 0 and hero.is_living and not hero.is_dashing and hero.can_follow_up()):
        hero.break_cloak()
        hero.follow_up_with(weapon_name)  #swap follow-up: the new weapon fires at once
        return
    if entity_manager.hero.weapons[weapon_name] and entity_manager.hero.is_attacking == False and not hero.is_dashing:
        entity_manager.hero.reset_combo()
        entity_manager.hero.selected_weapon = HERO_WEAPONS[weapon_index]
        if weapon_name in MELEE_WEAPONS:
            entity_manager.hero.character_attack_index[1] = 0
        else:
            entity_manager.hero.character_attack_index[1] = 1

def get_dash_direction():
    """Ground-space dash direction (x, y up): the held WSAD direction, or towards the aim point when standing still."""
    keys = pygame.key.get_pressed()
    direction = (keys[pygame.K_d] - keys[pygame.K_a], keys[pygame.K_w] - keys[pygame.K_s])
    if direction == (0, 0):
        aim = pygame.mouse.get_pos()
        direction = (aim[0] - player_position[0], -(aim[1] - player_position[1]) / lighting.GROUND_SQUASH)  #screen y is squashed
    return direction

def alt_attack_blocked():
    return collision_manager.moving_to_next_level or cutscene_manager.playing_cutscene

def dash():
    if not alt_attack_blocked():
        return entity_manager.hero.start_dash(get_dash_direction())
    return False

def alt_attack():
    """Right mouse: the selected weapon's alternative attack (sword: dash, crossbow: start charging, necrolight: black hole).
    One that starts breaks the invisibility cloak."""
    hero = entity_manager.hero
    weapon_name = hero.selected_weapon
    started = False
    if weapon_name in MELEE_WEAPONS:
        started = dash()
    elif weapon_name == EMERALD_CROSSBOW:
        if not alt_attack_blocked():
            started = hero.start_charge()  #fired on release, see get_player_mouse_input
    elif weapon_name == NECROLIGHT:
        if not alt_attack_blocked():
            started = hero.fire_black_hole()
    if started:
        hero.break_cloak()

def use_consumable():
    if entity_manager.can_use_selected_consumable():
        entity_manager.use_consumable_item()

def pause_mouse_input():
    global mouse_input_pause
    mouse_input_pause = True

def resurrect_player():
    if not entity_manager.hero.is_living:
        entity_manager.hero.is_living = True
        entity_manager.hero.is_dying = False
        entity_manager.hero.is_overkilled = False
        entity_manager.hero.is_in_pain = False
        entity_manager.hero.is_dead = False
        entity_manager.hero.is_corpse = False
        entity_manager.hero.health = entity_manager.hero.maxhealth
        entity_manager.hero.reset_dash()

def check_keyboard_events():
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
            pygame.quit()
            exit()
        
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and not mouse_input_pause and not menu.game_won:
            alt_attack()

        if event.type == pygame.MOUSEWHEEL and not collision_manager.moving_to_next_level and not menu.game_won and not run_ending:
            if event.y != 0:
                entity_manager.select_next_consumable(-1 if event.y > 0 else 1)  #wheel down: next type (one step per event)

        if event.type == pygame.KEYDOWN and not collision_manager.moving_to_next_level and not menu.game_won and not run_ending:
            if event.key == pygame.K_TAB:
                toggle_wall_drawing_mode()
            elif event.key == pygame.K_1:
                switch_weapon(0)
            elif event.key == pygame.K_2:
                switch_weapon(1)
            elif event.key == pygame.K_3:
                switch_weapon(2)
            elif event.key == pygame.K_f:
                entity_manager.use_puzzle()
            elif event.key == pygame.K_SPACE:
                use_consumable()
            elif event.key in CONSUMABLE_HOTKEYS:
                entity_manager.use_consumable_of(CONSUMABLE_HOTKEYS[event.key])
            elif event.key == pygame.K_p:
                resurrect_player()
            elif event.key == pygame.K_l:
                toggle_lighting()
            elif event.key == pygame.K_j:
                toggle_shadows()
            elif event.key == pygame.K_i:
                print_render_stats()
            elif event.key == pygame.K_k:
                toggle_test_build()
            elif event.key == pygame.K_u:
                debug_upgrade()
            elif event.key == pygame.K_o:
                debug_shop()
            elif event.key == pygame.K_g:
                debug_spawn_elite()
            elif event.key == pygame.K_t:
                cycle_debug_elite(backwards=bool(event.mod & pygame.KMOD_SHIFT))
            elif event.key == pygame.K_b:
                debug_arena(go_to=bool(event.mod & pygame.KMOD_SHIFT))
            elif event.key == pygame.K_n:
                debug_skip_floor()
            elif event.key == pygame.K_m:
                toggle_debug_minimap()
            elif event.key == pygame.K_ESCAPE:
                entity_manager.hero.cancel_charge()  #a release in the menu must not fire on return
                menu.menu()
                pause_mouse_input()
                t_ctrl.last_time = pygame.time.get_ticks()  #the pause must not become one huge frame (dt) on resume
                if settings.starting_new_game:
                    request_restart()

#Debug
def toggle_lighting():
    shader.lighting_enabled = not shader.lighting_enabled
    print(f"[debug] lighting {'ON' if shader.lighting_enabled else 'OFF'}")

def toggle_debug_minimap():
    gui_debug_minimap.enabled = not gui_debug_minimap.enabled
    print(f"[debug] minimap {'ON' if gui_debug_minimap.enabled else 'OFF'}")

def toggle_shadows():
    instance_renderer.shadows_enabled = not instance_renderer.shadows_enabled
    print(f"[debug] shadows {'ON' if instance_renderer.shadows_enabled else 'OFF'}")

def print_render_stats():
    print(f"[debug] lights={lighting.count} shadow_ovals={instance_renderer.shadow_inst_arr_len} silhouettes={instance_renderer.silhouette_inst_arr_len}")

#K debug test build: hard-coded run-stat modifiers (hero stat or (weapon, stat), flat, percent) under one source,
#a stand-in for real upgrades; a new game starts without it (fresh hero)
TEST_BUILD_SOURCE = "debug:test-build"
TEST_BUILD = [("max_health", 20, 0),
              ("move_speed", 0, 0.4),
              ("melee_reach", 0, 0.5),
              ((EMERALD_CROSSBOW, "damage"), 0, 1.0),
              ((NECROLIGHT, "cooldown"), 0, -0.5),
              ((SWORD, "attack_speed"), 0, 0.3),
              ("dash_cooldown", 0, -0.6),
              ("charge_time", 0, -0.5),
              ("pierce_cost", -1, 0),
              ("black_hole_duration", 0, 0.5),
              ("black_hole_radius", 0, 0.3)]

def toggle_test_build():
    stats = entity_manager.hero.stats
    if stats.has_source(TEST_BUILD_SOURCE):
        stats.remove_source(TEST_BUILD_SOURCE)
        state = "OFF"
    else:
        for stat, flat, percent in TEST_BUILD:
            if isinstance(stat, tuple):
                stats.add_modifier(TEST_BUILD_SOURCE, stat[1], weapon=stat[0], flat=flat, percent=percent)
            else:
                stats.add_modifier(TEST_BUILD_SOURCE, stat, flat=flat, percent=percent)
        state = "ON"
    values = []
    for stat, _, _ in TEST_BUILD:
        if isinstance(stat, tuple):
            values.append(f"{stat[0]}.{stat[1]}={stats.get_weapon(stat[0], stat[1]):g}")
        else:
            values.append(f"{stat}={stats.get(stat):g}")
    print(f"[debug] test build {state}: " + " ".join(values))

def check_smoke_run(frame_time):
    global smoke_frame_count
    global smoke_frame_time_total
    global smoke_shadow_time_total

    smoke_frame_count += 1
    smoke_frame_time_total += frame_time
    smoke_shadow_time_total += entity_manager.shadow_build_seconds
    if smoke_frame_count >= SMOKE_FRAMES:
        avg_frame_ms = smoke_frame_time_total / smoke_frame_count * 1000
        shadow_ms = smoke_shadow_time_total / smoke_frame_count * 1000
        print(f"SMOKE OK frames={smoke_frame_count} avg_frame_ms={avg_frame_ms:.2f} shadow_ms={shadow_ms:.3f} lights={lighting.count} shadow_ovals={instance_renderer.shadow_inst_arr_len} silhouettes={instance_renderer.silhouette_inst_arr_len}", flush=True)
        pygame.quit()
        exit(0)

def check_next_level_travel():
    if collision_manager.moving_to_next_level and not fade_overlay.fading_out and not fade_overlay.fading_in:
        fade_overlay.fading_out = True
        fadeout_music()  #the floor's track fades with the screen
    elif collision_manager.moving_to_next_level and fade_overlay.fading_in:
        collision_manager.moving_to_next_level = False
        if entity_manager.hero.is_living:
            play_music(BETWEEN_FLOORS_TRACK, BETWEEN_FLOORS_START, BETWEEN_FLOORS_FADE_MS)  #upgrade cards and shop; enter_floor plays the next floor's track
            for weapons in upgrades.floor_offer_weapons(owned_weapons()):  #two picks: the sword, then the other weapons
                offer_upgrade(f"{run_state.floor_label()} cleared. {upgrades.weapons_label(weapons)}", weapons)
            offer_shop()
            start_next_level()
        #else: killed during the fade - stay on this floor (not cleared); the death sequence ends the run here

def offer_upgrade(title, weapons=None):
    """Offer 1 of 3 upgrade cards (utilities/upgrades.py) and apply the pick. On a floor exit it runs twice on the black
    fade (upgrades.floor_offer_weapons), before the next floor is built from the hero's stats; the debug U key opens one
    open offer mid-floor. weapons: the weapon cards to draw from (None = every owned weapon). A slot no card can fill
    is a gold purse."""
    hero = entity_manager.hero
    hero.cancel_charge()  #a release in the menu must not fire on return
    floor_number = run_state.floor_index + 1  #the floor just cleared (the test map counts as 0)
    owned = {name for name, weapon in hero.weapons.items() if weapon}
    offer = upgrades.roll_offer(upgrade_rng, hero.upgrade_stacks, owned, weapons)
    cards = [upgrades.describe(hero.stats, card_id, hero.upgrade_stacks, floor_number) for card_id in offer]

    #menu() fades with the dt of the last game frame: a hit-stop frame (dt x 0.05) would round its fade step to 0
    #and the menu would never leave
    feedback.reset()
    t_ctrl.dt = 1
    menu.show_upgrade_choice(title, cards)
    menu.menu()
    pause_mouse_input()  #the click that picked the card must not attack

    picked = offer[menu.upgrade_choice]
    if picked == upgrades.GOLD_PURSE:
        gold = upgrades.gold_purse_amount(floor_number)
        hero.currency[GOLD_COINS] += gold
        run_state.add_gold(gold)  #the score counts gold collected
        result = f"+{gold} gold"
    else:
        hero.upgrade_stacks[picked] = upgrades.apply_card(hero.stats, picked, hero.upgrade_stacks)
        result = cards[menu.upgrade_choice][0]
    print(f"[upgrade] {title}: offer {', '.join(offer)} -> picked {picked} ({result})", flush=True)

def debug_upgrade():
    """Debug U: the upgrade screen mid-floor (stack a card to test it, e.g. U three times for a level III card)."""
    if not entity_manager.hero.is_living:
        return
    offer_upgrade("Debug upgrade")
    t_ctrl.last_time = pygame.time.get_ticks()  #the menu must not become one huge frame (dt) on return

#Gold shop (utilities/shop.py): the visit's bought counts, reset by offer_shop
shop_bought = {}

def owned_weapons():
    return {name for name, weapon in entity_manager.hero.weapons.items() if weapon}

def shop_owned_count(item):
    """What the hero holds of a stock entry: the weapon's ammo, or the consumable stack."""
    hero = entity_manager.hero
    if item.is_charm:
        return 1 if run_state.greed_pending else 0
    if item.is_ammo:
        return hero.ammo[item.needs_weapon]
    consumable = hero.consumables.get(item.grants[0])
    return consumable.quantity if consumable else 0

def shop_entries():
    """menu.show_shop's refresh callback: (gold line, [(name, detail, can buy), ...]) in stock order."""
    hero = entity_manager.hero
    gold = hero.currency[GOLD_COINS]
    owned = owned_weapons()
    entries = []
    for item in shop.STOCK:
        ok, reason = shop.can_buy(item.id, gold, shop_bought, owned, hero.ammo)
        name, detail = shop.describe(item.id, gold, shop_bought, shop_owned_count(item), reason)
        entries.append((name, detail, ok))
    return shop.gold_line(gold), entries

def buy_from_shop(index):
    """menu.show_shop's on_buy callback: pay and grant stock entry `index` (the old floor is still loaded, so Items can
    be built; no pickup text, the HUD is rebuilt on the next floor)."""
    global shop_bought

    hero = entity_manager.hero
    item = shop.STOCK[index]
    gold, shop_bought, grants = shop.buy(item.id, hero.currency[GOLD_COINS], shop_bought, owned_weapons(), hero.ammo)
    if grants is None:
        return
    hero.currency[GOLD_COINS] = gold
    name, quantity = grants
    if item.is_charm:
        run_state.greed_pending = True  #the only charm: works on the next floor (run_state.floor_cleared)
        granted = Item((0,0), GOLD_COINS)  #only for the coin sound
    elif item.is_ammo:
        granted = Item((0,0), name)
        granted.ammo = quantity  #Item derives its ammo from the name (5 or 10): the entry's amount replaces it
        entity_manager.give_item_to_player(granted, notify=False)
    else:
        for _ in range(quantity):
            granted = Item((0,0), name)
            entity_manager.give_item_to_player(granted, notify=False)
    play_item_picked_sound(granted)
    print(f"[shop] bought {item.id} for {item.price} gold, {gold} left", flush=True)

def offer_shop():
    """The shop, after the upgrade card on the same black fade (and on debug O mid-floor). Stays open for several
    purchases; Leave or ESC close it."""
    global shop_bought

    entity_manager.hero.cancel_charge()  #a release in the menu must not fire on return
    shop_bought = shop.new_visit()
    #menu() fades with the dt of the last game frame: a hit-stop frame (dt x 0.05) would round its fade step to 0
    feedback.reset()
    t_ctrl.dt = 1
    menu.show_shop(buy_from_shop, shop_entries)
    menu.menu()
    pause_mouse_input()  #the click that left must not attack

def debug_shop():
    """Debug O: the shop mid-floor with 500 extra gold (straight into the purse: not counted as collected)."""
    if not entity_manager.hero.is_living:
        return
    entity_manager.hero.currency[GOLD_COINS] += 500
    offer_shop()
    t_ctrl.last_time = pygame.time.get_ticks()  #the menu must not become one huge frame (dt) on return

#Elite debug keys: G spawns an elite next to the hero (Ettin and Dark Bishop in turn) at the debug tier; T cycles the
#tier 1-9, Shift+T cycles the forced affix or preset (None = a normal roll). Debug elites are not summons: they give rewards
debug_elite_tier = 1
debug_elite_forced = 0     #index into elites.debug_choices()
debug_elite_types = [ETTIN, DARK_BISHOP]
debug_elite_next_type = 0

def cycle_debug_elite(backwards=False):
    """T: next tier. Shift+T: next forced affix or preset."""
    global debug_elite_tier, debug_elite_forced
    if backwards:
        debug_elite_forced = (debug_elite_forced + 1) % len(elites.debug_choices())
    else:
        debug_elite_tier = debug_elite_tier % elites.MAX_TIER + 1
    forced = elites.debug_choices()[debug_elite_forced]
    print(f"[elite debug] tier T{debug_elite_tier}, forced: {forced or 'random roll'}", flush=True)

def debug_spawn_elite():
    """G: an elite of the debug tier next to the hero (the free floor tile around the hero nearest to it)."""
    global debug_elite_next_type
    hero = entity_manager.hero
    if not hero.is_living:
        return
    tile = free_tile_next_to_hero()
    if not tile:
        print("[elite debug] no free tile next to the hero", flush=True)
        return
    monster_type = debug_elite_types[debug_elite_next_type]
    debug_elite_next_type = (debug_elite_next_type + 1) % len(debug_elite_types)
    elite = elites.roll_elite(debug_elite_tier, monster_type, random, elites.debug_choices()[debug_elite_forced])
    monster = entity_manager.summon_new_monster(monster_type, tile, summon_mode=None, elite=elite)
    print(f"[elite debug] spawned {monster.elite_text()} at {tile}", flush=True)

def debug_arena(go_to=False):
    """B: kill everything alive in the sealed arena. Shift+B: jump to the nearest arena not entered yet."""
    if not entity_manager.hero.is_living or cutscene_manager.playing_cutscene:
        return
    if go_to:
        arena_manager.debug_go_to_arena()
    else:
        arena_manager.debug_kill_members()

def debug_skip_floor():
    """N: leave the floor as if through its exit (fade, card, shop, next floor). The run is no longer ranked."""
    if not entity_manager.hero.is_living or cutscene_manager.playing_cutscene or not run_state.has_next_floor():
        return
    run_state.debug_skipped = True
    collision_manager.moving_to_next_level = True
    print(f"[debug] {run_state.floor_label()} skipped, this run won't be saved", flush=True)

def free_tile_next_to_hero():
    """A passable tile around the hero (not its own), with no blocking item or living monster, nearest to it first."""
    hero = entity_manager.hero
    candidates = []
    for row in hero.direct_proximity_index_matrix:
        for cell in row:
            if tuple(cell) == tuple(hero.tile_index) or entity_manager.level_matrix[cell[0]][cell[1]].TYPE in IMPASSABLE_TILES:
                continue
            blocked = False
            for entity in entity_manager.all_entity_matrix[cell[0]][cell[1]]:
                if (entity.TYPE is ITEM and entity.can_collide) or (entity.TYPE is MONSTER and entity.is_living):
                    blocked = True
                    break
            if not blocked:
                candidates.append(cell)
    if not candidates:
        return None
    return min(candidates, key=lambda cell: util.get_absolute_distance(entity_manager.level_matrix[cell[0]][cell[1]].map_position, hero.map_position))

def request_restart():
    global restart_requested
    restart_requested = True

def check_hero_death():
    """Permadeath: the body lingers ~2 s after the death animation, then the screen fades and the run ends."""
    global death_linger
    global run_ending

    hero = entity_manager.hero
    if menu.game_won:
        return
    if not run_ending:
        if hero.is_living:
            death_linger = 0  #revived (debug P) before the fade: the death is cancelled
        elif hero.is_dead and not collision_manager.moving_to_next_level and not fade_overlay.fading_out and not fade_overlay.fading_in:
            death_linger += 0.02 * t_ctrl.dt
            if death_linger >= DEATH_LINGER_LIMIT:
                run_ending = True
                fade_overlay.fading_out = True
                fadeout_music()
    elif fade_overlay.fading_in:
        end_run(run_state.DEATH)

def end_run(outcome):
    """Close the run, save it if ranked, show the results screen and request the next run."""
    summary = run_state.end_run(outcome, run_state.gold_collected)  #collected, not held: shopping never lowers the score
    rank = high_scores.submit(summary) if run_state.is_ranked() else None
    kills = ", ".join(f"{name} {count}" for name, count in summary["kills"].items()) or "none"
    minutes, seconds = divmod(int(summary["time_s"]), 60)
    saved = (f"rank {rank}" if rank else "not in top 5") if run_state.is_ranked() else "practice run, not saved"
    print(f"[run] {outcome.upper()} on {summary['floor_reached']}: score {summary['score']} | floors cleared {summary['floors_cleared']} | "
          f"kills {summary['kills_total']} ({kills}) | gold collected {summary['gold']} | time {minutes}:{seconds:02d} | {saved}", flush=True)

    play_music(-1)
    menu.show_results(summary, rank, run_state.is_ranked(), high_scores.load())
    menu.menu()
    pause_mouse_input()
    request_restart()

def check_win_conditions():
    global game_won_delay

    if menu.game_won and not fade_overlay.fading_out and not fade_overlay.fading_in:
        if game_won_delay >= game_won_delay_limit:
            fade_overlay.fading_out = True
            game_won_delay = 0
            fadeout_music()
        else:
            if game_won_delay == 0:
                cutscene_manager.overkill_kill_all_monsters()
                cutscene_manager.destroy_all_projectiles()
                entity_manager.pending_blasts.clear()  #no Volatile blast after the win
            game_won_delay += 0.02 * t_ctrl.dt

    elif menu.game_won and fade_overlay.fading_in and not restart_requested:
        end_run(run_state.WIN)

#Visuals drawing and sorting
def draw_sprites():
    glUseProgram(shader.entity_shader)
    shake_x, shake_y = feedback.camera_offset()
    shader.update_camera(entity_manager.hero.map_position[0] + shake_x, entity_manager.hero.map_position[1] + shake_y)

    if cutscene_manager.playing_cutscene:
        cutscene_manager.play_cutscene(BOSS_ENTRY)

    instance_renderer.set_lights()
    instance_renderer.render_level_tiles(wall_drawing_mode)
    instance_renderer.render_characters()
    instance_renderer.render_items()
    instance_renderer.render_effects()
    instance_renderer.render_projectiles()
    instance_renderer.render_shadows()
    instance_renderer.render_cloaked_hero()
    instance_renderer.render_ward()
    instance_renderer.render_arena_fields()
    instance_renderer.render_thunder_waves()  #last: refracts everything drawn above
           
def draw_gui():
    glUseProgram(shader.gui_shader)
    gui_renderer.render_static_elements(gui_manager.get_elite_labels())  #world-anchored: under the HUD
    gui_renderer.render_static_elements(gui_manager.gui_static_elements)
    gui_renderer.render_static_elements(gui_manager.get_debug_elements())  #over the HUD, under the cursor

    if fade_overlay.fading_in:
        fade_overlay.fade_in()
    elif fade_overlay.fading_out:
        fade_overlay.fade_out()

    if (entity_manager.boss and not gui_manager.boss_hp_bar and 
        not cutscene_manager.playing_cutscene):
        gui_manager.add_boss_healh_bar(entity_manager.boss)

    if (entity_manager.boss and entity_manager.boss.health <= 0):
        gui_manager.remove_boss_healh_bar()

    cursor.cursor.cursor_w.draw_object(9999)

#Game initialization
def enter_floor():
    """Make the run's current floor the one being played; entity_manager.initialize_game() builds it."""
    floor = floors.build_floor()
    level_painter.set_floor(floor)
    play_music(floor.music)

def start_new_game():
    global game_won_delay
    global gui_manager
    global death_linger
    global run_ending
    global restart_requested

    cutscene_manager.reset_cutscene_flags()
    game_won_delay = 0
    death_linger = 0
    run_ending = False
    restart_requested = False
    collision_manager.moving_to_next_level = False
    entity_manager.clear_all_lists()
    feedback.reset()
    entity_manager.create_new_player()
    run_state.start_run(run_state.TEST_MAP if SMOKE_FRAMES else run_state.selected_start)  #smoke run uses the test map showcase
    enter_floor()
    level_painter.cutscene_place_index = CUTSCENE_PLACE_INDEX
    level_painter.cutscene_tile_indices = CUTSCENE_TILE_INDICES
    entity_manager.initialize_game()
    if gui_manager:
        gui_manager.release_textures()
    gui_manager = GuiManager(entity_manager.hero)
    cutscene_manager.gui_manager = gui_manager
    entity_manager.gui_manager = gui_manager
    t_ctrl.last_time = pygame.time.get_ticks()

def start_next_level():
    global gui_manager

    entity_manager.hero.break_cloak(silent=True)  #the next floor starts visible (on the black fade: no sound)
    entity_manager.hero.clear_time_eater()  #elite Time-eater stacks end with the floor
    entity_manager.clear_all_lists()
    feedback.reset()
    run_state.floor_cleared()
    enter_floor()
    entity_manager.initialize_game()
    if gui_manager:
        gui_manager.release_textures()
    gui_manager = GuiManager(entity_manager.hero)
    cutscene_manager.gui_manager = gui_manager
    entity_manager.gui_manager = gui_manager
    t_ctrl.last_time = pygame.time.get_ticks()

#Main game loop: plays the current run until a new run is requested
def main_game_loop():
    while not restart_requested:
        frame_start = time.perf_counter()
        #Inputs
        get_player_wsad_input()
        get_player_mouse_input()

        #Updates
        cursor.cursor.update(mode=cursor.MAP_MODE)
        entity_manager.update_hero_position()
        if (entity_manager.hero.is_living and not menu.game_won and not cutscene_manager.playing_cutscene
                and not collision_manager.moving_to_next_level):
            far_manager.update()  #near/far, off-screen timers and the chase, before the monsters update
        entity_manager.update_all_objects()
        if not cutscene_manager.playing_cutscene and not collision_manager.moving_to_next_level:
            arena_manager.update()
        instance_renderer.generate_arena_field_instance_buffer(arena_manager.active_fields(), wall_drawing_mode)
        gui_manager.update_gui()
        feedback.update()

        #Events
        check_keyboard_events()
        check_win_conditions()
        check_hero_death()
        check_next_level_travel()
        
        #Drawing
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
        draw_sprites()
        draw_gui()

        #Other
        increment_ambient_sound_timer()
        pygame.display.flip()
        if SMOKE_FRAMES:
            check_smoke_run(time.perf_counter() - frame_start)
        if entity_manager.hero.tile_index in level_painter.cutscene_tile_indices and level_painter.current_floor.is_boss_floor and not cutscene_manager.playing_cutscene:
            cutscene_manager.playing_cutscene = True
            level_painter.cutscene_tile_indices = []

        clock.tick(60)
        t_ctrl.adjust_delta_time()
        run_state.add_time(min(time.perf_counter() - frame_start, MAX_RUN_FRAME_TIME))

def main():
    play_music(-1)
    shader.prepare_GL_env()
    cursor.cursor.GL_wrap_cursor_object()
    menu.GL_wrap_menu_objects()
    fade_overlay.GL_wrap_fade_overlay()
    if not SMOKE_FRAMES:
        menu.menu()
    while True:
        start_new_game()
        main_game_loop()

main()