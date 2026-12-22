import random
import pygame
import math
import settings
from OpenGL.GL import glClear, GL_COLOR_BUFFER_BIT, GL_DEPTH_BUFFER_BIT, glDeleteTextures
from sys import exit
from entities import cursor
from images.menu.menu_images import *
from sounds import sound_player
from utilities import fade_overlay
from utilities import shader
from utilities.opengl_menu_wraper import GL_wraper
from utilities.runic_text import RunicText, RunicButton, GAME_TITLE_PALETTE
from utilities import run_state
from utilities import high_scores
from utilities import upgrades

pygame.init()
clock = pygame.time.Clock()
pygame.event.set_allowed([pygame.QUIT])

#Global variables
game_won = False
main_menu = True
settings_menu = False
pause_menu = False
yes_or_no_menu = False
results_menu = False
map_select_menu = False
upgrade_menu = False
shop_menu = False
selected_button = None

in_game = False
entering_game = False
going_to_main_menu = False

#Background image
menu_bg_w: GL_wraper = None
upgrade_bg_w: GL_wraper = None  #the upgrade screen's altar (images/menu/between_levels.png)
shop_bg_w: GL_wraper = None     #the shop's Tollkeeper (images/menu/shop.png), None while that file doesn't exist
menu_background_image = pygame.transform.scale(menu_background,(1480,854))
menu_bg_img_rect = menu_background_image.get_rect()
menu_bg_img_rect.center = screen_width//2, screen_height//2
background_pos = -100,-67
background_velocity = 0,0
angle = 0

#Menu texts and buttons: RunicText / RunicButton (utilities/runic_text.py), built once in GL_wrap_menu_objects (GL must
#exist). Centres are menu coordinates (x relative to the screen centre, y from the top).
GAME_TITLE = "Gorefall"
TITLE_PULSE_BASE = 0.55     #the title's highlight swings around this...
TITLE_PULSE_DEPTH = 0.2     #...by this much...
TITLE_PULSE_PERIOD = 2.4    #...once per this many seconds, like a slow heartbeat
menu_texts = None           #dict of RunicText (one list per two-line question), see build_menu_texts

#Button names: keys of menu_buttons; selected_button (the keyboard selection) holds one of them
NEW_GAME_BUTTON = "new game button"
SETTINGS_BUTTON = "settings button"
QUIT_BUTTON = "quit button"
EFFECTS_BUTTON = "effects button"
MUSIC_BUTTON = "music button"
YES_BUTTON = "yes button"
NO_BUTTON = "no button"
BACK_BUTTON = "back button"
RESUME_BUTTON = "resume button"
LEAVE_GAME_BUTTON = "leave game button"

