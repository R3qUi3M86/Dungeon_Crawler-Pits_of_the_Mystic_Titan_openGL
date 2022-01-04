from OpenGL.GL import glUseProgram, glClearColor, glEnable, glBlendFunc, GL_DEPTH_TEST, GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA
from OpenGL.GL.shaders import compileProgram, compileShader
import pyrr

#Vertex shader definition
vertex_src = """
# version 330 core

layout(location = 0) in vec3 a_position;
layout(location = 1) in vec3 a_color;
layout(location = 2) in vec2 a_texture;

uniform mat4 model; // combined translation and rotation
uniform mat4 projection;
uniform mat4 view;

out vec3 v_color;
out vec2 v_texture;

void main()
{
    gl_Position = projection * view * model * vec4(a_position, 1.0);
    v_texture = a_texture;
    v_color = a_color;
}
"""

#Fragment shader definition
fragment_src = """
# version 330 core

in vec3 v_color;
in vec2 v_texture;

out vec4 out_color;
uniform int switcher;
uniform float alpha;
uniform sampler2D s_texture;

void main()
{
    if (switcher == 0){
        out_color = texture(s_texture, v_texture);
    }
    else if (switcher == 1){
        out_color = vec4(v_color, 1.0);
    }
    else if (switcher == 2){
        out_color = texture(s_texture, v_texture) * vec4(1.0f,1.0f,1.0f, alpha);
    }
}
"""

shader = None
projection = None
look_at_matrix = None

#Shader program compilation
def prepare_GL_env():
    global shader
    global projection
    global look_at_matrix

    shader = compileProgram(compileShader(vertex_src, GL_VERTEX_SHADER), compileShader(fragment_src, GL_FRAGMENT_SHADER))

    projection = pyrr.matrix44.create_orthogonal_projection_matrix(0, 1280, 0, -720, 0, 3000)
    look_at_matrix = pyrr.matrix44.create_look_at(pyrr.Vector3([0, 0, 3000]), pyrr.Vector3([0, 0, 0]), pyrr.Vector3([0, 1, 0]))

    glUseProgram(shader)
    glClearColor(0,0.1,0.1,1)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)

