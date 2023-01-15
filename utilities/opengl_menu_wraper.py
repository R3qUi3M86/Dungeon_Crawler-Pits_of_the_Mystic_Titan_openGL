import pyrr
from OpenGL.GL import *
import numpy as np
from settings import *
from utilities import shader
from utilities.constants import *

#Geometry definitions   XYZ             UV       OFFSET XYZ
quad_vertices = [-0.5, -0.5, 0.0,   0.0, 0.0,   0.0, 0.0, 0.0,
                  0.5, -0.5, 0.0,   1.0, 0.0,   0.0, 0.0, 0.0,
                  0.5,  0.5, 0.0,   1.0, 1.0,   0.0, 0.0, 0.0,
                 -0.5,  0.5, 0.0,   0.0, 1.0,   0.0, 0.0, 0.0]

quad_indices = [0, 1, 2, 2, 3, 0]

quad_vertices = np.array(quad_vertices, dtype=np.float32)
quad_indices = np.array(quad_indices, dtype=np.uint32)

class GL_wraper():
    def __init__(self, rect, textures, anim_indices, shader, proj_matrix, look_at_matrix):
        self.rect = rect
        self.textures = textures
        self.anim_indices = anim_indices
        self.shader = shader
        self.projection = proj_matrix
        self.look_at_matrix = look_at_matrix
        self.scale = pyrr.matrix44.create_from_scale(pyrr.Vector3([rect.width, rect.height, 1]))
        self.pos_x=self.rect.centerx
        self.pos_y=screen_height-self.rect.centery

        self.VAO = glGenVertexArrays(1)
        self.VBO = glGenBuffers(2)
        self.EBO = glGenBuffers(1)

        self.bind_buffer_data()

    def update(self, anim_indices):
        #self.rect = rect
        self.anim_indices = anim_indices

    def update_position(self, position):
        self.pos_x=position[0]
        self.pos_y=position[1]

    def update_textures(self, textures):
        self.textures = textures

    def draw_object(self, depth, alpha=1.0, switcher=0):
        self.translation = pyrr.matrix44.create_from_translation([self.pos_x,self.pos_y,depth])
        self.model = pyrr.matrix44.multiply(self.scale,self.translation)
        self.model_arr = np.array(np.hstack([[0, 0, 0, 1], self.model.flatten(), [0,0], TYPE_UIELEM]), dtype=np.float32)

        glBindVertexArray(self.VAO)
        glBindTexture(GL_TEXTURE_2D_ARRAY, self.get_current_texture())

        glBindBuffer(GL_ARRAY_BUFFER, self.VBO[1])
        glBufferData(GL_ARRAY_BUFFER, self.model_arr.nbytes, self.model_arr, GL_STATIC_DRAW)

        glEnableVertexAttribArray(2)
        glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
        glVertexAttribDivisor(2, 1)
        glEnableVertexAttribArray(4)
        glVertexAttribPointer(4, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(16))
        glVertexAttribDivisor(4, 1)
        glEnableVertexAttribArray(5)
        glVertexAttribPointer(5, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(32))
        glVertexAttribDivisor(5, 1)
        glEnableVertexAttribArray(6)
        glVertexAttribPointer(6, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(48))
        glVertexAttribDivisor(6, 1)
        glEnableVertexAttribArray(7)
        glVertexAttribPointer(7, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(64))
        glVertexAttribDivisor(7, 1)
        glEnableVertexAttribArray(8)
        glVertexAttribPointer(8, 2, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(80))
        glVertexAttribDivisor(8, 1)
        glEnableVertexAttribArray(9)
        glVertexAttribPointer(9, 1, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(88))
        glVertexAttribDivisor(9, 1)

        glUniform1i(shader.switcher_loc, switcher)
        glUniform1f(shader.alpha_loc, alpha)

        glDrawElements(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None)

    #Quad buffer bindings and atrib pointers
    def bind_buffer_data(self):
        glBindVertexArray(self.VAO)
        glBindBuffer(GL_ARRAY_BUFFER, self.VBO[0])
        glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, self.EBO)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

        glEnableVertexAttribArray(0)
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(0))

        glEnableVertexAttribArray(1)
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(12))

        glEnableVertexAttribArray(3)
        glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(20))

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