MENU_BUTTON_SIZE = 62
EFFECTS_CENTER = (-400, 380)
MUSIC_CENTER = (-400, 470)
MENU_BUTTON_SPECS = {NEW_GAME_BUTTON: ("New game", (0, 310)),
                     SETTINGS_BUTTON: ("Settings", (0, 400)),   #main menu and pause
                     QUIT_BUTTON: ("Quit", (0, 490)),
                     RESUME_BUTTON: ("Resume", (0, 310)),
                     LEAVE_GAME_BUTTON: ("Leave game", (0, 490)),
                     EFFECTS_BUTTON: ("Effects", EFFECTS_CENTER),
                     MUSIC_BUTTON: ("Music", MUSIC_CENTER),
                     BACK_BUTTON: ("Back", (screen_width//2 - 120, screen_height - 80)),  #settings and map select
                     YES_BUTTON: ("Yes", (-120, 440)),
                     NO_BUTTON: ("No", (150, 440))}
menu_buttons = {}           #name -> RunicButton, see build_menu_texts

#The fixed screens' buttons top to bottom (Yes/No left to right); Up = previous, Down = next
MAIN_MENU_BUTTONS = [NEW_GAME_BUTTON, SETTINGS_BUTTON, QUIT_BUTTON]
SETTINGS_MENU_BUTTONS = [EFFECTS_BUTTON, MUSIC_BUTTON, BACK_BUTTON]
PAUSE_MENU_BUTTONS = [RESUME_BUTTON, SETTINGS_BUTTON, LEAVE_GAME_BUTTON]
YES_NO_MENU_BUTTONS = [YES_BUTTON, NO_BUTTON]
last_screen = None          #current_screen() of the previous menu frame: a change clears the keyboard selection

#Slider
sfx_slider_bar_w: GL_wraper = None
sfx_slider_bar_rect = slider_bar.get_rect()
sfx_slider_bar_rect.center = EFFECTS_CENTER[0]+500, EFFECTS_CENTER[1]+2

sfx_slider_fill = None
sfx_slider_fill_w: GL_wraper = None
dragging_sfx_pip = False
sfx_slider_pip_w = None
SFX_PIP = "sfx pip"
sfx_slider_pip_rect = slider_pip.get_rect()
sfx_slider_pip_rect.center = sfx_slider_bar_rect.center

music_slider_bar_w: GL_wraper = None
MUSIC_PIP = "music pip"
music_slider_bar_rect = slider_bar.get_rect()
music_slider_bar_rect.center = MUSIC_CENTER[0]+500, MUSIC_CENTER[1]+2

music_slider_fill = None
music_slider_fill_w: GL_wraper = None
dragging_music_pip = False
music_slider_pip_w = slider_pip
music_slider_pip_rect = slider_pip.get_rect()
music_slider_pip_rect.center = music_slider_bar_rect.center

#Results screen (end of a run): left column = headline + buttons, right column = this run + the best runs.
#Text objects are built once (build_results_texts) and updated with set_text() for every run.
RESULTS_LEFT_X = -320
RESULTS_RIGHT_X = 320
RESULTS_STAT_LINES = 7
#Victory text in the left column (instead of the defeat headline); None = a blank gap
VICTORY_LINES = ["You have defeated", "the Iron Lich and placed", "his eye back in its place.", None,
                 "The gate to the underworld", "is now closed for good."]
VICTORY_TOP = 190
VICTORY_STEP = 52
results_won = False
results_texts = None        #dict of RunicText, see build_results_texts
results_buttons = []        #[New run, Main menu]
results_selected = None     #keyboard-selected index into results_buttons
results_stat_count = 0
results_table_count = 0
results_table_rank = None   #1-based row of this run in the table, or None

#Map-select screen (main menu -> New Game): left column = start maps, right column = the best runs
MAP_LABELS = {run_state.RANKED_START: "Floor 1", run_state.BOSS_FLOOR: "Boss floor",
              **{level: f"Old level {i + 1}" for i, level in enumerate(run_state.OLD_LEVELS)}, run_state.TEST_MAP: "Test map"}
MAP_BUTTON_Y = 210
MAP_BUTTON_STEP = 68        #six buttons end above the hint line at y 620
map_texts = None            #dict of RunicText, see build_map_select_texts
map_buttons = []            #one RunicButton per run_state.START_MAPS entry, same order
map_selected = None         #keyboard-selected index into map_buttons
map_table_count = 0

#Upgrade screen (floor cleared): 1 of 3 upgrade cards (utilities/upgrades.py), shown in the run on the black fade.
#Each card is a column: its name is the button, its value lines light up with it. A pick is required (ESC does nothing).
#The background is the zoomed altar (images/menu/between_levels.png, menu_images.UPGRADE_BG_*): each card hangs above
#one of its three bowls, every value line split in two rows (label, then 'before to after'; upgrades.split_line), ending
#above the bowls (their tops at y ~485). tools/check_upgrades.py checks that the widest name and row fit between the
#columns. A size-28 row is 30 px tall with its shadow, 35 with its halo.
UPGRADE_COLUMNS_X = (-UPGRADE_BG_BOWL_DX, 0, UPGRADE_BG_BOWL_DX)  #the bowls
UPGRADE_TITLE_Y = 80
UPGRADE_SUBTITLE_Y = 140
UPGRADE_NAME_Y = 198
UPGRADE_LINE_Y = 246        #the first label row
UPGRADE_ROW_STEP = 34       #label row -> its 'before to after' row
UPGRADE_LINE_STEP = 84      #one value line (two rows) -> the next; the last row of 3 ends at y ~454
UPGRADE_HINT_Y = 698        #on the floor below the plinths
UPGRADE_LINES = upgrades.MAX_CARD_LINES  #value lines per card (checked by tools/check_upgrades.py)
upgrade_texts = None        #dict of RunicText, see build_upgrade_texts
upgrade_buttons = []        #one RunicButton per card (the card names), left to right
upgrade_selected = None     #keyboard-selected index into upgrade_buttons
upgrade_rows_shown = []     #per card, the RunicText rows that have text
upgrade_choice = None       #index of the picked card, read by main after menu() returns

#Shop screen (after the upgrade card on a floor exit): a vertical list of stock entries (name button + detail line) and
#Leave. It stays open for several purchases; only Leave or ESC fade out. The game logic lives in main (callbacks).
#In the lore it is the Tollkeeper: bound to the pit, he waits at the head of every stair down and takes the coin of the
#dead, selling what he took from the heroes who went down before (context/foundation/art-style.md, brief S). Its
#background is images/menu/shop.png when that file exists, else the menu painting. The runic font has no hyphen.
SHOP_TITLE = "The Tollkeeper"
SHOP_HINT = "Click a ware to pay for it, Esc or Descend to go on"
SHOP_LEAVE_TEXT = "Descend"
SHOP_NAME_X = -250
SHOP_DETAIL_X = 230
SHOP_LIST_CENTER_Y = 390    #the entry rows are centred on this
SHOP_ROW_STEP = 58          #7 entries fit between the gold line (165) and the hint (610)
SHOP_FADED_ALPHA = 0.4      #entries that can't be bought
shop_texts = None           #dict of RunicText, see build_shop_texts
shop_buttons = []           #one RunicButton per stock entry, then Leave (last)
shop_selected = None        #keyboard-selected index into shop_buttons
shop_enabled = []           #per stock entry: can it be bought now
shop_on_buy = None          #main's callback: on_buy(entry index) buys it
shop_refresh = None         #main's callback: refresh() -> (gold line, [(name, detail, can buy), ...])

#GL object wraping
def build_menu_texts():
    global menu_texts
    global menu_buttons

    menu_texts = {"game_title": RunicText(GAME_TITLE, 110, (0, 134), GAME_TITLE_PALETTE),
                  "settings": RunicText("Settings", 64, (0, 134)),
                  "paused": RunicText("Game paused", 64, (0, 134)),
                  "sound_volume": RunicText("Sound volume", 56, (100, 280)),
                  "leave_question": [RunicText("Do you want to leave", 52, (0, 270)),
                                     RunicText("the current game?", 52, (0, 330))],
                  "quit_question": [RunicText("Are you sure you want", 52, (0, 250)),
                                    RunicText("to quit the game?", 52, (0, 310))]}
    menu_buttons = {name: RunicButton(text, MENU_BUTTON_SIZE, center) for name, (text, center) in MENU_BUTTON_SPECS.items()}

def GL_wrap_menu_objects():
    global upgrade_bg_w
    global shop_bg_w
    global menu_bg_w
    global sfx_slider_bar_w
    global music_slider_bar_w
    global sfx_slider_fill_w
    global music_slider_fill_w
    global sfx_slider_pip_w
    global music_slider_pip_w

    menu_bg_w = GL_wraper(menu_bg_img_rect, menu_background_texel, None)
    upgrade_bg_w = GL_wraper(upgrade_background.get_rect(), upgrade_background_texel, None)
    upgrade_bg_w.update_position((0, 0))  #menu coordinates: (0, 0) is the screen centre; the altar doesn't pan
    if shop_background is not None:
        shop_bg_w = GL_wraper(shop_background.get_rect(), shop_background_texel, None)
        shop_bg_w.update_position((0, 0))
    build_menu_texts()

    sfx_slider_bar_w = GL_wraper(sfx_slider_bar_rect, slider_bar_texel, None)
    music_slider_bar_w = GL_wraper(music_slider_bar_rect, slider_bar_texel, None)

    mask_slider_fill(sfx_slider_fill)
    mask_slider_fill(music_slider_fill)

    sfx_slider_fill_texel = get_texture(sfx_slider_fill)
    music_slider_fill_texel = get_texture(music_slider_fill)

    sfx_slider_fill_w = GL_wraper(sfx_slider_bar_rect, sfx_slider_fill_texel, None)
    music_slider_fill_w = GL_wraper(music_slider_bar_rect, music_slider_fill_texel, None)

    sfx_slider_pip_w = GL_wraper(sfx_slider_pip_rect, slider_pip_texel, None)
    music_slider_pip_w = GL_wraper(music_slider_pip_rect, slider_pip_texel, None)

#Drawing
def draw_menu_elements():
    if upgrade_menu:
        upgrade_bg_w.draw_object(1)  #the altar
    elif shop_menu and shop_bg_w is not None:
        shop_bg_w.draw_object(1)  #the Tollkeeper's stair
    else:
        menu_bg_w.draw_object(1, effect=(4, pygame.time.get_ticks() / 1000.0, 0, 0))  #firelit blood (gui shader effect 4)

    if main_menu:
        draw_game_title()
        draw_menu_buttons(MAIN_MENU_BUTTONS)
    
    elif settings_menu:
        menu_texts["settings"].draw(1000)
        draw_settings_menu_elements()
    
    elif yes_or_no_menu:
        for line in menu_texts["leave_question" if in_game else "quit_question"]:
            line.draw(1000)
        draw_menu_buttons(YES_NO_MENU_BUTTONS)
    
    elif upgrade_menu:
        draw_upgrade_screen()

    elif shop_menu:
        draw_shop_screen()

    elif pause_menu:
        menu_texts["paused"].draw(1000)
        draw_menu_buttons(PAUSE_MENU_BUTTONS)

    elif results_menu:
        draw_results_screen()

    elif map_select_menu:
        draw_map_select_screen()

def draw_game_title():
    """The game title, always half lit and pulsing slowly (the pulse runs on through fades)."""
    phase = pygame.time.get_ticks() / 1000 / TITLE_PULSE_PERIOD * 2 * math.pi
    menu_texts["game_title"].draw(1000, TITLE_PULSE_BASE + TITLE_PULSE_DEPTH * math.sin(phase))

def draw_menu_buttons(names):
    for name in names:
        menu_buttons[name].draw(1000)

def draw_settings_menu_elements():
    menu_texts["sound_volume"].draw(1000)
    draw_menu_buttons(SETTINGS_MENU_BUTTONS)
    
    sfx_slider_bar_w.draw_object(900)
    music_slider_bar_w.draw_object(900)
    if int(sfx_slider_pip_rect.center[0]) != int(get_slider_pip_rect_pos(SFX_PIP)[0]):
        sfx_slider_pip_rect.center = get_slider_pip_rect_pos(SFX_PIP)
        sfx_slider_pip_w.update_position((sfx_slider_pip_rect.center[0], screen_height//2 - sfx_slider_pip_rect.center[1]))
        mask_slider_fill(sfx_slider_fill)
        glDeleteTextures(1, [sfx_slider_fill_w.textures])
        sfx_slider_fill_w.textures = get_texture(sfx_slider_fill)
    
    if int(music_slider_pip_rect.center[0]) != int(get_slider_pip_rect_pos(MUSIC_PIP)[0]):
        music_slider_pip_rect.center = get_slider_pip_rect_pos(MUSIC_PIP)
        music_slider_pip_w.update_position((music_slider_pip_rect.center[0], screen_height//2 - music_slider_pip_rect.center[1]))
        mask_slider_fill(music_slider_fill)
        glDeleteTextures(1, [music_slider_fill_w.textures])
        music_slider_fill_w.textures = get_texture(music_slider_fill)

    sfx_slider_fill_w.draw_object(950)
    music_slider_fill_w.draw_object(950)

    sfx_slider_pip_w.draw_object(1000)
    music_slider_pip_w.draw_object(1000)

def draw_results_screen():
    if results_won:
        for line in results_texts["victory"]:
            line.draw(1000)
    else:
        results_texts["headline"].draw(1000)
        results_texts["fell_on"].draw(1000)
    results_texts["score"].draw(1000)
    for line in results_texts["stats"][:results_stat_count]:
        line.draw(1000)
    results_texts["best_title"].draw(1000)
    for row_index, line in enumerate(results_texts["table"][:results_table_count]):
        line.draw(1000, highlight=1.0 if results_table_rank == row_index + 1 else 0.0)
    results_texts["status"].draw(1000)
    for button in results_buttons:
        button.draw(1000)

def draw_upgrade_screen():
    upgrade_texts["title"].draw(1000)
    upgrade_texts["subtitle"].draw(1000)
    for index, button in enumerate(upgrade_buttons):
        button.draw(1000)
        for row in upgrade_rows_shown[index]:
            row.draw(1000, highlight=button.highlight)
    upgrade_texts["hint"].draw(1000)

def draw_shop_screen():
    shop_texts["title"].draw(1000)
    shop_texts["gold"].draw(1000)
    for index, enabled in enumerate(shop_enabled):
        alpha = 1.0 if enabled else SHOP_FADED_ALPHA
        shop_buttons[index].draw(1000, alpha)
        shop_texts["details"][index].draw(1000, highlight=shop_buttons[index].highlight, alpha=alpha)
    shop_texts["hint"].draw(1000)
    shop_buttons[-1].draw(1000)

CURRENT_MAP_GLOW = 0.65    #the remembered start map always glows a little, whatever the mouse or keyboard selects

def draw_map_select_screen():
    map_texts["title"].draw(1000)
    map_texts["hint"].draw(1000)
    for start, button in zip(run_state.START_MAPS, map_buttons):
        if start == run_state.selected_start:
            RunicText.draw(button, 1000, max(button.highlight, CURRENT_MAP_GLOW))
        else:
            button.draw(1000)
    map_texts["best_title"].draw(1000)
    for line in map_texts["table"][:map_table_count]:
        line.draw(1000)
    menu_buttons[BACK_BUTTON].draw(1000)

#Results screen
def format_time(seconds):
    minutes, seconds = divmod(int(seconds), 60)
    return f"{minutes}:{seconds:02d}"

def format_table_row(row_index, entry):
    where = "Victory" if entry.get("won") else entry.get("floor_reached", "")
    return f"{row_index + 1}.  {entry['score']}   {where}   {format_time(entry.get('time_s', 0))}"

def fill_table(lines, table):
    """Write the saved best runs into the given RunicTexts; returns how many lines to draw."""
    if not table:
        lines[0].set_text("No runs yet")
        return 1
    for row_index, (line, entry) in enumerate(zip(lines, table)):
        line.set_text(format_table_row(row_index, entry))
    return min(len(table), len(lines))

def build_results_texts():
    global results_texts
    global results_buttons

    results_texts = {"headline": RunicText("You have fallen", 78, (RESULTS_LEFT_X, 250)),
                     "fell_on": RunicText("", 52, (RESULTS_LEFT_X, 340)),
                     "score": RunicText("", 66, (RESULTS_RIGHT_X, 70)),
                     "stats": [RunicText("", 38, (RESULTS_RIGHT_X, 140 + i*36)) for i in range(RESULTS_STAT_LINES)],
                     "best_title": RunicText("Best runs", 52, (RESULTS_RIGHT_X, 405)),
                     "table": [RunicText("", 36, (RESULTS_RIGHT_X, 455 + i*38)) for i in range(5)],
                     "status": RunicText("", 36, (RESULTS_RIGHT_X, 650)),
                     "victory": [RunicText(line, 44, (RESULTS_LEFT_X, VICTORY_TOP + i*VICTORY_STEP))
                                 for i, line in enumerate(VICTORY_LINES) if line]}
    results_buttons = [RunicButton("New run", 62, (RESULTS_LEFT_X - 130, 620)),
                       RunicButton("Main menu", 62, (RESULTS_LEFT_X + 140, 620))]

def show_results(summary, rank, ranked, table):
    """Switch the menu to the results screen for a finished run. summary: run_state.end_run(); rank: 1-based place in
    the saved table or None; ranked: the run could be saved (run_state.is_ranked); table: high_scores.load()."""
    global results_menu, main_menu, pause_menu, settings_menu, yes_or_no_menu, in_game
    global results_won, results_stat_count, results_table_count, results_table_rank, results_selected, selected_button

    if results_texts is None:
        build_results_texts()

    results_won = summary["won"]
    results_texts["fell_on"].set_text(f"on {summary['floor_reached']}")
    results_texts["score"].set_text(f"Score  {summary['score']}")
    stats = [f"Floor reached  {summary['floor_reached']}",
             f"Floors cleared  {summary['floors_cleared']}",
             f"Kills  {summary['kills_total']}",
             f"Gold collected  {summary['gold']}",
             f"Time  {format_time(summary['time_s'])}"]
    if summary.get("elite_kills"):
        stats.insert(3, f"Elites slain  {summary['elite_kills']}")
    if results_won:
        stats.append("Victory  +5000")
    for line, text in zip(results_texts["stats"], stats):
        line.set_text(text)
    results_stat_count = len(stats)

    results_table_count = fill_table(results_texts["table"], table)
    results_table_rank = rank

    if not ranked:
        status = "Practice run - not saved"
    elif rank is None:
        status = "Not in top 5"
    else:
        status = ""
    results_texts["status"].set_text(status)

    results_selected = None
    selected_button = None
    for button in results_buttons:
        button.selected = False
        button.highlight = 0.0
    main_menu = pause_menu = settings_menu = yes_or_no_menu = False
    in_game = False
    results_menu = True

#Map-select screen
def build_map_select_texts():
    global map_texts
    global map_buttons

    map_texts = {"title": RunicText("Choose your descent", 66, (RESULTS_LEFT_X, 110)),
                 "hint": RunicText("Only Floor 1 runs are ranked", 32, (RESULTS_LEFT_X, 620)),
                 "best_title": RunicText("Best runs", 52, (RESULTS_RIGHT_X, 110)),
                 "table": [RunicText("", 36, (RESULTS_RIGHT_X, 175 + i*42)) for i in range(5)]}
    map_buttons = [RunicButton(MAP_LABELS[start], 56, (RESULTS_LEFT_X, MAP_BUTTON_Y + i*MAP_BUTTON_STEP)) for i, start in enumerate(run_state.START_MAPS)]

def open_map_select():
    """Main menu -> New Game: show the start maps (the current choice keyboard-selected) next to the best runs."""
    global main_menu, map_select_menu, map_table_count, selected_button

    if map_texts is None:
        build_map_select_texts()
    map_table_count = fill_table(map_texts["table"], high_scores.load())
    for button in map_buttons:
        button.highlight = 0.0
    select_map_button(run_state.START_MAPS.index(run_state.selected_start))
    selected_button = None
    main_menu = False
    map_select_menu = True

def select_map_button(index):
    global map_selected
    map_selected = index % len(map_buttons)
    for i, button in enumerate(map_buttons):
        button.selected = i == map_selected

def clear_map_selection():
    global map_selected
    map_selected = None
    for button in map_buttons:
        button.selected = False

def use_map_button(index):
    """Start a run on the chosen map; the choice is remembered for New run and the next visit."""
    run_state.selected_start = run_state.START_MAPS[index]
    start_new_run()

def select_results_button(index):
    global results_selected
    results_selected = index % len(results_buttons)
    for i, button in enumerate(results_buttons):
        button.selected = i == results_selected

def clear_results_selection():
    global results_selected
    results_selected = None
    for button in results_buttons:
        button.selected = False

def use_results_button(index):
    """0 = New run (same start map, straight into the game), 1 = Main menu."""
    global results_menu
    global main_menu

    if index == 0:
        enter_selected_option(NEW_GAME_BUTTON)  #fades into a new run; resets game_won
    else:
        sound_player.play_menu_push_sound()
        results_menu = False
        main_menu = True

#Upgrade screen
def build_upgrade_texts():
    global upgrade_texts
    global upgrade_buttons

    upgrade_texts = {"title": RunicText("", 66, (0, UPGRADE_TITLE_Y)),
                     "subtitle": RunicText("Choose an upgrade", 44, (0, UPGRADE_SUBTITLE_Y)),
                     #per card, per value line: (label row, 'before to after' row)
                     "lines": [[(RunicText("", 28, (x, UPGRADE_LINE_Y + i*UPGRADE_LINE_STEP)),
                                 RunicText("", 28, (x, UPGRADE_LINE_Y + i*UPGRADE_LINE_STEP + UPGRADE_ROW_STEP)))
                                for i in range(UPGRADE_LINES)]
                               for x in UPGRADE_COLUMNS_X],
                     "hint": RunicText("Click a card, or use the arrows and Enter", 30, (0, UPGRADE_HINT_Y))}
    upgrade_buttons = [RunicButton("Card", 44, (x, UPGRADE_NAME_Y)) for x in UPGRADE_COLUMNS_X]

def show_upgrade_choice(title, cards):
    """Switch the menu to the upgrade screen. title: e.g. 'Floor 1 cleared'; cards: one (name, value lines) per
    card, as utilities/upgrades.describe() gives them. The run goes on: in_game stays True. The pick ends menu() with
    a fade to black (use_upgrade_button), so the game's own fade-in shows the next floor."""
    global upgrade_menu, main_menu, pause_menu, settings_menu, yes_or_no_menu, results_menu, map_select_menu
    global upgrade_choice, upgrade_rows_shown, selected_button

    if upgrade_texts is None:
        build_upgrade_texts()

    upgrade_texts["title"].set_text(title)
    upgrade_rows_shown = []
    for index, (name, lines) in enumerate(cards):
        upgrade_buttons[index].set_text(name)
        shown = []
        for (label_row, change_row), text in zip(upgrade_texts["lines"][index], lines[:UPGRADE_LINES]):
            label, change = upgrades.split_line(text)
            label_row.set_text(label)
            shown.append(label_row)
            if change:
                change_row.set_text(change)
                shown.append(change_row)
        upgrade_rows_shown.append(shown)

    upgrade_choice = None
    selected_button = None
    clear_upgrade_selection()
    for button in upgrade_buttons:
        button.highlight = 0.0
    #pause_menu stays True during play (every menu() exit sets it): left set, the pause screen would take over
    main_menu = pause_menu = settings_menu = yes_or_no_menu = results_menu = map_select_menu = False
    upgrade_menu = True

def select_upgrade_button(index):
    global upgrade_selected
    upgrade_selected = index % len(upgrade_buttons)
    for i, button in enumerate(upgrade_buttons):
        button.selected = i == upgrade_selected

def clear_upgrade_selection():
    global upgrade_selected
    upgrade_selected = None
    for button in upgrade_buttons:
        button.selected = False

def use_upgrade_button(index):
    """Pick a card: fade to black and leave menu() (no new run: settings.starting_new_game is not touched)."""
    global upgrade_choice
    global entering_game

    sound_player.play_menu_push_sound()
    upgrade_choice = index
    fade_overlay.fading_out = True
    entering_game = True

#Shop screen
def build_shop_texts(entry_count):
    global shop_texts
    global shop_buttons

    top = SHOP_LIST_CENTER_Y - (entry_count - 1) * SHOP_ROW_STEP // 2
    shop_texts = {"title": RunicText(SHOP_TITLE, 66, (0, 90)),
                  "gold": RunicText("", 44, (0, 165)),
                  "details": [RunicText("", 28, (SHOP_DETAIL_X, top + i*SHOP_ROW_STEP)) for i in range(entry_count)],
                  "hint": RunicText(SHOP_HINT, 30, (0, 610))}
    shop_buttons = [RunicButton("Item", 44, (SHOP_NAME_X, top + i*SHOP_ROW_STEP)) for i in range(entry_count)]
    shop_buttons.append(RunicButton(SHOP_LEAVE_TEXT, 56, (0, 670)))

def refresh_shop_texts():
    """Rewrite the gold line and every entry from main's refresh callback (set_text re-renders only what changed)."""
    global shop_enabled

    gold_line, entries = shop_refresh()
    if shop_texts is None or len(shop_texts["details"]) != len(entries):
        build_shop_texts(len(entries))
    shop_texts["gold"].set_text(gold_line)
    shop_enabled = []
    for index, (name, detail, enabled) in enumerate(entries):
        shop_buttons[index].set_text(name)
        shop_texts["details"][index].set_text(detail)
        shop_enabled.append(enabled)

def show_shop(on_buy, refresh):
    """Switch the menu to the shop. on_buy(index): buy stock entry `index` (main grants it and plays the sound);
    refresh() -> (gold line, [(name, detail, can buy), ...]). The run goes on: in_game stays True. Leave or ESC end
    menu() with a fade to black, like the upgrade screen."""
    global shop_menu, upgrade_menu, main_menu, pause_menu, settings_menu, yes_or_no_menu, results_menu, map_select_menu
    global shop_on_buy, shop_refresh, selected_button

    shop_on_buy = on_buy
    shop_refresh = refresh
    refresh_shop_texts()
    selected_button = None
    clear_shop_selection()
    for button in shop_buttons:
        button.highlight = 0.0
    #pause_menu stays True during play (every menu() exit sets it): left set, the pause screen would take over
    upgrade_menu = main_menu = pause_menu = settings_menu = yes_or_no_menu = results_menu = map_select_menu = False
    shop_menu = True

def select_shop_button(index):
    global shop_selected
    shop_selected = index % len(shop_buttons)
    for i, button in enumerate(shop_buttons):
        button.selected = i == shop_selected

def clear_shop_selection():
    global shop_selected
    shop_selected = None
    for button in shop_buttons:
        button.selected = False

def use_shop_button(index):
    """An entry buys (if it can be bought; a faded one does nothing) and the screen stays; Leave fades out."""
    if entering_game:
        return  #already leaving (fading out): a click must not buy
    if index == len(shop_buttons) - 1:
        leave_shop()
    elif shop_enabled[index]:
        shop_on_buy(index)
        refresh_shop_texts()

def leave_shop():
    """Fade to black and leave menu() (no new run: settings.starting_new_game is not touched)."""
    global entering_game

    if entering_game:
        return  #a second Leave / ESC during the fade
    sound_player.play_menu_push_sound()
    fade_overlay.fading_out = True
    entering_game = True

def current_screen():
    """Which menu screen is showing (the flags' draw order: pause_menu stays set under settings and the run's screens)."""
    for name, shown in (("main", main_menu), ("settings", settings_menu), ("yes_no", yes_or_no_menu),
                        ("upgrade", upgrade_menu), ("shop", shop_menu), ("pause", pause_menu),
                        ("results", results_menu), ("map_select", map_select_menu)):
        if shown:
            return name
    return None

#The fixed screens' keyboard order and the button the first Up/Down press picks
FIXED_SCREEN_BUTTONS = {"main": (MAIN_MENU_BUTTONS, NEW_GAME_BUTTON),
                        "settings": (SETTINGS_MENU_BUTTONS, EFFECTS_BUTTON),
                        "yes_no": (YES_NO_MENU_BUTTONS, NO_BUTTON),
                        "pause": (PAUSE_MENU_BUTTONS, RESUME_BUTTON)}

def hovered_button_names():
    """menu_buttons shown on the current screen (map select has only Back; its maps are its own RunicButtons)."""
    screen = current_screen()
    if screen in FIXED_SCREEN_BUTTONS:
        return FIXED_SCREEN_BUTTONS[screen][0]
    if screen == "map_select":
        return [BACK_BUTTON]
    return []

def step_selection(step):
    """Up (-1) / Down (+1) on a fixed screen, wrapping; nothing selected yet picks the screen's default."""
    global selected_button

    names, default = FIXED_SCREEN_BUTTONS[current_screen()]
    if selected_button not in names:
        selected_button = default
    else:
        selected_button = names[(names.index(selected_button) + step) % len(names)]

def update_menu_buttons(m_x, m_y, click, rclick):
    """Hover, keyboard selection and clicks of the current screen's menu_buttons; every other one dims.
    Returns True when a click used a button."""
    global selected_button

    names = hovered_button_names()
    if any(menu_buttons[name].is_hovered(m_x, m_y) for name in names):
        selected_button = None  #the mouse takes over from the keyboard
    for name, button in menu_buttons.items():
        button.selected = name == selected_button
        if name not in names:
            button.fade()  #never update(): Settings and Back share their spot across screens

    for name in names:
        if not menu_buttons[name].update(m_x, m_y):
            continue
        if name == EFFECTS_BUTTON or name == MUSIC_BUTTON:  #LMB louder, RMB quieter
            if click:
                increment_option(m_x, m_y)
                return True
            elif rclick:
                decrement_option(m_x, m_y)
        elif click:
            enter_selected_option(name)
            return True
    return False

def animate_background():
    global background_pos
    global background_velocity
    global angle

    if background_velocity[0] == 0 and background_velocity[1] == 0:
        if background_pos[0] == 0 and background_pos[1] == 0:
            angle = random.choice(range(270,361))
        elif background_pos[0] == 0 and -134 < background_pos[1] < 0:
            angle = random.choice([random.choice(range(90)),random.choice(range(270,360))])
        elif background_pos[0] == 0 and background_pos[1] == -134:
            angle = random.choice(range(91))
        elif -200 < background_pos[0] < 0 and background_pos[1] == -134:
            angle = random.choice(range(181))
        elif background_pos[0] == -200 and background_pos[1] == -134:
            angle = random.choice(range(90,181))
        elif background_pos[0] == -200 and -134 < background_pos[1] < 0:
            angle = random.choice(range(90,271))
        elif background_pos[0] == -200 and background_pos[1] == 0:
            angle = random.choice(range(180,271))
        elif -200 < background_pos[0] < 0 and background_pos[1] == 0: 
            angle = random.choice(range(180,361))
        elif -200 < background_pos[0] < 0 and -134 < background_pos[1] < 0:
            angle = random.choice(range(0,361))
 
    x_vel_factor = math.cos(math.radians(angle))
    y_vel_factor = -math.sin(math.radians(angle))

    dist_x = 0
    dist_y = 0

    if x_vel_factor > 0:
        dist_x = 200+background_pos[0]
    elif x_vel_factor < 0:
        dist_x = -background_pos[0]

    if y_vel_factor > 0:
        dist_y = 134+background_pos[1]
    elif y_vel_factor < 0:
        dist_y = -background_pos[1]

    if 2 < dist_x <= 20:
        delta_vel_x = -0.001
        delta_vel_y = -0.001
    elif dist_x <= 2:
        delta_vel_x = -1
    else:
        delta_vel_x = 0.001

    if 2 < dist_y <= 20:
        delta_vel_y = -0.001
        delta_vel_x = -0.001
    elif dist_y <= 2:
        delta_vel_y = -1
    else:
        delta_vel_y = 0.001

    speed_x = background_velocity[0]+x_vel_factor*delta_vel_x
    speed_y = background_velocity[1]+y_vel_factor*delta_vel_y

    if speed_x >= 0.15:
        speed_x = 0.15
    elif speed_x <= -0.15:
        speed_x = -0.15
    
    if speed_y >= 0.15:
        speed_y = 0.15
    elif speed_y <= -0.15:
        speed_y = -0.15
    
    if x_vel_factor > 0 and speed_x < 0.02:
        speed_x = 0.02
    elif x_vel_factor < 0 and speed_x > -0.02:
        speed_x = -0.02

    if y_vel_factor > 0 and speed_y < 0.02:
        speed_y = 0.02
    elif y_vel_factor < 0 and speed_y > -0.02:
        speed_y = -0.02

    background_velocity = speed_x,speed_y
    background_pos = background_pos[0] - background_velocity[0], background_pos[1] - background_velocity[1]
    if round(background_pos[0],1) == -200.0 and round(dist_x, 1) == 0.0:
        background_pos = -200.00, background_pos[1]
        background_velocity = 0, 0
    elif round(background_pos[0], 1) == 0.0 and round(dist_x, 1) == 0.0:
        background_pos = 0, background_pos[1]
        background_velocity = 0, 0
    if round(background_pos[1], 1) == -134.0 and round(dist_y, 1) == 0.0:
        background_pos = background_pos[0], -134
        background_velocity = 0, 0
    elif round(background_pos[1], 1) == 0.0 and round(dist_y, 1) == 0.0:
        background_pos = background_pos[0], 0
        background_velocity = 0, 0
    
    menu_bg_w.update_position((menu_background_image.get_size()[0]//2 + background_pos[0] - screen_width//2, menu_background_image.get_size()[1]//2 + background_pos[1] - screen_height//2))

def mask_slider_fill(slider_type):
    global sfx_slider_fill
    global music_slider_fill

    if slider_type == sfx_slider_fill:
        x_position = sound_player.SFX_VOLUME*665+25-695
        sfx_slider_fill = pygame.Surface(slider_bar.get_size())
        sfx_slider_fill.fill((0,0,255))
        sfx_slider_fill.blit(slider_fill,(x_position,0))
        sfx_slider_fill.blit(slider_mask,(0,0))
        sfx_slider_fill.set_colorkey((0,0,255))
    elif slider_type == music_slider_fill:
        x_position = sound_player.MUSIC_VOLUME*665+25-695
        music_slider_fill = pygame.Surface(slider_bar.get_size())
        music_slider_fill.fill((0,0,255))
        music_slider_fill.blit(slider_fill,(x_position,0))
        music_slider_fill.blit(slider_mask,(0,0))
        music_slider_fill.set_colorkey((0,0,255))

def get_slider_pip_rect_pos(slider_pip):
    if slider_pip == SFX_PIP:
        position = sfx_slider_bar_rect.center[0]+sound_player.SFX_VOLUME*665+25-695+335, sfx_slider_pip_rect.center[1]
    elif slider_pip == MUSIC_PIP:
        position = music_slider_bar_rect.center[0]+sound_player.MUSIC_VOLUME*665+25-695+335, music_slider_pip_rect.center[1]

    return position

#Menu movement
def cycle_options_up():
    if current_screen() in FIXED_SCREEN_BUTTONS:
        step_selection(-1)

    elif upgrade_menu:  #cards run left-to-right; up/down cycle like left/right
        select_upgrade_button(0 if upgrade_selected is None else upgrade_selected - 1)

    elif shop_menu:  #entries run top-to-bottom, Leave last
        select_shop_button(0 if shop_selected is None else shop_selected - 1)

    elif results_menu:
        select_results_button(0 if results_selected is None else results_selected + 1)

    elif map_select_menu:  #map buttons run top-to-bottom
        select_map_button(0 if map_selected is None else map_selected - 1)

def cycle_options_down():
    if current_screen() in FIXED_SCREEN_BUTTONS:
        step_selection(1)

    elif upgrade_menu:
        select_upgrade_button(0 if upgrade_selected is None else upgrade_selected + 1)

    elif shop_menu:
        select_shop_button(0 if shop_selected is None else shop_selected + 1)

    elif results_menu:
        select_results_button(0 if results_selected is None else results_selected - 1)

    elif map_select_menu:
        select_map_button(0 if map_selected is None else map_selected + 1)

def increment_option(m_x,m_y):
    if not settings_menu:
        return
    if selected_button == EFFECTS_BUTTON or menu_buttons[EFFECTS_BUTTON].is_hovered(m_x,m_y):
        sound_player.increment_effects_volume()
    elif selected_button == MUSIC_BUTTON or menu_buttons[MUSIC_BUTTON].is_hovered(m_x,m_y):
        sound_player.increment_music_volume()

def decrement_option(m_x,m_y):
    if not settings_menu:
        return
    if selected_button == EFFECTS_BUTTON or menu_buttons[EFFECTS_BUTTON].is_hovered(m_x,m_y):
        sound_player.decrement_effects_volume()
    elif selected_button == MUSIC_BUTTON or menu_buttons[MUSIC_BUTTON].is_hovered(m_x,m_y):
        sound_player.decrement_music_volume()

def go_back_or_quit_prompt():
    if upgrade_menu:
        pass  #a card must be picked

    elif shop_menu:
        leave_shop()

    elif main_menu:
        enter_selected_option(QUIT_BUTTON)
    
    elif settings_menu:
        enter_selected_option(BACK_BUTTON)
    
    elif pause_menu:
        enter_selected_option(RESUME_BUTTON)

    elif yes_or_no_menu:
        enter_selected_option(NO_BUTTON)

    elif results_menu:
        use_results_button(1)

    elif map_select_menu:
        enter_selected_option(BACK_BUTTON)

def start_new_run():
    """Fade out of the menu into a new run (the start map is run_state.selected_start)."""
    global game_won
    global entering_game
    global in_game

    sound_player.play_menu_push_sound(new_game=True)
    sound_player.fadeout_music()
    settings.starting_new_game = True
    fade_overlay.fading_out = True
    game_won = False
    entering_game = True
    in_game = True

def enter_selected_option(used_button):
    global main_menu
    global map_select_menu
    global pause_menu
    global settings_menu
    global yes_or_no_menu
    global in_game
    global entering_game
    global going_to_main_menu
    global game_won
    global selected_button

    if used_button == NEW_GAME_BUTTON and not main_menu:
        start_new_run()  #results screen New run: straight into a run on the remembered start map
        selected_button = None
        return

    sound_player.play_menu_push_sound()

    if used_button == SETTINGS_BUTTON:
        main_menu = False
        settings_menu = True
        mask_slider_fill(sfx_slider_fill)
        mask_slider_fill(music_slider_fill)
    
    elif used_button == QUIT_BUTTON:
        main_menu = False
        yes_or_no_menu = True
    
    elif used_button == NEW_GAME_BUTTON:
        open_map_select()
    
    elif used_button == BACK_BUTTON:
        settings_menu = False
        map_select_menu = False
        game_won = False
        
        if not in_game:
            main_menu = True
        else:
            pause_menu = True
    
    elif used_button == RESUME_BUTTON:
        settings.starting_new_game = False
        entering_game = True

    elif used_button == LEAVE_GAME_BUTTON:
        pause_menu = False
        yes_or_no_menu = True

    elif used_button == NO_BUTTON:
        if in_game:
            pause_menu = True
            yes_or_no_menu = False
        else:
            yes_or_no_menu = False
            main_menu = True

    elif used_button == YES_BUTTON:
        if in_game:
            sound_player.fadeout_music()
            in_game = False
            going_to_main_menu = True
            fade_overlay.fading_out = True
        else:
            pygame.quit()
            exit()

    selected_button = None

def menu():
    global selected_button
    global last_screen
    global dragging_sfx_pip
    global dragging_music_pip
    global entering_game
    global going_to_main_menu
    global pause_menu
    global main_menu
    global yes_or_no_menu
    global results_menu
    global map_select_menu
    global upgrade_menu
    global shop_menu

    for button in menu_buttons.values():
        button.highlight = 0.0  #a button clicked to leave the menu last time must not still be lit
    while True:
        m_x, m_y = pygame.mouse.get_pos()
        m_x -= screen_width//2
        cursor.cursor.update()
        
        #Events
        click = False
        rclick = False

        if entering_game and fade_overlay.fading_out == False:
            entering_game = False
            pause_menu = True
            main_menu = False
            results_menu = False
            map_select_menu = False
            upgrade_menu = False
            shop_menu = False
            break

        if going_to_main_menu and fade_overlay.fading_out == False:
            sound_player.play_music(-1)
            going_to_main_menu = False
            yes_or_no_menu = False
            main_menu = True


        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                exit()
                
            if not fade_overlay.fading_out:
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_UP:
                        cycle_options_up()
                    elif event.key == pygame.K_DOWN:
                        cycle_options_down()
                    elif event.key == pygame.K_RIGHT:
                        if upgrade_menu or shop_menu:
                            cycle_options_down()  #next card / entry (not the volume under the mouse)
                        else:
                            increment_option(m_x,m_y)
                    elif event.key == pygame.K_LEFT:
                        if upgrade_menu or shop_menu:
                            cycle_options_up()
                        else:
                            decrement_option(m_x,m_y)
                    elif event.key == pygame.K_ESCAPE:
                        go_back_or_quit_prompt()
                    elif event.key == pygame.K_RETURN:
                        if upgrade_menu:
                            if upgrade_selected is not None:
                                use_upgrade_button(upgrade_selected)
                        elif shop_menu:
                            if shop_selected is not None:
                                use_shop_button(shop_selected)
                        elif results_menu:
                            if results_selected is not None:
                                use_results_button(results_selected)
                        elif map_select_menu:
                            if map_selected is not None:
                                use_map_button(map_selected)
                        elif selected_button:
                            enter_selected_option(selected_button)
                
                if event.type == pygame.MOUSEBUTTONDOWN:
                    if event.button == 1:
                        click = True
                        if not settings_menu:
                            pass  #the sliders are only drawn (and draggable) in the settings menu
                        elif sfx_slider_pip_rect.collidepoint(m_x,m_y):
                            dragging_sfx_pip = True
                        elif music_slider_pip_rect.collidepoint(m_x,m_y):
                            dragging_music_pip = True
                    elif event.button == 3:
                        rclick = True

                if event.type == pygame.MOUSEBUTTONUP:
                    if event.button == 1:
                        dragging_sfx_pip = False
                        dragging_music_pip = False

        #Keyboard selection belongs to the screen it was made on
        screen = current_screen()
        if screen != last_screen:
            selected_button = None
            last_screen = screen

        #Buttons animation
        if not fade_overlay.fading_out:
            if update_menu_buttons(m_x, m_y, click, rclick):
                click = False  #used (it may have opened another screen this frame): not again below

            if upgrade_menu:
                if any(button.is_hovered(m_x, m_y) for button in upgrade_buttons):
                    clear_upgrade_selection()  #the mouse takes over from the keyboard
                for index, button in enumerate(upgrade_buttons):
                    if button.update(m_x, m_y) and click:
                        use_upgrade_button(index)
                        break

            elif shop_menu:
                if any(button.is_hovered(m_x, m_y) for button in shop_buttons):
                    clear_shop_selection()  #the mouse takes over from the keyboard
                for index, button in enumerate(shop_buttons):
                    if button.update(m_x, m_y) and click:
                        use_shop_button(index)
                        break

            elif results_menu:
                if any(button.is_hovered(m_x, m_y) for button in results_buttons):
                    clear_results_selection()  #the mouse takes over from the keyboard
                for index, button in enumerate(results_buttons):
                    if button.update(m_x, m_y) and click:
                        use_results_button(index)
                        break

            elif map_select_menu:
                if any(button.is_hovered(m_x, m_y) for button in map_buttons):
                    clear_map_selection()  #the mouse takes over from the keyboard
                for index, button in enumerate(map_buttons):
                    if button.update(m_x, m_y) and click:
                        use_map_button(index)
                        break

            if dragging_sfx_pip or dragging_music_pip:
                zero_volume_pos = sfx_slider_bar_rect.center[0]-665/2
                volume = (m_x - zero_volume_pos)/665
                if volume < 0:
                    volume = 0
                elif volume > 1:
                    volume = 1            
                
                if dragging_sfx_pip:
                    sound_player.SFX_VOLUME = volume
                    sound_player.set_volume_for_all_sfx(volume)
                elif dragging_music_pip:
                    sound_player.MUSIC_VOLUME = volume
                    sound_player.set_music_volume(volume)

        #Background animation
        if not fade_overlay.fading_out:
            animate_background()

        #Drawing
        glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
        draw_menu_elements()
        cursor.cursor.cursor_w.draw_object(2000)
        if fade_overlay.fading_out:
            fade_overlay.fade_out()
        elif fade_overlay.fading_in:
            fade_overlay.fade_in()

        #Other
        pygame.display.flip()
        clock.tick(60)