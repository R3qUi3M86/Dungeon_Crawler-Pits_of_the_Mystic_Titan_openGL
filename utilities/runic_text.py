#Menu text drawn from fonts/ComicRunes.ttf in the blood palette: runic_glyphs renders the glyph maps (shape, height,
#shadow, halo) on the CPU once per text change; the gui shader's runic effect (3) lights and colours them.
#Create each RunicText once and change it with set_text(): every GL_wraper holds GL buffers that are never freed.
#Sizes in use: buttons ~62, screen titles ~61-66, the game title ~110.
from OpenGL.GL import glDeleteTextures, GL_NEAREST
from settings import screen_height
from sounds import sound_player
from utilities.opengl_menu_wraper import GL_wraper
from utilities.texture_loader import get_texture
from utilities.runic_glyphs import render_glyph_maps, PADDING

TEXT_EFFECT = 3
BUTTON_PALETTE = 0      #dark ruby, glows crimson with a red halo on hover / keyboard selection
TITLE_PALETTE = 1       #old blood, a step darker than the buttons
GAME_TITLE_PALETTE = 2  #old blood that glows evenly over the whole word, with a faint halo even at rest
HIGHLIGHT_STEP = 0.05   #per menu frame: ~20 frames (~0.33 s) from idle to fully lit, like the image buttons

class RunicText():
    def __init__(self, text, size, center, palette=TITLE_PALETTE):
        """center: menu coordinates (x relative to the screen centre, y from the top), like the menu rects."""
        self.size = size
        self.center = center
        self.palette = palette
        self.text = None
        self.rect = None
        self.hit_rect = None    #the glyph box: rect without the PADDING (the halo / shadow margin), used for hover
        self.wrapper: GL_wraper = None
        self.set_text(text)

    def set_text(self, text):
        """Re-render only when the text changed; the old texture is deleted, the quad is resized in place."""
        if text == self.text:
            return
        self.text = text
        surface = render_glyph_maps(text, self.size)
        self.rect = surface.get_rect(center=self.center)
        self.hit_rect = self.rect.inflate(-2*PADDING, -2*PADDING)
        texture = get_texture(surface, GL_NEAREST)  #pixel-aligned quad: nearest keeps the glyphs sharp (linear blurs them)

        if self.wrapper is None:
            self.wrapper = GL_wraper(self.rect, texture, None)
        else:
            glDeleteTextures(1, [self.wrapper.textures])
            self.wrapper.textures = texture
            self.wrapper.rect = self.rect
            self.wrapper.scale = [self.rect.width, self.rect.height, 1]
            self.wrapper.update_position((self.rect.centerx, screen_height//2 - self.rect.centery))

    def draw(self, depth, highlight=0.0, alpha=1.0):
        self.wrapper.draw_object(depth, alpha, effect=(TEXT_EFFECT, highlight, self.palette, 0))

class RunicButton(RunicText):
    """Clickable runic text: lights up while hovered or keyboard-selected, with the menu select sound."""
    def __init__(self, text, size, center):
        super().__init__(text, size, center, BUTTON_PALETTE)
        self.highlight = 0.0
        self.selected = False

    def is_hovered(self, m_x, m_y):
        return self.hit_rect.collidepoint(m_x, m_y)

    def update(self, m_x, m_y):
        """Animate the highlight; returns True while the mouse is over the button."""
        hovered = self.is_hovered(m_x, m_y)
        if hovered or self.selected:
            if self.highlight == 0:
                sound_player.play_menu_select_sound()
            self.highlight = min(1.0, self.highlight + HIGHLIGHT_STEP)
        else:
            self.highlight = max(0.0, self.highlight - HIGHLIGHT_STEP)
        return hovered

    def fade(self):
        """Dim towards idle without a hit test or sound: for buttons that are not on the current screen."""
        self.highlight = max(0.0, self.highlight - HIGHLIGHT_STEP)

    def draw(self, depth, alpha=1.0):
        super().draw(depth, self.highlight, alpha)
