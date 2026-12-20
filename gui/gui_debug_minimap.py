import pygame

from OpenGL.GL import GL_NEAREST, glDeleteTextures
from gui.gui_abstract_element import GuiElement
from utilities.texture_loader import get_texture
from utilities.constants import *
from utilities import far_rules
from settings import screen_width, screen_height


#Debug minimap (M): the whole floor, the hero, every living monster coloured by state, the projectiles and the screen
#rectangle, with a line of counts under it. Off-screen behaviour (update-window-rework) can be watched with it.
enabled = False  #module level: the on/off state survives floor changes (main.toggle_debug_minimap)

MINIMAP_BOX = 360            #px: the map is scaled to fit this square
MINIMAP_MARGIN = 12          #px from the screen's top right corner
MINIMAP_DEPTH = 9995         #over the HUD text (9990), under the cursor (9999)
MINIMAP_REFRESH_MS = 200     #the moving parts are redrawn about 5 times a second
MINIMAP_FONT_SIZE = 14

WALL_COLOR = (45, 45, 55, 200)
FLOOR_COLOR = (120, 115, 105, 170)
LAVA_COLOR = (200, 80, 20, 200)
WATER_COLOR = (40, 80, 170, 200)
SCREEN_RECT_COLOR = (255, 255, 255, 140)
HERO_COLOR = (255, 255, 255, 255)
PROJECTILE_COLOR = (80, 230, 255, 255)
TEXT_COLOR = (230, 230, 230, 255)
TEXT_BG_COLOR = (0, 0, 0, 160)

IDLE = "idle"
AWAKE_NEAR = "near"
CHASING = "chasing"  #far, stepping towards the hero (utilities/far_manager.py)
WAITING = "waiting"  #far and awake, not one of the chasers (or no route)
BUSY = "busy"
SEARCHING = "search"
STATES = [IDLE, AWAKE_NEAR, CHASING, WAITING, BUSY, SEARCHING]
STATE_COLORS = {IDLE: (150, 150, 150, 255),
                AWAKE_NEAR: (255, 40, 40, 255),
                CHASING: (255, 160, 0, 255),
                WAITING: (90, 200, 90, 255),
                BUSY: (220, 60, 255, 255),
                SEARCHING: (255, 240, 60, 255)}


def monster_state(monster):
    if monster.is_busy():
        return BUSY
    if monster.monster_ai.is_idle:
        return IDLE
    if monster.monster_ai.is_searching:
        return SEARCHING
    if not monster.is_far:
        return AWAKE_NEAR
    return CHASING if monster.is_far_chasing else WAITING


class GuiDebugMinimap(GuiElement):
    """One texture: the floor background (drawn once) with the moving parts on top, remade every MINIMAP_REFRESH_MS.
    The previous texture is deleted each time; delete() frees the last one (GuiManager.release_textures)."""
    def __init__(self, hero):
        import utilities.level_painter as level_painter  #late, as the other managers
        self.hero = hero
        self.layout = level_painter.level_layout
        self.tile_size = level_painter.TILE_SIZE
        self.rows = len(self.layout)
        self.cols = len(self.layout[0])
        self.cell = max(1, MINIMAP_BOX // max(self.rows, self.cols))  #whole px per tile, so tiles stay sharp
        self.map_size = self.cols * self.cell, self.rows * self.cell
        self.fit = min(1.0, MINIMAP_BOX / max(self.map_size))  #a floor over MINIMAP_BOX tiles is shrunk on the GPU
        self.font = pygame.font.SysFont("consolas", MINIMAP_FONT_SIZE)
        self.text_height = self.font.get_linesize() + 4
        self.background = self.draw_background()
        self.last_refresh = -MINIMAP_REFRESH_MS
        super().__init__([1, 1, 1, 1], [0, 0, MINIMAP_DEPTH], [1, 1, 1], [0, 0], [0, 0, 0, 0], None)

    def draw_background(self):
        surface = pygame.Surface(self.map_size, pygame.SRCALPHA)
        for row_index, row in enumerate(self.layout):
            for col_index, cell in enumerate(row):
                if cell in WALL_LIKE:
                    color = WALL_COLOR
                elif cell == LAVA:
                    color = LAVA_COLOR
                elif cell == WATER:
                    color = WATER_COLOR
                else:
                    color = FLOOR_COLOR
                surface.fill(color, (col_index * self.cell, row_index * self.cell, self.cell, self.cell))
        return surface

    def to_minimap(self, map_position):
        """Map px (y up) -> minimap px (y down, row 0 at the top)."""
        return (int(map_position[0] / self.tile_size[X] * self.cell),
                int((self.rows - map_position[1] / self.tile_size[Y]) * self.cell))

    def update(self):
        now = pygame.time.get_ticks()
        if self.texture is not None and now - self.last_refresh < MINIMAP_REFRESH_MS:
            return
        self.last_refresh = now
        import utilities.entity_manager as entity_manager

        counts = dict.fromkeys(STATES, 0)
        dots = []
        for monster in entity_manager.all_monsters:
            if monster.is_dead:
                continue
            state = monster_state(monster)
            counts[state] += 1
            dots.append((self.to_minimap(monster.map_position), STATE_COLORS[state]))

        #the counts line, each count in its state's colour so it doubles as the legend
        def label(state):
            if state == CHASING:
                return f"{state} {counts[state]}/{far_rules.MAX_FAR_CHASERS}  "
            return f"{state} {counts[state]}  "
        parts = [self.font.render(label(state), True, STATE_COLORS[state]) for state in STATES]
        parts.append(self.font.render(f"proj {len(entity_manager.all_projectiles)}", True, PROJECTILE_COLOR))
        text_width = sum(part.get_width() for part in parts) + 8

        width = max(self.map_size[0], text_width)
        surface = pygame.Surface((width, self.map_size[1] + self.text_height), pygame.SRCALPHA)
        surface.blit(self.background, (0, 0))
        dot = max(2, self.cell)
        for (x, y), color in dots:
            surface.fill(color, (x - dot // 2, y - dot // 2, dot, dot))

        for projectile in entity_manager.all_projectiles:
            x, y = self.to_minimap(projectile.map_position)
            surface.fill(PROJECTILE_COLOR, (x, y, 1, 1))

        hero_x, hero_y = self.to_minimap(self.hero.map_position)
        half_w = int(screen_width / 2 / self.tile_size[X] * self.cell)
        half_h = int(screen_height / 2 / self.tile_size[Y] * self.cell)
        pygame.draw.rect(surface, SCREEN_RECT_COLOR, (hero_x - half_w, hero_y - half_h, 2 * half_w, 2 * half_h), 1)
        surface.fill(HERO_COLOR, (hero_x - dot // 2 - 1, hero_y - dot // 2 - 1, dot + 2, dot + 2))

        surface.fill(TEXT_BG_COLOR, (0, self.map_size[1], width, self.text_height))
        x = 4
        for part in parts:
            surface.blit(part, (x, self.map_size[1] + 2))
            x += part.get_width()

        if self.texture is not None:
            glDeleteTextures(1, [self.texture])
        self.texture = get_texture(surface, GL_NEAREST)

        width, height = surface.get_width() * self.fit, surface.get_height() * self.fit
        #gui space: origin at the screen centre, y up; the translation is the quad's centre
        self.scale = [width, height, 1]
        self.translation = [round(screen_width / 2 - MINIMAP_MARGIN - width / 2),
                            round(screen_height / 2 - MINIMAP_MARGIN - height / 2), MINIMAP_DEPTH]

    def delete(self):
        if self.texture is not None:
            glDeleteTextures(1, [self.texture])
            self.texture = None
