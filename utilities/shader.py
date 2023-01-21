import pyrr


from OpenGL.GL import glUniformMatrix4fv, glGetUniformLocation, glUseProgram, glClearColor, glEnable, glBlendFunc, GL_DEPTH_TEST, GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_FALSE
from OpenGL.GL.shaders import compileProgram, compileShader
from settings import screen_width, screen_height


#Vertex shader definition
vertex_src1 = """
# version 330 core

layout(location = 0) in vec3 a_position;
layout(location = 1) in vec2 a_texture_uv;
layout(location = 2) in vec4 a_color;
layout(location = 3) in vec3 a_offset;
layout(location = 4) in mat4 model;
layout(location = 8) in vec2 a_tex_index;
layout(location = 9) in float a_object_type;
layout(location = 10) in float a_alpha_threshold;
layout(location = 11) in vec4 a_effect_params;

uniform mat4 projection;
uniform mat4 view;

out vec4 v_color;
out vec2 v_texture;
out vec3 crnt_pos;
out float z_texture;
out float z_alpha_map;
out float alpha_threshold;
out vec4 effect_params;

mat4 BuildTranslation(vec3 delta)
{
    return mat4(1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                delta, 1.0);
}

mat4 BuildRotation(vec3 delta){
    return mat4(cos(radians(delta[2])), -sin(radians(delta[2])),  0.0, 0.0,
                sin(radians(delta[2])),  cos(radians(delta[2])),  0.0, 0.0,
                0.0,         0.0,         1.0, 0.0,
                0.0,         0.0,         0.0, 1.0);
}

mat4 BuildScale(vec3 delta){
    return mat4(delta[0], 0.0, 0.0, 0.0,
                0.0, delta[1], 0.0, 0.0,
                0.0, 0.0, delta[2], 0.0,
                0.0, 0.0, 0.0, 1.0);
}

void main()
{
    mat4 calc_model;
    if (a_object_type == 1 || a_object_type == 4){
        mat4 translation = BuildTranslation(model[0].xyz);
        mat4 rotation = BuildRotation(model[1].xyz);
        mat4 scale = BuildScale(model[2].xyz);
        calc_model = translation * rotation * scale;
    } else {
        calc_model = model;
    }
    crnt_pos = vec3(calc_model * vec4(a_position + a_offset, 1.0f));
    gl_Position = projection * view * vec4(crnt_pos, 1.0);
    v_texture = a_texture_uv;
    v_color = a_color;
    effect_params = a_effect_params;
    if (a_object_type == 0){
        z_texture = 20*a_tex_index.x + a_tex_index.y;
        z_alpha_map = 80;
        alpha_threshold = a_alpha_threshold;
    }
    else if ((a_object_type == 1) || (a_object_type == 2) || (a_object_type == 3) || (a_object_type == 4)){
        z_texture = a_tex_index.x;
        z_alpha_map = a_tex_index.y;
        alpha_threshold = a_alpha_threshold;
    } else {
        z_texture = a_tex_index.x;
        z_alpha_map = a_tex_index.y;
        alpha_threshold = a_alpha_threshold;
        effect_params = vec4(0);
    }
}
"""

