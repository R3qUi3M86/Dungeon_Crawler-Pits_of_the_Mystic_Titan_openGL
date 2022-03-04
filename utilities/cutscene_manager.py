import pyrr
import math
from utilities import level_painter
from utilities import entity_manager
from utilities.constants import *
from utilities import t_ctrl
from utilities import instance_renderer
from entities.effect import Effect
from sounds import sound_player

narrator_text = ["You have played this game too long mortal!","Are you ready to die???", "(Spell Chanting)"]

playing_cutscene = False

narrator_voice_lines = [sound_player.game_too_long_sound, sound_player.ready_to_die_sound, sound_player.spell_chant_sound]
narrator_line_1 = False
narrator_line_2 = False
voice_line_timer = 0

init_cutscene_animation = False

cutscene_tile_index = None
cutscene_map_pos = None

boss_entry_animation_index = 0
boss_entry_animation_timer = 0
boss_entry_animation_timer_limit = 10

portal_tick = 0
portal_effect = None

boss_entering = False

boss_sprite = None

scale_matrix = pyrr.matrix44.create_from_scale(pyrr.Vector3([256, 256, 1]))

def play_cutscene(cutscene_type):
    if cutscene_type == BOSS_ENTRY:
        play_boss_entry_cutscene()

def play_boss_entry_cutscene():
    global narrator_text
    global narrator_line_1
    global narrator_line_2

    global playing_cutscene
    global init_cutscene_animation
    global voice_line_timer

    global boss_entering
    global portal_effect

    global cutscene_tile_index
    global cutscene_map_pos

    global boss_entry_animation_index
    global boss_entry_animation_timer

    if init_cutscene_animation == False:
        if voice_line_timer == 0:
            sound_player.fadeout_music()
            deactivate_all_monsters()
            narrator_voice_lines[0].play()
        elif voice_line_timer >= 5 and not narrator_line_1: 
            narrator_line_1 = True
            narrator_voice_lines[1].play()
        elif voice_line_timer >= 8.5 and not narrator_line_2: 
            narrator_line_2 = True
            narrator_voice_lines[2].play()
        elif voice_line_timer >= 12:
            init_cutscene_animation = True
        voice_line_timer += 0.02 * t_ctrl.dt

    else:
        if portal_effect is None:
            cutscene_tile_index = level_painter.cutscene_place_index
            sound_player.portal_open_sound.play()
            sound_player.play_music(4)
            portal_effect = Effect(cutscene_tile_index, PORTAL_EFF)
            portal_effect.set_open_duration(14)
            entity_manager.effect_sprite_list.append(portal_effect)

        if portal_effect.portal_open_time >= 3 and not boss_entering:
            set_boss()
            deactivate_all_monsters()
            boss_entering = True

        elif boss_entering and not portal_effect.portal_is_closing:
            update_boss_entry_animation()
            boss_entry_animation_timer += 0.02 * t_ctrl.dt
            if boss_entry_animation_timer >= boss_entry_animation_timer_limit:
                finish_boss_entry_animation()
        
        elif portal_effect.portal_is_closing and portal_effect.animation_index == 0:
            reset_cutscene_flags()

def set_boss():
    global boss_sprite

    entity_manager.summon_new_monster(IRON_LICH,(cutscene_tile_index[0]-1, cutscene_tile_index[1]),BOSS_ENTRY)
    boss_sprite = entity_manager.far_proximity_character_sprites_list[-1]
    boss_sprite.texture_no[1] = 243
    boss_sprite.alpha_thresh = 0.58
    boss_sprite.speed_vector = (0,-0.08)
    boss_sprite.update_position_and_detect_collisions()
    instance_renderer.update_character_temp_instance_buffer(boss_sprite, instance_renderer.ADD)
    instance_renderer.update_character_instance_buffer()

def update_boss_entry_animation():
    boss_sprite.speed_vector = (0,-0.08)
    boss_sprite.update_position_and_detect_collisions()
    boss_sprite.alpha_thresh = boss_sprite.alpha_thresh - 0.00116
    boss_sprite.translation_matrix = pyrr.matrix44.create_from_translation(pyrr.Vector3([math.floor(boss_sprite.map_position[0]),math.floor(boss_sprite.map_position[1]-boss_sprite.IMAGE_DISPLAY_CORRECTION),0]))
    boss_sprite.model = pyrr.matrix44.multiply(scale_matrix, boss_sprite.translation_matrix).flatten()
    instance_renderer.update_character_temp_instance_buffer(boss_sprite, instance_renderer.REMOVE)
    instance_renderer.update_character_temp_instance_buffer(boss_sprite, instance_renderer.ADD)
    instance_renderer.update_character_instance_buffer()

def finish_boss_entry_animation():
    boss_sprite.speed_vector = (0, 0)
    boss_sprite.texture_no[1] = 0
    boss_sprite.alpha_thresh = 0

def deactivate_all_monsters():
    for monster in entity_manager.far_proximity_character_sprites_list:
        monster.deactivate()

def overkill_kill_all_monsters():
    for monster in entity_manager.far_proximity_character_sprites_list:
        if not monster.is_dead:
            monster.take_damage(2*monster.maxhealth)

def destroy_all_projectiles():
    for projectile in entity_manager.far_proximity_projectile_sprites_list:
        if not projectile.is_disintegrating:
            projectile.is_disintegrating = True

def reset_cutscene_flags():
    global narrator_text
    global narrator_line_1
    global narrator_line_2
    global playing_cutscene
    global init_cutscene_animation
    global voice_line_timer
    global boss_entering
    global cutscene_tile_index
    global cutscene_map_pos

    global boss_entry_animation_index
    global boss_entry_animation_timer
    global boss_sprite
    global portal_effect

    narrator_text = ["You have played this game too long mortal!","Are you ready to die???", "(Spell Chanting)"]
    narrator_line_1 = False
    narrator_line_2 = False
    playing_cutscene = False
    init_cutscene_animation = False
    voice_line_timer = 0
    boss_entering = False
    cutscene_tile_index = None
    cutscene_map_pos = None
    boss_entry_animation_index = 0
    boss_entry_animation_timer = 0
    boss_sprite = None
    portal_effect = None



