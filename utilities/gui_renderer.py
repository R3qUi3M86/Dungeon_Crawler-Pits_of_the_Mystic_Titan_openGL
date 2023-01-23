import utilities.shader as shader

from OpenGL.GL import *
from typing import List
from primitives.quad import *
from gui.gui_abstract_element import GuiElement


VAO = glGenVertexArrays(1)
VBO = glGenBuffers(2)
EBO = glGenBuffers(1)


def bind_primary_buffer_data():
        glBindVertexArray(VAO)
        glBindBuffer(GL_ARRAY_BUFFER, VBO[0])
        glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, EBO)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

        for i in range(7):
            glEnableVertexAttribArray(i)
            if i >= 2:
                glVertexAttribDivisor(i, 1)
        
        glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(0))
        glVertexAttribPointer(1, 2, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(12))
        glBindBuffer(GL_ARRAY_BUFFER, VBO[1])


def render_static_elements(elements: List[GuiElement]):
    glBindVertexArray(VAO)
    
    for element in elements:
        buffer_data = element.get_buffer_data()
        glBindTexture(GL_TEXTURE_2D_ARRAY, element.texture)
        glBufferData(GL_ARRAY_BUFFER, buffer_data.nbytes, buffer_data, GL_DYNAMIC_DRAW)
        
        glVertexAttribPointer(2, 4, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(0))
        glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(16))
        glVertexAttribPointer(4, 3, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(28))
        glVertexAttribPointer(5, 2, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(40))
        glVertexAttribPointer(6, 4, GL_FLOAT, GL_FALSE, 64, ctypes.c_void_p(48))

        glUniform1i(shader.switcher_loc2, 0)
        glDrawElements(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None)


bind_primary_buffer_data()