#Fragment shader definition
fragment_src1 = """
# version 330 core

in vec4 v_color;
in vec2 v_texture;
in vec3 crnt_pos;
in float z_texture;
in float z_alpha_map;
in float alpha_threshold;
in vec4 effect_params;

out vec4 out_color;

uniform int switcher;
uniform sampler2DArray s_texture;
uniform vec4 lightColor;
uniform vec2 lightShape[100];
uniform float lightIntensity[100];
uniform float alpha;
uniform float ambientLight;
uniform int lightSourceCount;
uniform vec3 lightPos[100];

float calcPointLight(vec3 lightPos, float lightIntensity, vec2 lightShape){
    vec3 light_dir = normalize(abs(lightPos - crnt_pos));
    float fi = atan(light_dir.y/light_dir.x);
    float var1 = lightShape.y*cos(fi);
    float var2 = lightShape.x*sin(fi);
    float light_elipse_r = (lightShape.x*lightShape.y)/sqrt((var1*var1)+(var2*var2));
    vec2 lightDistance_xy = abs(lightPos.xy-crnt_pos.xy);
    float diffuse_component = max(light_elipse_r-length(lightDistance_xy), 0.0f);
    float diffuse_l = lightIntensity*diffuse_component/length(light_elipse_r);
    float diffuse = diffuse_l*diffuse_l;
    return diffuse;
}

vec4 dirBlur(sampler2DArray tex, vec2 uv)
{
    float samples = effect_params[0];
    float maxSamples = effect_params[1];
    float angle = effect_params[2];
    
    float strength = 0.2;
    float r = radians(angle);
    vec2 direction = vec2(sin(r), cos(r));
    vec2 blur_transl = direction*strength;
    vec4 result = vec4(0);
    
    float delta = 1.0 / float(samples);
    for(int i = 0; i < samples; i++)
    {
        float offset = i/float(maxSamples);
        vec4 texel = texture(tex, vec3(uv - vec2(blur_transl.x * offset, blur_transl.y * offset), z_texture));
        if (texel.a > 0.05){
            result += texel * delta;
        }
    }
    
    return result;  
}

void main()
{
    float diffuse = 0.0f;
    for (int i = 0; i < lightSourceCount; i++)
        diffuse += calcPointLight(lightPos[i], lightIntensity[i], lightShape[i]);
    
    diffuse = max(diffuse, ambientLight);

    if (switcher == 0){
        float effectNo = effect_params[3];
        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));
        
        if (effectNo == 1){
            texel = dirBlur(s_texture, v_texture);
        }

        vec4 alpha_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
        if (alpha_map_texel.r < alpha_threshold){
            discard;
        }
        
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.05){
            discard;
        }
        out_color = texel;
    }
    else if (switcher == 1){
        out_color = v_color;
    }
    else if (switcher == 2){
        out_color = texture(s_texture, vec3(v_texture, z_texture)) * vec4(1.0f,1.0f,1.0f, alpha);
    }
    else if (switcher == 3){
        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.05){
            discard;
        }
        out_color = texel * lightColor * diffuse;
    }
    else if (switcher == 4){
        vec4 alpha_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
        if (alpha_map_texel.r < alpha_threshold){
            discard;
        }

        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));        
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.8){
            discard;
        }
        out_color = texel * lightColor * diffuse;
    }
}
"""

vertex_src2 = """
# version 330 core

layout(location = 0) in vec3 a_position;
layout(location = 1) in vec2 a_texture_uv;
layout(location = 2) in vec4 a_color;
layout(location = 3) in vec3 a_offset;
layout(location = 4) in mat4 model;
layout(location = 8) in vec2 a_tex_index;
layout(location = 9) in float a_object_type;
layout(location = 10) in float a_alpha_threshold;
layout(location = 11) in vec4 a_effect_params;

uniform mat4 projection;
uniform mat4 view;

out vec4 v_color;
out vec2 v_texture;
out vec3 crnt_pos;
out float z_texture;
out float z_alpha_map;
out float alpha_threshold;
out vec4 effect_params;

mat4 BuildTranslation(vec3 delta)
{
    return mat4(1.0, 0.0, 0.0, 0.0,
                0.0, 1.0, 0.0, 0.0,
                0.0, 0.0, 1.0, 0.0,
                delta, 1.0);
}

mat4 BuildRotation(vec3 delta){
    return mat4(cos(radians(delta[2])), -sin(radians(delta[2])),  0.0, 0.0,
                sin(radians(delta[2])),  cos(radians(delta[2])),  0.0, 0.0,
                0.0,         0.0,         1.0, 0.0,
                0.0,         0.0,         0.0, 1.0);
}

mat4 BuildScale(vec3 delta){
    return mat4(delta[0], 0.0, 0.0, 0.0,
                0.0, delta[1], 0.0, 0.0,
                0.0, 0.0, delta[2], 0.0,
                0.0, 0.0, 0.0, 1.0);
}

void main()
{
    mat4 calc_model;
    if (a_object_type == 1 || a_object_type == 4){
        mat4 translation = BuildTranslation(model[0].xyz);
        mat4 rotation = BuildRotation(model[1].xyz);
        mat4 scale = BuildScale(model[2].xyz);
        calc_model = translation * rotation * scale;
    } else {
        calc_model = model;
    }
    crnt_pos = vec3(calc_model * vec4(a_position + a_offset, 1.0f));
    gl_Position = projection * view * vec4(crnt_pos, 1.0);
    v_texture = a_texture_uv;
    v_color = a_color;
    effect_params = a_effect_params;
    if (a_object_type == 0){
        z_texture = 20*a_tex_index.x + a_tex_index.y;
        z_alpha_map = 80;
        alpha_threshold = a_alpha_threshold;
    }
    else if ((a_object_type == 1) || (a_object_type == 2) || (a_object_type == 3) || (a_object_type == 4)){
        z_texture = a_tex_index.x;
        z_alpha_map = a_tex_index.y;
        alpha_threshold = a_alpha_threshold;
    } else {
        z_texture = a_tex_index.x;
        z_alpha_map = a_tex_index.y;
        alpha_threshold = a_alpha_threshold;
        effect_params = vec4(0);
    }
}
"""

