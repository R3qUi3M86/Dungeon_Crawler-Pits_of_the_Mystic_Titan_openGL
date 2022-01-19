import pygame
from pygame import *
from OpenGL.GL import *
from OpenGL.GL.shaders import compileProgram, compileShader
import numpy as np
import math
import pyrr
import shader
from texture_array_loader import get_texture
from texture_array_loader import generate_texture_indices_buffer
from profile import profile
#from PIL import Image

#Geometry definitions  X,Y,Z         U,V     NORMALS XYZ
quad_vertices = [-0.5, -0.5, 0.0,   0, 0,   0.0, 0.0, 1.0,
                  0.5, -0.5, 0.0,   1, 0,   0.0, 0.0, 1.0,
                  0.5,  0.5, 0.0,   1, 1,   0.0, 0.0, 1.0,
                 -0.5,  0.5, 0.0,   0, 1,   0.0, 0.0, 1.0]

quad_indices = [0, 1, 2, 2, 3, 0]

quad_vertices = np.array(quad_vertices, dtype=np.float32)
quad_indices = np.array(quad_indices, dtype=np.uint32)

#Array objects
VAO = glGenVertexArrays(5)
VBO = glGenBuffers(5)
EBO = glGenBuffers(5)

tilesVAO = VAO[0]
charVAO = VAO[1]
itemVAO = VAO[2]
projVAO = VAO[3]
uielemVAO = VAO[4]
VAOlist = [tilesVAO, charVAO, itemVAO, projVAO, uielemVAO]

tilesVBO = VBO[0]
charVBO = VBO[1]
itemVBO = VBO[2]
projVBO = VBO[3]
uielemVBO = VBO[4]
VBOlist = [tilesVBO, charVBO, itemVBO, projVBO, uielemVBO]

tilesEBO = EBO[0]
charEBO = EBO[1]
itemEBO = EBO[2]
projEBO = EBO[3]
uielemEBO = EBO[4]
EBOlist = [tilesEBO, charEBO, itemEBO, projEBO, uielemEBO]

########Quad buffer bindings and atrib pointers#############
glBindVertexArray(VAO[1])
glBindBuffer(GL_ARRAY_BUFFER, VBO[1])
glBufferData(GL_ARRAY_BUFFER, quad_vertices.nbytes, quad_vertices, GL_STATIC_DRAW)
glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, EBO[1])
glBufferData(GL_ELEMENT_ARRAY_BUFFER, quad_indices.nbytes, quad_indices, GL_STATIC_DRAW)

glEnableVertexAttribArray(0)
glVertexAttribPointer(0, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(0))

glEnableVertexAttribArray(2)
glVertexAttribPointer(2, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(12))

glEnableVertexAttribArray(3)
glVertexAttribPointer(3, 3, GL_FLOAT, GL_FALSE, 32, ctypes.c_void_p(20))

###Instance buffer data
#Offset buffer
instance_offset_array = []
for i in range(11):
    for j in range(11):
        translation = pyrr.Vector3([i-5,j-5,0])
        instance_offset_array.append(translation)

inst_arr_len = len(instance_offset_array)
instance_offset_array = np.array(instance_offset_array, np.float32).flatten()

instVBO_pos = glGenBuffers(1)
glBindBuffer(GL_ARRAY_BUFFER, instVBO_pos)
glBufferData(GL_ARRAY_BUFFER, instance_offset_array.nbytes, instance_offset_array, GL_STATIC_DRAW)

glEnableVertexAttribArray(4)
glVertexAttribPointer(4, 3, GL_FLOAT, GL_FALSE, 0, ctypes.c_void_p(0))
glVertexAttribDivisor(4, 1)

#Texture buffer
generate_texture_indices_buffer()

#Texture params
glBindVertexArray(VAO[1])
texture = glGenTextures(1)
texture = get_texture(pygame.image.load("array_img.png").convert_alpha(), texture)

glUseProgram(shader.shader)
glClearColor(0,0.1,0.1,1)

model_loc = glGetUniformLocation(shader, "model")
view_loc = glGetUniformLocation(shader, "view")
proj_loc = glGetUniformLocation(shader, "projection")
switcher_loc = glGetUniformLocation(shader, "switcher")
light_color_loc = glGetUniformLocation(shader, "lightColor")
light_pos_loc = glGetUniformLocation(shader, "lightPos")
light_shape_loc = glGetUniformLocation(shader, "lightShape")
light_intensity_loc = glGetUniformLocation(shader, "lightIntensity")
rotation_loc = glGetUniformLocation(shader, "rotation")
ambient_lght_loc = glGetUniformLocation(shader, "ambientLight")
lght_src_count = glGetUniformLocation(shader, "lightSourceCount")

