import numpy as np
from utilities.constants import *


class GuiElement():
    def __init__(self, color, trans, scale, tex_ind, shader_effect, texture=None):
        #GL buffer params
        self.color = color
        self.translation = trans
        self.scale = scale
        self.texture_index = tex_ind
        self.shader_effect = shader_effect

        #Texture
        self.texture = texture


    def get_buffer_data(self):
        return np.array(
            [self.color[0], self.color[1], self.color[2], self.color[3], 
             self.translation[0], self.translation[1], self.translation[2], 
             self.scale[0], self.scale[1], self.scale[2], 
             self.texture_index[0], self.texture_index[1],
             self.shader_effect[0], self.shader_effect[1], self.shader_effect[2], self.shader_effect[3]], 
             dtype=np.float32)


    def update(self):
        pass