#Fragment shader definition
fragment_src2 = """
# version 330 core

in vec4 v_color;
in vec2 v_texture;
in vec3 crnt_pos;
in float z_texture;
in float z_alpha_map;
in float alpha_threshold;
in vec4 effect_params;

out vec4 out_color;

uniform int switcher;
uniform sampler2DArray s_texture;
uniform vec4 lightColor;
uniform vec2 lightShape[100];
uniform float lightIntensity[100];
uniform float alpha;
uniform float ambientLight;
uniform int lightSourceCount;
uniform vec3 lightPos[100];

float calcPointLight(vec3 lightPos, float lightIntensity, vec2 lightShape){
    vec3 light_dir = normalize(abs(lightPos - crnt_pos));
    float fi = atan(light_dir.y/light_dir.x);
    float var1 = lightShape.y*cos(fi);
    float var2 = lightShape.x*sin(fi);
    float light_elipse_r = (lightShape.x*lightShape.y)/sqrt((var1*var1)+(var2*var2));
    vec2 lightDistance_xy = abs(lightPos.xy-crnt_pos.xy);
    float diffuse_component = max(light_elipse_r-length(lightDistance_xy), 0.0f);
    float diffuse_l = lightIntensity*diffuse_component/length(light_elipse_r);
    float diffuse = diffuse_l*diffuse_l;
    return diffuse;
}

vec4 dirBlur(sampler2DArray tex, vec2 uv)
{
    float samples = effect_params[0];
    float maxSamples = effect_params[1];
    float angle = effect_params[2];
    
    float strength = 0.2;
    float r = radians(angle);
    vec2 direction = vec2(sin(r), cos(r));
    vec2 blur_transl = direction*strength;
    vec4 result = vec4(0);
    
    float delta = 1.0 / float(samples);
    for(int i = 0; i < samples; i++)
    {
        float offset = i/float(maxSamples);
        vec4 texel = texture(tex, vec3(uv - vec2(blur_transl.x * offset, blur_transl.y * offset), z_texture));
        if (texel.a > 0.05){
            result += texel * delta;
        }
    }
    
    return result;  
}

void main()
{
    float diffuse = 0.0f;
    for (int i = 0; i < lightSourceCount; i++)
        diffuse += calcPointLight(lightPos[i], lightIntensity[i], lightShape[i]);
    
    diffuse = max(diffuse, ambientLight);

    if (switcher == 0){
        float effectNo = effect_params[3];
        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));
        
        if (effectNo == 1){
            texel = dirBlur(s_texture, v_texture);
        }

        vec4 alpha_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
        if (alpha_map_texel.r < alpha_threshold){
            discard;
        }
        
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.05){
            discard;
        }
        out_color = texel;
    }
    else if (switcher == 1){
        out_color = v_color;
    }
    else if (switcher == 2){
        out_color = texture(s_texture, vec3(v_texture, z_texture)) * vec4(1.0f,1.0f,1.0f, alpha);
    }
    else if (switcher == 3){
        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.05){
            discard;
        }
        out_color = texel * lightColor * diffuse;
    }
    else if (switcher == 4){
        vec4 alpha_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
        if (alpha_map_texel.r < alpha_threshold){
            discard;
        }

        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));        
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.8){
            discard;
        }
        out_color = texel * lightColor * diffuse;
    }
}
"""

entity_shader = None
gui_shader = None

projection = None
look_at_matrix1 = None
look_at_matrix2 = None

view_loc1 = None
proj_loc1 = None
switcher_loc1 = None
light_color_loc1 = None
light_pos_loc1 = None
light_shape_loc1 = None
light_intensity_loc1 = None
rotation_loc1 = None
ambient_lght_loc1 = None
lght_src_count1 = None
alpha_loc1 = None

