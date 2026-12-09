import math

from OpenGL.GL import glDeleteTextures
from gui.gui_abstract_element import GuiElement
from utilities.texture_loader import get_texture
from fonts.fonts import pickup_runic_font


ELITE_LABEL_NAME_DISTANCE = 300  #px from the hero within which the name shows next to the numeral
ELITE_LABEL_HEAD = 0.42          #label bottom above the quad centre, in quad heights (just over the head)
ELITE_LABEL_ALPHA = 0.85
ELITE_LABEL_DEPTH = 9980         #under the HUD text (9990) and the cursor
ELITE_LABEL_LIGHTEN = 0.35       #mix of the family tint towards white, so dark tints stay readable

class GuiEliteLabel(GuiElement):
    """A world-anchored label over an elite monster: its tier numeral always, plus its name near the hero.
    Both textures are made once here; delete() frees them (GuiManager.sync_elite_labels)."""
    def __init__(self, monster, hero):
        self.monster = monster
        self.hero = hero
        tint = [int(255 * (c + (1 - c) * ELITE_LABEL_LIGHTEN)) for c in monster.elite.tint]
        numeral = monster.elite.numeral
        self.numeral_texture, self.numeral_size = self.make_texture(numeral, tint)
        self.name_texture, self.name_size = self.make_texture(numeral + "  " + monster.elite.display_name(monster.NAME), tint)
        super().__init__(
            [0, 0, 0, 0],
            [0, 0, ELITE_LABEL_DEPTH],
            [self.numeral_size[0], self.numeral_size[1], 1],
            [0, 0],
            [0, 0, 0, 0],
            self.numeral_texture)

    @staticmethod
    def make_texture(text, color):
        surf = pickup_runic_font.render(text, True, color)
        return get_texture(surf), surf.get_size()

    def is_shown(self):
        monster = self.monster
        return monster.is_living and not getattr(monster, "is_fallen", False) and not monster.is_sinking and not monster.is_vanished()

    def update(self):
        if not self.is_shown():
            self.color[3] = 0  #fully transparent: the gui shader discards it
            return
        monster = self.monster
        dx = monster.map_position[0] - self.hero.map_position[0]
        dy = monster.map_position[1] - self.hero.map_position[1]
        if math.hypot(dx, dy) < ELITE_LABEL_NAME_DISTANCE:
            self.texture, size = self.name_texture, self.name_size
        else:
            self.texture, size = self.numeral_texture, self.numeral_size
        self.scale = [size[0], size[1], 1]
        #the camera centres on the hero (gui space: origin at the screen centre, y up like the map)
        quad_height = monster.scale_vector[1]
        centre_y = monster.map_position[1] - monster.IMAGE_DISPLAY_CORRECTION
        self.translation = [round(dx), round(centre_y - self.hero.map_position[1] + quad_height * ELITE_LABEL_HEAD + size[1] / 2), ELITE_LABEL_DEPTH]
        self.color[3] = ELITE_LABEL_ALPHA

    def delete(self):
        glDeleteTextures(2, [self.numeral_texture, self.name_texture])
