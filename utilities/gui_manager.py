from entities.characters.player import Hero

class GuiManager():
    def __init__(self, hero: Hero):
        self.hero = hero
        self.primary_gui_elements = self.create_primary_gui_elements()
        
    def create_primary_gui_elements(self):
        pass