view_loc2 = None
proj_loc2 = None
switcher_loc2 = None
light_color_loc2 = None
light_pos_loc2 = None
light_shape_loc2 = None
light_intensity_loc2 = None
rotation_loc2 = None
ambient_lght_loc2 = None
lght_src_count2 = None
alpha_loc2 = None

#Shader program compilation
def prepare_GL_env():
    global entity_shader
    global gui_shader

    global view_loc1
    global proj_loc1
    global switcher_loc1
    global light_color_loc1
    global light_pos_loc1
    global light_shape_loc1
    global light_intensity_loc1
    global ambient_lght_loc1
    global lght_src_count1
    global alpha_loc1

    global view_loc2
    global proj_loc2
    global switcher_loc2
    global light_color_loc2
    global light_pos_loc2
    global light_shape_loc2
    global light_intensity_loc2
    global ambient_lght_loc2
    global lght_src_count2
    global alpha_loc2

    entity_shader = compileProgram(compileShader(vertex_src1, GL_VERTEX_SHADER), compileShader(fragment_src1, GL_FRAGMENT_SHADER))
    gui_shader = compileProgram(compileShader(vertex_src2, GL_VERTEX_SHADER), compileShader(fragment_src2, GL_FRAGMENT_SHADER))

    glUseProgram(entity_shader)
    glClearColor(0.098039,0.090196,0.086274,1)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    create_menu_look_at_and_projection_matrix()

    #Shader uniforms
    view_loc1 = glGetUniformLocation(entity_shader, "view")
    proj_loc1 = glGetUniformLocation(entity_shader, "projection")
    switcher_loc1 = glGetUniformLocation(entity_shader, "switcher")
    alpha_loc1 = glGetUniformLocation(entity_shader, "alpha")
    light_color_loc1 = glGetUniformLocation(entity_shader, "lightColor")
    light_pos_loc1 = glGetUniformLocation(entity_shader, "lightPos")
    light_shape_loc1 = glGetUniformLocation(entity_shader, "lightShape")
    light_intensity_loc1 = glGetUniformLocation(entity_shader, "lightIntensity")
    ambient_lght_loc1 = glGetUniformLocation(entity_shader, "ambientLight")
    lght_src_count1 = glGetUniformLocation(entity_shader, "lightSourceCount")

    glUniformMatrix4fv(proj_loc1, 1, GL_FALSE, projection)

    glUseProgram(gui_shader)

    view_loc2 = glGetUniformLocation(entity_shader, "view")
    proj_loc2 = glGetUniformLocation(entity_shader, "projection")
    switcher_loc2 = glGetUniformLocation(entity_shader, "switcher")
    alpha_loc2 = glGetUniformLocation(entity_shader, "alpha")
    light_color_loc2 = glGetUniformLocation(entity_shader, "lightColor")
    light_pos_loc2 = glGetUniformLocation(entity_shader, "lightPos")
    light_shape_loc2 = glGetUniformLocation(entity_shader, "lightShape")
    light_intensity_loc2 = glGetUniformLocation(entity_shader, "lightIntensity")
    ambient_lght_loc2 = glGetUniformLocation(entity_shader, "ambientLight")
    lght_src_count2 = glGetUniformLocation(entity_shader, "lightSourceCount")

    glUniformMatrix4fv(proj_loc2, 1, GL_FALSE, projection)
    glUniformMatrix4fv(view_loc2, 1, GL_FALSE, look_at_matrix2)

def create_menu_look_at_and_projection_matrix():
    global projection
    global look_at_matrix2

    projection = pyrr.matrix44.create_orthogonal_projection_matrix(-screen_width//2, screen_width//2, -screen_height//2, screen_height//2, 0, 3000)
    look_at_matrix2 = pyrr.matrix44.create_look_at(pyrr.Vector3([0, 0, 3000]), pyrr.Vector3([0, 0, 0]), pyrr.Vector3([0, 1, 0]))

def update_camera(camera_x, camera_y):
    global look_at_matrix1

    look_at_matrix1 = pyrr.matrix44.create_look_at(pyrr.Vector3([camera_x, camera_y, 3000]), pyrr.Vector3([camera_x, camera_y, 0]), pyrr.Vector3([0, 1, 0]))
    glUniformMatrix4fv(view_loc1, 1, GL_FALSE, look_at_matrix1)
    