from OpenGL.GL import *
import numpy as np
import shader
from texture_array_loader import get_all_textures
from profile import profile

#Geometry definitions  X,Y,Z         U,V         
quad_vertices = [-0.5, -0.5, 0.0,   0, 0,
                  0.5, -0.5, 0.0,   1, 0,
                  0.5,  0.5, 0.0,   1, 1,
                 -0.5,  0.5, 0.0,   0, 1]

quad_indices = [0, 1, 2, 2, 3, 0]

quad_vertices = np.array(quad_vertices, dtype=np.float32)
quad_indices = np.array(quad_indices, dtype=np.uint32)

#Array objects and buffers
VAO = glGenVertexArrays(5)
VBO = glGenBuffers(2)
EBO = glGenBuffers(1)

tilesVAO = VAO[0]
charVAO = VAO[1]
itemVAO = VAO[2]
projVAO = VAO[3]
uielemVAO = VAO[4]
VAOlist = [tilesVAO, charVAO, itemVAO, projVAO, uielemVAO]

quadVBO = VBO[0]
instancesVBO = VBO[1]

textures = get_all_textures()

#Shader uniforms
switcher_loc = glGetUniformLocation(shader, "switcher")
light_color_loc = glGetUniformLocation(shader, "lightColor")
light_pos_loc = glGetUniformLocation(shader, "lightPos")
light_shape_loc = glGetUniformLocation(shader, "lightShape")
light_intensity_loc = glGetUniformLocation(shader, "lightIntensity")
rotation_loc = glGetUniformLocation(shader, "rotation")
ambient_lght_loc = glGetUniformLocation(shader, "ambientLight")
lght_src_count = glGetUniformLocation(shader, "lightSourceCount")

#Quad buffer bindings and common atrib pointers
for objectVAO in VAOlist:
    glBindVertexArray(objectVAO)
    glBindBuffer(GL_ARRAY_BUFFER, VBO[0])
    glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
    glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, EBO)
    glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

    glEnableVertexAttribArray(0)
    glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(0))

    glEnableVertexAttribArray(1)
    glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 20, ctypes.c_void_p(12))

###Instance buffer data
def generate_and_bind_instance_buffer(sprites_list, sprite_type_index:int):
    buffer = []
    for sprite in sprites_list:
        buffer.append([sprite.color, sprite.position, sprite.z_pos, sprite.model, sprite.texture_index, sprite_type_index])

    inst_arr_len = len(buffer)
    np_buffer = np.array(buffer, dtype=np.float32).flatten()

    glBindVertexArray(objectVAO[sprite_type_index])
    glBindBuffer(GL_ARRAY_BUFFER, instancesVBO)
    glBufferData(GL_ARRAY_BUFFER, np_buffer.nbytes, np_buffer, GL_STATIC_DRAW)

    glEnableVertexAttribArray(2)
    glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
    glVertexAttribDivisor(2, 1)

    glEnableVertexAttribArray(3)
    glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(12))
    glVertexAttribDivisor(3, 1)

    glEnableVertexAttribArray(4)
    glVertexAttribPointer(4, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(24))
    glVertexAttribDivisor(4, 1)

    glEnableVertexAttribArray(5)
    glVertexAttribPointer(5, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(40))
    glVertexAttribDivisor(5, 1)

    glEnableVertexAttribArray(6)
    glVertexAttribPointer(6, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(56))
    glVertexAttribDivisor(6, 1)
    
    glEnableVertexAttribArray(7)
    glVertexAttribPointer(7, 4, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(72))
    glVertexAttribDivisor(7, 1)

    glEnableVertexAttribArray(8)
    glVertexAttribPointer(8, 2, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(88))
    glVertexAttribDivisor(8, 1)

    glEnableVertexAttribArray(9)
    glVertexAttribPointer(9, 1, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(96))
    glVertexAttribDivisor(9, 1)

    glBindTexture(GL_TEXTURE_2D_ARRAY, textures[sprite_type_index])

    return inst_arr_len


def render_sprites_list(sprites_list, sprite_type_index):
    inst_arr_len = generate_and_bind_instance_buffer(sprites_list, sprite_type_index)

    glUniform1i(switcher_loc, 4) #if condition for UI ELEMENTS; all others switcher = 3
    glDrawElementsInstanced(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None, inst_arr_len)

def set_lights():
    # light_source_color = [1.0, 1.0, 1.0]
    # light_pos = pyrr.Vector3([0.0,0.0,1.0])

    # light_translation = pyrr.matrix44.create_from_translation(pyrr.Vector3([light_pos[0],light_pos[1],light_pos[2]]))
    # quad_translation = pyrr.matrix44.create_from_translation(pyrr.Vector3([0,0,0]))

    # scale = pyrr.matrix44.create_from_scale(pyrr.Vector3([1, 1, 1]))
    # scale2 = pyrr.matrix44.create_from_scale(pyrr.Vector3([0.1, 0.1, 0.1]))

    # glUniform3f(light_color_loc, light_source_color[0], light_source_color[1], light_source_color[2])
    # glUniform2f(light_shape_loc, 8.0, 4.4)
    # glUniform1f(light_intensity_loc, 1)
    # glUniform1f(ambient_lght_loc, 0.2)
    # glUniform1i(lght_src_count, 3)
    pass