projection = pyrr.matrix44.create_perspective_projection_matrix(45, 1280/720, 1, 1000)
#projection = pyrr.matrix44.create_orthogonal_projection_matrix(-5, 5, -5, 5, -1000, 1000)

look_at_matrix = pyrr.matrix44.create_look_at(pyrr.Vector3([0, 0, 10]), pyrr.Vector3([0, 0, 0]), pyrr.Vector3([0, 1, 0]))

light_source_color = [1.0, 1.0, 1.0]
light_pos = pyrr.Vector3([0.0,0.0,1.0])

light_translation = pyrr.matrix44.create_from_translation(pyrr.Vector3([light_pos[0],light_pos[1],light_pos[2]]))
quad_translation = pyrr.matrix44.create_from_translation(pyrr.Vector3([0,0,0]))

scale = pyrr.matrix44.create_from_scale(pyrr.Vector3([1, 1, 1]))
scale2 = pyrr.matrix44.create_from_scale(pyrr.Vector3([0.1, 0.1, 0.1]))

glUniformMatrix4fv(proj_loc, 1, GL_FALSE, projection)

glUniform3f(light_color_loc, light_source_color[0], light_source_color[1], light_source_color[2])
glUniform2f(light_shape_loc, 8.0, 4.4)
glUniform1f(light_intensity_loc, 1)
glUniform1f(ambient_lght_loc, 0.2)
glUniform1i(lght_src_count, 3)



def draw_quads():
    glBindVertexArray(VAO[1])
    glUniform1i(switcher_loc, 0)
    
    glUniformMatrix4fv(model_loc, 1, GL_FALSE, quad_translation) 
    # glDrawElements(GL_TRIANGLES, len(quad_indices), GL_UNSIGNED_INT, None)  
    glDrawElementsInstanced(GL_TRIANGLES, len(cube_indices), GL_UNSIGNED_INT, None, inst_arr_len)

while 1:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)
            quit()
            exit()

        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_LEFT:
                glTranslatef(-0.5,0,0)
            if event.key == pygame.K_RIGHT:
                glTranslatef(0.5,0,0)
            if event.key == pygame.K_DOWN:
                glTranslatef(0,-0.5,0)
            if event.key == pygame.K_UP:
                glTranslatef(0,0.5,0)

        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button == 4:
                glTranslatef(0,0,0.5)
            if event.button == 5:
                glTranslatef(0,0,-0.5)

    glClear(GL_COLOR_BUFFER_BIT|GL_DEPTH_BUFFER_BIT)


    cam_X = math.sin(pygame.time.get_ticks()/1000) * 10
    cam_Z = math.cos(pygame.time.get_ticks()/1000) * 10


    glUniformMatrix4fv(view_loc, 1, GL_FALSE, look_at_matrix)

    l_pos_x = math.sin(pygame.time.get_ticks()/1200) * 5
    l_pos_y = math.sin(pygame.time.get_ticks()/1000) * 5

    light_pos1 = [l_pos_x,0,1.0]
    light_pos2 = [0,l_pos_y,1.0]
    light_pos3 = [l_pos_x/3,l_pos_y/3,1.0]
    light_translation1 = pyrr.matrix44.create_from_translation(pyrr.Vector3(light_pos1))
    light_translation2 = pyrr.matrix44.create_from_translation(pyrr.Vector3(light_pos2))
    light_translation3 = pyrr.matrix44.create_from_translation(pyrr.Vector3(light_pos3))
    
    light_model1 = pyrr.matrix44.multiply(scale2,light_translation1)
    light_model2 = pyrr.matrix44.multiply(scale2,light_translation2)
    light_model3 = pyrr.matrix44.multiply(scale2,light_translation3)

    glUniform3fv(light_pos_loc, 3, [light_pos1,light_pos2,light_pos3])
    #glUniform3f(light_pos_loc, light_pos1[0], light_pos1[1], light_pos1[2])

    
    glBindVertexArray(VAO[0])
    glUniform1i(switcher_loc, 2)
    glUniformMatrix4fv(model_loc, 1, GL_FALSE, light_model1) 
    glDrawElements(GL_TRIANGLES, len(cube_indices), GL_UNSIGNED_INT, None)
    glUniformMatrix4fv(model_loc, 1, GL_FALSE, light_model2) 
    glDrawElements(GL_TRIANGLES, len(cube_indices), GL_UNSIGNED_INT, None)
    glUniformMatrix4fv(model_loc, 1, GL_FALSE, light_model3) 
    glDrawElements(GL_TRIANGLES, len(cube_indices), GL_UNSIGNED_INT, None)

    draw_quads()

    theta += 3
    pygame.display.flip()

    clock.tick(60)