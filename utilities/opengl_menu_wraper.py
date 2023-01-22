import pyrr
from OpenGL.GL import *
import numpy as np
from settings import *
from utilities import shader
from utilities.constants import *

#Geometry definitions   XYZ             UV
quad_vertices = [-0.5, -0.5, 0.0,   0.0, 0.0,
                  0.5, -0.5, 0.0,   1.0, 0.0,
                  0.5,  0.5, 0.0,   1.0, 1.0,
                 -0.5,  0.5, 0.0,   0.0, 1.0]

quad_indices = [0, 1, 2, 2, 3, 0]

quad_vertices = np.array(quad_vertices, dtype=np.float32)
quad_indices = np.array(quad_indices, dtype=np.uint32)

class GL_wraper():
    def __init__(self, rect, textures, anim_indices):
        self.rect = rect
        self.color = [0, 0, 0, 1]
        self.textures = textures
        self.anim_indices = anim_indices
        self.scale = [rect.width, rect.height, 1]
        self.pos_x=self.rect.centerx
        self.pos_y=screen_height//2-self.rect.centery

        self.VAO = glGenVertexArrays(1)
        self.VBO = glGenBuffers(2)
        self.EBO = glGenBuffers(1)

        self.bind_buffer_data()

    def update(self, anim_indices):
        self.anim_indices = anim_indices

    def update_position(self, position):
        self.pos_x=position[0]
        self.pos_y=position[1]

    def update_textures(self, textures):
        self.textures = textures

    def draw_object(self, depth, alpha=1.0, switcher=0):
        self.color[3] = alpha
        buffer_data = np.array(
            [self.color[0], self.color[1], self.color[2], self.color[3], 
             self.pos_x, self.pos_y, depth, 
             self.scale[0], self.scale[1], self.scale[2], 
             0, 0], 
             dtype=np.float32)

        glBindVertexArray(self.VAO)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.get_current_texture())

        glBufferData(GL_ARRAY_BUFFER, buffer_data.nbytes, buffer_data, GL_DYNAMIC_DRAW)
        
        glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, 48, ctypes.c_void_p(0))
        glVertexAttribDivisor(2, 1)
        
        glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 48, ctypes.c_void_p(16))
        glVertexAttribDivisor(3, 1)
        
        glVertexAttribPointer(4, 3, GL_FLOAT, GL_FALSE, 48, ctypes.c_void_p(28))
        glVertexAttribDivisor(4, 1)
        
        glVertexAttribPointer(5, 2, GL_FLOAT, GL_FALSE, 48, ctypes.c_void_p(40))
        glVertexAttribDivisor(5, 1)

        glUniform1i(shader.switcher_loc2, switcher)
        glDrawElements(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None)

    #Quad buffer bindings and atrib pointers
    def bind_buffer_data(self):
        glBindVertexArray(self.VAO)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO[0])
        glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.EBO)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

        for i in range(6):
            glEnableVertexAttribArray(i)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(0))
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(12))
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO[1])


    def get_current_texture(self):
        if self.anim_indices == None:
            return self.textures
        elif type(self.anim_indices) is int:
            return self.textures[self.anim_indices]
        elif type(self.anim_indices) is list:
            if len(self.anim_indices) == 2:
                return self.textures[self.anim_indices[0]][self.anim_indices[1]]
            elif len(self.anim_indices) == 3:
                return self.textures[self.anim_indices[0]][self.anim_indices[1]][self.anim_indices[2]]