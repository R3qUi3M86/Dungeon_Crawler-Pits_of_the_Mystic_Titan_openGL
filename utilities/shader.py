import pyrr


from OpenGL.GL import glUniformMatrix4fv, glGetUniformLocation, glUseProgram, glClearColor, glEnable, glBlendFunc, glUniform1f, glUniform1i, GL_DEPTH_TEST, GL_VERTEX_SHADER, GL_FRAGMENT_SHADER, GL_BLEND, GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA, GL_FALSE
from OpenGL.GL.shaders import compileProgram, compileShader
from settings import screen_width, screen_height
from utilities import lighting

#Invisibility cloak look: True = "predator" distortion (the hero's silhouette bends the screen copy behind it,
#instance_renderer.render_cloaked_hero copies the screen first); False = the faint shimmering ghost
CLOAK_DISTORTION = True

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
out float v_ground_y;  // upright sprites: world y of the sprite's ground point (feet)
out float v_upright;   // 1 = upright sprite lit by height above its ground point, 0 = floor-like
out float v_shadow_height;  // silhouettes: height above the caster's feet in quad space (< 0 = below the feet)
out float v_flash;  // hit flash 0..1: characters only (a_color.r); tiles carry colour (1,1,1,1) and must never flash
out float v_flash_tint;  // hit flash colour: characters only (a_color.b), 0 = white, 1 = hero red
out float v_charge;  // crossbow charge glow 0..1: characters only (a_color.g)
out float v_cloak;   // invisibility ghost strength 0..1: the hero only (model[3].z, unused by other characters)
out vec3 v_elite_tint;       // elite monsters: family tint rgb in model[0].w, model[1].w, model[2].w
out float v_elite_strength;  // elite tint strength in model[3].w (0 = not an elite); never on silhouettes (their w)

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
    v_ground_y = 0.0;
    v_upright = 0.0;
    if (a_object_type == 1 || a_object_type == 4 || a_object_type == 2 || a_object_type == 5){
        mat4 translation = BuildTranslation(model[0].xyz);
        mat4 rotation = BuildRotation(model[1].xyz);
        mat4 scale = BuildScale(model[2].xyz);
        calc_model = translation * rotation * scale;
        // packed models carry (ground_y, upright, -, -) in their otherwise unused 4th column
        v_ground_y = model[3].x;
        v_upright = model[3].y;
    } else {
        calc_model = model;
    }
    vec3 local_pos = a_position + a_offset;
    v_shadow_height = 0.0;
    // Character silhouette shadow: lay the sprite onto the floor around its feet pivot (0, f), local y in 0..1.
    // Height d above the feet goes along g = model[3].xy, sprite width along w = model[3].zw (see lighting.shadow_casts)
    if (a_object_type == 1 && a_effect_params.w == 2){
        float feet = a_effect_params.y;
        float d = local_pos.y - feet;
        local_pos.xy = vec2(0.0, feet) + local_pos.x * model[3].zw + d * model[3].xy;
        v_shadow_height = d;
    }
    crnt_pos = vec3(calc_model * vec4(local_pos, 1.0f));
    gl_Position = projection * view * vec4(crnt_pos, 1.0);
    v_texture = a_texture_uv;
    v_color = a_color;
    v_flash = (a_object_type == 1) ? a_color.r : 0.0;
    v_charge = (a_object_type == 1) ? a_color.g : 0.0;
    v_flash_tint = (a_object_type == 1) ? a_color.b : 0.0;
    // silhouettes (effect 2) use model[3].zw as their width direction: never a cloak
    v_cloak = (a_object_type == 1 && a_effect_params.w != 2) ? model[3].z : 0.0;
    v_elite_tint = vec3(model[0].w, model[1].w, model[2].w);
    v_elite_strength = (a_object_type == 1 && a_effect_params.w != 2) ? model[3].w : 0.0;
    effect_params = a_effect_params;
    if (a_object_type == 0){
        z_texture = 20*a_tex_index.x + a_tex_index.y;
        z_alpha_map = 80;
        alpha_threshold = a_alpha_threshold;
    }
    else if ((a_object_type == 1) || (a_object_type == 2) || (a_object_type == 3) || (a_object_type == 4) || (a_object_type == 5)){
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
in float v_ground_y;
in float v_upright;
in float v_shadow_height;
in float v_flash;
in float v_charge;
in float v_flash_tint;
in float v_cloak;
in vec3 v_elite_tint;
in float v_elite_strength;

out vec4 out_color;

uniform int switcher;
uniform sampler2DArray s_texture;
uniform float alpha;
uniform float ambientLight;
uniform float lightSoftness;
uniform int lightSourceCount;
uniform vec4 lightPosRadiusHeight[100];  // ground x, ground y, radius, height above the ground
uniform vec4 lightColorIntensity[100];   // r, g, b, intensity
uniform int lightingEnabled;
uniform float time;  // seconds, animates the lava surface
uniform sampler2D screenTex;  // texture unit 1: a copy of the world frame (instance_renderer.capture_screen), for refraction

const vec3 CHARGE_GLOW_COLOR = vec3(0.45f, 1.0f, 0.5f);  // emerald bolt green
const float CHARGE_GLOW_STRENGTH = 0.55f;
const float ELITE_TINT_PULSE = 0.1f;  // elite tint strength swing (sin(time*3))
const vec3 HERO_FLASH_COLOR = vec3(0.8f, 0.1f, 0.1f);  // blood red hit flash on the hero
const float CLOAK_BODY_ALPHA = 0.15f;              // invisibility ghost: how much of the body still shows
const float CLOAK_EDGE_ALPHA = 0.55f;              // ... and of its shimmering outline, on top
const float CLOAK_EDGE_TEXELS = 2.0f;              // outline width
const vec3 CLOAK_EDGE_COLOR = vec3(0.7f, 0.85f, 1.0f);
const bool CLOAK_DISTORTION = __CLOAK_DISTORTION__;  // filled from shader.CLOAK_DISTORTION
const float CLOAK_LENS_PX = 9.0f;                  // distortion: how far the outline bends the picture behind it
const float CLOAK_RIPPLE_PX = 2.5f;                // ... and the slow ripple over the body
const float CLOAK_DISTORTION_EDGE = 0.35f;         // ... and how bright its outline shimmers
const vec2 SCREEN_SIZE = __SCREEN_SIZE__;          // filled from settings: screenTex covers the whole window
const vec3 THUNDER_GLOW_COLOR = vec3(1.0f, 0.93f, 0.7f);
const float THUNDER_WARP_PX = 26.0f;    // how far the shockwave band pushes the picture behind it, at the start
const float THUNDER_BAND = 0.13f;       // the band's half width, as a share of the ring radius
// Black hole (effect 7): the art disc spun and laid on the floor, opening / collapse frames, see blackHole()
const float BLACK_HOLE_RADIUS_UV = 0.9f;          // disc radius at full strength, in quad-centred units (1 = quad edge)
const float BLACK_HOLE_CORE = 0.3f;               // event horizon (black), as a fraction of the disc radius
const float BLACK_HOLE_SPIN_RATE = 2.2f;          // rad/s at the rim; the inner disc turns faster (differential rotation)
const float BLACK_HOLE_ART_EXTENT = 0.975f;       // the disc art's outer edge, as a fraction of its layer's half-size
const float BLACK_HOLE_ART_HORIZON = 0.22f;       // the disc art's black centre, as a fraction of its outer edge
const float BLACK_HOLE_ART_SHEAR = 0.6f;          // the gas at the horizon turns this much faster than the rim (+60%)
const float BLACK_HOLE_SPIN_DIRECTION = 1.0f;     // 1 or -1: the way the disc turns (the art's spiral arms should trail)
const float BLACK_HOLE_SEQUENCE_RADIUS = 1.1f;    // an opening / collapse frame's layer edge, in quad-centred units
const vec3 BLACK_HOLE_GAS_HOT = vec3(1.0f, 0.82f, 0.95f);    // white-hot inner edge (fed holes)
const vec3 BLACK_HOLE_RING = vec3(1.0f, 0.65f, 1.0f);        // photon ring hugging the horizon
const float GROUND_SQUASH = __GROUND_SQUASH__;  // filled from lighting.GROUND_SQUASH; on-screen foreshortening of floor distances along y
const vec3 LAVA_UNDERGLOW_COLOR = vec3(1.0, 0.42, 0.12);
const float LAVA_BANK_ROCK_LUMINANCE = 0.235;  // bank sprites: rock face pixels are darker, floor pixels brighter
const float LAVA_UNDERGLOW_STRENGTH = 1.4;  // at the lava edge, with lava below the tile and both its neighbours (strength 1)
const vec3 LAVA_SINK_RIM_COLOR = vec3(1.0, 0.55, 0.15);
const float LAVA_SINK_RIM_WIDTH = 0.035;  // quad uv, about 9 px
const float LAVA_SINK_RIPPLE = 0.012;     // quad uv amplitude of the melting surface line, about 3 px
const float LAVA_SINK_HEAT_HEIGHT = 0.22; // quad uv the melt glow climbs above the surface, about 56 px

// 3D point light. Keep in sync with the light model in utilities/lighting.py
// (its shadow_casts reproduces this to pick and weight character silhouettes).
// groundPos: the lit point's position on the floor; height: how far above the floor it is.
float calcPointLight(vec4 light, float intensity, vec2 groundPos, float height){
    vec2 groundDelta = vec2(groundPos.x - light.x, (groundPos.y - light.y) / GROUND_SQUASH);
    float heightDelta = height - light.w;
    float dist = sqrt(dot(groundDelta, groundDelta) + heightDelta*heightDelta);
    float falloff = intensity * max(1.0f - dist / light.z, 0.0f);
    return falloff*falloff;
}

// Lava surface: slowly flowing, domain-warped value noise with bright cracks, self-lit (ignores scene lights).
float lavaHash(vec2 p){
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float lavaNoise(vec2 p){
    vec2 cell = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(lavaHash(cell), lavaHash(cell + vec2(1.0, 0.0)), u.x),
               mix(lavaHash(cell + vec2(0.0, 1.0)), lavaHash(cell + vec2(1.0, 1.0)), u.x), u.y);
}

// Black hole (effect 7): the disc art spun on the floor (the inner gas turns faster) under the event horizon, a
// flickering photon ring and sparks streaming into the core, or an opening / collapse frame. Returns straight-alpha colour.
// age: seconds since the hole opened (drives the differential rotation: the global time would wind the gas into ever
// finer stripes over a long session); energy: size factor, briefly raised by a swallowed shot (flare)
vec4 blackHole(vec2 uv, float strength, float age, float energy, float sequenceLayer, float sequenceBlend){
    // The art (images/projectiles/black_hole_images.py, its own premultiplied texture array): layer 0 a top-down gas
    // disc, spun here (the inner gas faster) and squashed onto the floor, its black centre lined up with the horizon;
    // over it the procedural photon ring and infalling sparks. sequenceLayer / sequenceBlend: an opening or collapse
    // frame (also top-down) drawn over the disc. Every texture fetch runs unconditionally (masked afterwards), so the
    // mipmap selection never sees a divergent branch.
    vec2 p = (uv - 0.5f) * 2.0f;
    p.y /= GROUND_SQUASH;
    float outer = max(BLACK_HOLE_RADIUS_UV * strength * (1.0f + 0.03f * sin(time * 7.0f)), 0.001f);
    float r = length(p);
    float rn = r / outer;
    float inside = (strength > 0.001f && rn <= 1.0f) ? 1.0f : 0.0f;
    float glow = 0.55f + 0.45f * min(energy, 3.0f);

    // disc art: whole-disc spin, the inner part faster (1 + shear at the horizon)
    float angle = BLACK_HOLE_SPIN_DIRECTION * age * BLACK_HOLE_SPIN_RATE * (1.0f + BLACK_HOLE_ART_SHEAR * (1.0f - min(rn, 1.0f)));
    float artR = rn < BLACK_HOLE_CORE ? rn / BLACK_HOLE_CORE * BLACK_HOLE_ART_HORIZON
                 : BLACK_HOLE_ART_HORIZON + (min(rn, 1.0f) - BLACK_HOLE_CORE) / (1.0f - BLACK_HOLE_CORE) * (1.0f - BLACK_HOLE_ART_HORIZON);
    vec2 dir = r > 0.0001f ? p / r : vec2(1.0f, 0.0f);
    vec2 turned = vec2(cos(angle) * dir.x - sin(angle) * dir.y, sin(angle) * dir.x + cos(angle) * dir.y);
    vec4 art = texture(s_texture, vec3(0.5f + 0.5f * BLACK_HOLE_ART_EXTENT * artR * turned, 0.0f));
    // a fed hole burns hotter: brighter overall, the inner gas whitening
    float inner = 1.0f - smoothstep(BLACK_HOLE_CORE, 1.0f, rn);
    vec3 artColor = art.rgb * glow;
    artColor = mix(artColor, BLACK_HOLE_GAS_HOT * art.a, smoothstep(0.7f, 1.0f, inner) * clamp(energy - 1.0f, 0.0f, 0.6f));

    // photon ring: thin, bright, flickering along its length
    float ringOffset = (rn - BLACK_HOLE_CORE) / 0.035f;
    float ring = exp(-ringOffset * ringOffset) * (0.75f + 0.25f * sin(time * 23.0f + atan(p.y, p.x) * 7.0f)) * (0.6f + 0.4f * min(energy, 3.0f));
    // sparks: short streaks falling inwards along 28 angular lanes, each lane at its own pace
    float lanes = 28.0f;
    float lanePos = (atan(p.y, p.x) + 3.14159265f) / 6.2831853f * lanes;
    float lane = floor(lanePos);
    float speed = 0.35f + 0.6f * lavaHash(vec2(lane, 3.7f));
    float fall = fract(rn * 1.3f + time * speed + lavaHash(vec2(lane, 9.1f)));
    float spark = (1.0f - smoothstep(0.0f, 0.18f, abs(fract(lanePos) - 0.5f))) * (1.0f - smoothstep(0.0f, 0.07f, fall))
                  * smoothstep(BLACK_HOLE_CORE, BLACK_HOLE_CORE + 0.15f, rn) * step(0.55f, lavaHash(vec2(lane, floor(time * speed + 0.5f))));
    float core = 1.0f - smoothstep(BLACK_HOLE_CORE - 0.03f, BLACK_HOLE_CORE, rn);
    float rim = 1.0f - smoothstep(0.9f, 1.0f, rn);  // soft outer edge while it grows and shrinks

    float discAlpha = clamp(art.a + core + ring + spark, 0.0f, 1.0f) * rim * inside;
    vec3 discColor = (artColor + BLACK_HOLE_RING * ring + BLACK_HOLE_GAS_HOT * spark * glow) * (1.0f - core) * rim * inside;
    vec4 disc = vec4(min(discColor, vec3(discAlpha)), discAlpha);  // premultiplied

    // opening / collapse frame, round on the floor like the disc, sized by the quad (the hole's size factor)
    vec2 frameUv = 0.5f + 0.5f * p / BLACK_HOLE_SEQUENCE_RADIUS;
    vec4 frame = texture(s_texture, vec3(frameUv, sequenceLayer));
    frame *= (frameUv.x >= 0.0f && frameUv.x <= 1.0f && frameUv.y >= 0.0f && frameUv.y <= 1.0f) ? 1.0f : 0.0f;

    vec4 mixed = mix(disc, frame, clamp(sequenceBlend, 0.0f, 1.0f));
    if (mixed.a < 0.001f){
        return vec4(0.0f);
    }
    return vec4(min(mixed.rgb / mixed.a, vec3(1.0f)), mixed.a);
}

float lavaFbm(vec2 p){
    float value = 0.0;
    float amplitude = 0.5;
    for (int i = 0; i < 4; i++){
        value += amplitude * lavaNoise(p);
        p = p * 2.03 + vec2(17.1, 9.3);
        amplitude *= 0.5;
    }
    return value;
}

vec3 lavaColor(vec2 worldPos){
    // snap to the 3 px texel grid of the 16 px tiles drawn at 48 px, so the pattern stays pixel-art crisp;
    // undo the floor squash so the pattern is round on the ground
    vec2 texelPos = floor(worldPos / 3.0) * 3.0;
    vec2 p = vec2(texelPos.x, texelPos.y / GROUND_SQUASH) / 110.0;
    vec2 warp = vec2(lavaFbm(p + vec2(0.0, time * 0.05)), lavaFbm(p + vec2(5.2, 1.3) - vec2(time * 0.04, 0.0)));
    float heat = lavaFbm(p * 1.6 + 2.5 * warp + vec2(time * 0.03, -time * 0.02));
    float cracks = pow(1.0 - abs(2.0 * lavaFbm(p * 3.0 + 1.5 * warp - vec2(time * 0.025)) - 1.0), 7.0);
    float pulse = 0.88 + 0.12 * sin(time * 1.4 + heat * 6.2832);
    vec3 crust = vec3(0.38, 0.04, 0.02);
    vec3 molten = vec3(1.0, 0.36, 0.05);
    vec3 whiteHot = vec3(1.0, 0.86, 0.45);
    vec3 color = mix(crust, molten, smoothstep(0.32, 0.72, heat));
    color = mix(color, whiteHot, cracks * 0.85);
    return color * pulse;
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

// Dash trail (effect 6): the sharp sprite over a fading streak that lies only behind it.
// effect_params: .x strength 0..1 (fades out over the dash), .z angle in the dirBlur convention (the streak extends
// towards (sin a, cos a) in uv space). Each pixel keeps the strongest sample found ahead of it along the motion,
// weighted down with distance, so the streak fades away from the body and nothing smears ahead of the motion.
const int DASH_TRAIL_SAMPLES = 12;     // copies along the streak
const float DASH_TRAIL_REACH = 0.14;    // uv, about 36 px of the 256 px quad
const float DASH_TRAIL_OPACITY = 0.4;

vec4 dashTrail(sampler2DArray tex, vec2 uv)
{
    vec4 sharp = texture(tex, vec3(uv, z_texture));
    float r = radians(effect_params[2]);
    vec2 direction = vec2(sin(r), cos(r));
    float reach = DASH_TRAIL_REACH;
    vec4 trail = vec4(0.0f);
    for (int i = 1; i <= DASH_TRAIL_SAMPLES; i++)
    {
        float t = float(i) / float(DASH_TRAIL_SAMPLES);
        vec4 texel = texture(tex, vec3(uv - direction * reach * t, z_texture));
        float weight = texel.a * (1.0f - t * t);  // stays strong near the body, fades towards the tail
        if (weight > trail.a){
            trail = vec4(texel.rgb, weight);
        }
    }
    float trailA = trail.a * DASH_TRAIL_OPACITY * effect_params[0];
    // 2.5D depth order: a streak lying north of the body (up the screen) is farther away and goes under the body;
    // a streak lying south (dashing north) is nearer the camera and goes over it; diagonals blend between the two
    float under_a = sharp.a + trailA * (1.0f - sharp.a);
    vec3 under_rgb = (sharp.rgb * sharp.a + trail.rgb * trailA * (1.0f - sharp.a)) / max(under_a, 0.0001f);
    float over_a = trailA + sharp.a * (1.0f - trailA);
    vec3 over_rgb = (trail.rgb * trailA + sharp.rgb * sharp.a * (1.0f - trailA)) / max(over_a, 0.0001f);
    float inFront = clamp(-direction.y, 0.0f, 1.0f);
    return mix(vec4(under_rgb, under_a), vec4(over_rgb, over_a), inFront);
}

// Coloured light with a soft ceiling: ambient + (1 - ambient) * (1 - e^(-k * sum)), never above 1
vec3 calcDiffuse(){
    if (lightingEnabled == 0){
        return vec3(1.0f);
    }
    // Upright sprites are lit at their ground point, by height above it; floor-like surfaces at height 0
    vec2 groundPos = crnt_pos.xy;
    float height = 0.0f;
    if (v_upright > 0.5f){
        groundPos.y = v_ground_y;
        height = max(crnt_pos.y - v_ground_y, 0.0f);
    }
    vec3 lightSum = vec3(0.0f);
    for (int i = 0; i < lightSourceCount; i++)
        lightSum += lightColorIntensity[i].rgb * calcPointLight(lightPosRadiusHeight[i], lightColorIntensity[i].a, groundPos, height);
    return ambientLight + (1.0f - ambientLight) * (1.0f - exp(-lightSoftness * lightSum));
}

void main()
{
    if (switcher == 0){
        float effectNo = effect_params[3];

        // Black hole (effect 7): sprite art + procedural ring and sparks, never lit. effect_params.x strength 0..1 (the disc opens and
        // collapses with it), .y age in s, .z energy = the hole's size factor (0.25 unfed, 1 at three shots fed) raised
        // by a swallowed shot's flare: a fed hole burns hotter and brighter
        if (effectNo == 7){
            vec4 hole = blackHole(v_texture, effect_params[0], effect_params[1], effect_params[2], z_texture, v_color.g);  // .g: frame blend
            if (hole.a < 0.01f){
                discard;
            }
            out_color = hole;
            return;
        }

        // Shadow oval: procedural soft ellipse, solid core then a long feather to the edge, tint in v_color.rgb,
        // opacity in effect_params.x; never lit
        if (effectNo == 3){
            float ovalRadius = length((v_texture - 0.5f) * 2.0f);
            float ovalAlpha = effect_params[0] * (1.0f - smoothstep(0.4f, 1.0f, ovalRadius));
            if (ovalAlpha < 0.01f){
                discard;
            }
            out_color = vec4(v_color.rgb, ovalAlpha);
            return;
        }

        // Thunder stone wave (effect 9): replaces its pixels with the screen copy, refracted outward along a band that
        // runs from the centre to the ring's edge, plus a bright flash at the centre. v_color.rg: centre (world px);
        // effect_params .x progress 0..1, .y flash 0..1, .z ring radius px (the ring is a ground circle: squashed in y)
        if (effectNo == 9){
            vec2 fromCentre = crnt_pos.xy - v_color.rg;
            float r = length(vec2(fromCentre.x, fromCentre.y / GROUND_SQUASH)) / effect_params[2];
            float progress = effect_params[0];
            float front = 1.0f - (1.0f - progress) * (1.0f - progress);  // eases out: fast burst, slowing at the edge
            float band = (r - front) / THUNDER_BAND;
            float inBand = step(abs(band), 1.0f);
            float fade = 1.0f - progress;
            float flash = effect_params[1];
            float flashGlow = flash * (1.0f - smoothstep(0.0f, 0.8f, r));
            if (inBand < 0.5f && flashGlow < 0.01f){
                discard;
            }
            // sin over the band: the leading half pushes the picture out, the trailing half pulls it in (a lens ring)
            float warp = inBand * sin(band * 3.14159f) * THUNDER_WARP_PX * fade;
            vec2 direction = length(fromCentre) > 0.001f ? normalize(fromCentre) : vec2(0.0f);
            vec3 scene = texture(screenTex, (gl_FragCoord.xy - direction * warp) / SCREEN_SIZE).rgb;
            float rim = inBand * (1.0f - abs(band)) * fade;
            vec3 glow = THUNDER_GLOW_COLOR * (rim * 0.35f + flashGlow * 1.4f);
            out_color = vec4(min(scene + glow, vec3(1.0f)), 1.0f);
            return;
        }

        // Ward bubble (effect 8): procedural translucent ellipse around the hero or a Warded elite, never lit; its colour
        // is v_color.rgb (instance_renderer HERO_WARD_COLOR / ELITE_WARD_COLOR). effect_params.x strength
        // (charges left / max: the fill thins as they drop), .y absorb flash 0..1 (the whole bubble brightens). The rim
        // is bright and flickers slowly around the edge; a soft highlight sits on the upper left
        if (effectNo == 8){
            vec2 p = (v_texture - 0.5f) * 2.0f;
            float r = length(p);
            if (r > 1.0f){
                discard;
            }
            float strength = effect_params[0];
            float flash = effect_params[1];
            float flicker = 0.8f + 0.2f * sin(time * 5.0f + atan(p.y, p.x) * 3.0f);
            float rim = smoothstep(0.80f, 0.96f, r) * (1.0f - smoothstep(0.96f, 1.0f, r));
            float fill = (0.06f + 0.10f * strength) * (0.5f + 0.5f * r * r);
            float shine = 1.0f - smoothstep(0.0f, 0.3f, length(p - vec2(-0.38f, 0.42f)));
            float bubbleAlpha = fill + rim * (0.45f + 0.35f * strength) * flicker + shine * 0.22f + flash * (0.25f + 0.5f * rim);
            vec3 bubbleColor = mix(v_color.rgb, vec3(1.0f), clamp(rim * 0.35f + shine * 0.7f + flash * 0.6f, 0.0f, 1.0f));
            out_color = vec4(bubbleColor, min(bubbleAlpha, 1.0f));
            return;
        }

        // Arena field (effect 10): an energy curtain on a sealed arena's gate, never lit. v_color.rgb its colour
        // (instance_renderer ARENA_FIELD_COLOR), v_color.a and z_texture the quad's height and width in px.
        // effect_params.x: how much of it is up 0..1 (it grows from the ground and sinks back), .y flash 0..1 (seal and
        // clear), .z ground px: 0 = it stands on a line across the screen; above 0 = it runs away from the viewer and is
        // seen edge-on, its foot covering that much of the quad's height. alpha_threshold 1 = only the foot (walls hidden)
        if (effectNo == 10){
            float rise = effect_params[0];
            float flash = effect_params[1];
            float ground = effect_params[2];
            float up = v_texture.y * v_color.a;                      // px above the quad's bottom
            float curtain = v_color.a - ground;                      // px: the full height of the curtain
            float toTop = ground + rise * curtain - up;              // px below the top edge
            if (toTop < 0.0f){
                discard;
            }
            bool edgeOn = ground > 0.0f;
            float fromMiddle = abs(v_texture.x - 0.5f) * z_texture;  // px
            float toSide = 0.5f * z_texture - fromMiddle;            // px
            vec2 q = floor(crnt_pos.xy / 3.0f) * 3.0f;               // on the 3 px grid of the pixel art
            float wide = lavaNoise(vec2(q.x / 9.0f, q.y / 46.0f - time * 1.5f));
            float fine = lavaNoise(vec2(q.x / 3.0f + 31.0f, q.y / 26.0f - time * 2.8f));
            float streaks = smoothstep(0.4f, 0.85f, 0.55f * wide + 0.45f * fine);
            float pulse = 0.9f + 0.1f * sin(time * 3.0f + (edgeOn ? crnt_pos.y : crnt_pos.x) * 0.04f);
            float top = exp(-toTop / 5.0f) * (0.25f + 0.75f * (1.0f - rise));  // bright while it moves, faint once up
            float body = (0.2f + 0.5f * streaks) * (1.0f - 0.5f * max(up - ground, 0.0f) / max(rise * curtain, 1.0f)) * pulse;
            float base;
            float shape;
            if (edgeOn){
                // a thin core along the foot, the curtain a soft glow around it; both ends of the run fade out
                base = exp(-fromMiddle / 4.0f) * (1.0f - smoothstep(ground - 12.0f, ground + 4.0f, up)) * rise;
                shape = exp(-fromMiddle * fromMiddle / 160.0f) * smoothstep(0.0f, 18.0f, up) * smoothstep(0.0f, 14.0f, toSide);
                shape *= mix(smoothstep(0.0f, 24.0f, toTop), 1.0f, 0.3f);
                shape *= smoothstep(0.0f, 0.3f, rise);
            } else {
                // the streaks fray the sides, so the curtain never ends in a straight vertical line
                base = exp(-up / 7.0f);
                shape = smoothstep(4.0f, 40.0f, toSide + 10.0f * (wide - 0.5f));
            }
            if (alpha_threshold > 0.5f){
                body = 0.0f;
                top = 0.0f;
                flash *= base;
            }
            float fieldAlpha = clamp((body + base * 0.6f + top * 0.6f + flash * 0.35f) * shape, 0.0f, 0.95f);
            if (fieldAlpha < 0.01f){
                discard;
            }
            vec3 fieldColor = mix(v_color.rgb, vec3(1.0f), clamp(streaks * 0.3f + base * 0.45f + top * 0.5f + flash * 0.5f, 0.0f, 1.0f));
            out_color = vec4(fieldColor, fieldAlpha);
            return;
        }

        // Character silhouette shadow: the animation frame flattened on the floor, black, opacity in effect_params.x,
        // fading towards the tip by up to effect_params.z (feet at d = 0, quad top at d = 1 - f); never lit.
        // The alpha map keeps the boss dissolve in step with the sprite.
        if (effectNo == 2){
            if (v_shadow_height < 0.0f){
                discard;
            }
            vec4 shadow_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
            if (shadow_map_texel.r < alpha_threshold){
                discard;
            }
            float tipFade = 1.0f - effect_params[2] * smoothstep(0.0f, 1.0f - effect_params[1], v_shadow_height);
            float shadowAlpha = texture(s_texture, vec3(v_texture, z_texture)).a * effect_params[0] * tipFade;
            if (shadowAlpha < 0.01f){
                discard;
            }
            out_color = vec4(0.0f, 0.0f, 0.0f, shadowAlpha);
            return;
        }

        // Lava sink (effect 5): the sprite is moved down by effect_params.x of its quad height while the lava surface
        // stays where its feet were (feet pivot effect_params.y), so the surface line sits effect_params.x above the
        // feet in quad space; everything below it is under the lava. effect_params.z (0..1) is the melt: the surface
        // line ripples and the body glows hot from the surface up
        float sinkMelt = (effectNo == 5) ? effect_params[2] : 0.0f;
        float sinkCut = effect_params[1] + effect_params[0]
                        + sinkMelt * LAVA_SINK_RIPPLE * sin(v_texture.x * 46.0f + time * 7.0f) * sin(v_texture.x * 17.0f - time * 3.0f);
        if (effectNo == 5 && v_texture.y < sinkCut){
            discard;
        }

        vec4 texel = texture(s_texture, vec3(v_texture, z_texture));
        
        if (effectNo == 1){
            texel = dirBlur(s_texture, v_texture);
        }
        else if (effectNo == 6){
            texel = dashTrail(s_texture, v_texture);
        }

        vec4 alpha_map_texel = texture(s_texture, vec3(v_texture, z_alpha_map));
        if (alpha_map_texel.r < alpha_threshold){
            discard;
        }
        
        texel.a = texel.a * v_color.a;
        if (texel.a < 0.05){
            discard;
        }
        vec3 diffuse = calcDiffuse();

        // Lava underglow on walls and banks above lava (effect_params.x = lava edge world y, .y = strength,
        // .z = fade distance in px, negative for banks): brightest at the edge, fading with height, wavering along
        // the wall. On banks only the dark rock face glows (floor pixels are brighter than LAVA_BANK_ROCK_LUMINANCE)
        if (effectNo == 4 && effect_params[1] > 0.0f && lightingEnabled == 1){
            float heightAboveLava = max(crnt_pos.y - effect_params[0], 0.0f);
            float waver = 0.8f + 0.2f * lavaNoise(vec2(crnt_pos.x / 40.0f, time * 0.9f));
            float fade = abs(effect_params[2]);
            // hard stop at ~2 fade distances, so a bank's glow never spills onto the floor above it
            float cutoff = 1.0f - smoothstep(1.4f * fade, 2.0f * fade, heightAboveLava);
            float underglow = effect_params[1] * LAVA_UNDERGLOW_STRENGTH * exp(-heightAboveLava / fade) * cutoff * waver;
            if (effect_params[2] < 0.0f){
                float luminance = dot(texel.rgb, vec3(0.3f, 0.59f, 0.11f));
                underglow *= 1.0f - smoothstep(LAVA_BANK_ROCK_LUMINANCE - 0.02f, LAVA_BANK_ROCK_LUMINANCE + 0.02f, luminance);
            }
            diffuse = min(diffuse + LAVA_UNDERGLOW_COLOR * underglow, vec3(1.0f));
        }
        out_color = texel * vec4(diffuse, 1.0f);
        // Elite tint (see v_elite_strength): recolour towards the family tint, keeping the lit luminance, pulsing
        if (v_elite_strength > 0.0f){
            float lum = dot(out_color.rgb, vec3(0.3f, 0.59f, 0.11f));
            float tintLum = max(dot(v_elite_tint, vec3(0.3f, 0.59f, 0.11f)), 0.01f);
            vec3 tinted = min(v_elite_tint * (lum / tintLum), vec3(1.0f));
            float strength = clamp(v_elite_strength + ELITE_TINT_PULSE * sin(time * 3.0f), 0.0f, 1.0f);
            out_color.rgb = mix(out_color.rgb, tinted, strength);
        }
        // Hit flash (characters only, see v_flash): mix towards white (monsters) or blood red (hero, v_flash_tint),
        // unaffected by darkness
        out_color.rgb = mix(out_color.rgb, mix(vec3(1.0f), HERO_FLASH_COLOR, v_flash_tint), v_flash);
        // Crossbow charge glow (characters only, see v_charge): additive green, unaffected by darkness
        out_color.rgb = min(out_color.rgb + CHARGE_GLOW_COLOR * (v_charge * CHARGE_GLOW_STRENGTH), vec3(1.0f));

        // Invisibility cloak (the hero, v_cloak 0..1). The outline is where the sprite's alpha drops within
        // CLOAK_EDGE_TEXELS; the shimmer runs over the body with time.
        // Distortion (CLOAK_DISTORTION): the sprite's shape shows the screen copy behind it (screenTex, captured just
        // before this draw), bent outward at the outline along the alpha slope like a lens, rippling slowly inside,
        // with a faint shimmering edge. Ghost: a faint see-through body with a shimmering outline
        if (v_cloak > 0.0f){
            vec2 px = CLOAK_EDGE_TEXELS / vec2(textureSize(s_texture, 0).xy);
            float alphaE = texture(s_texture, vec3(v_texture + vec2(px.x, 0.0f), z_texture)).a;
            float alphaW = texture(s_texture, vec3(v_texture - vec2(px.x, 0.0f), z_texture)).a;
            float alphaN = texture(s_texture, vec3(v_texture + vec2(0.0f, px.y), z_texture)).a;
            float alphaS = texture(s_texture, vec3(v_texture - vec2(0.0f, px.y), z_texture)).a;
            float edge = clamp(texel.a - min(min(alphaE, alphaW), min(alphaN, alphaS)), 0.0f, 1.0f);
            float shimmer = 0.55f + 0.45f * sin(time * 7.0f + crnt_pos.y * 0.15f + crnt_pos.x * 0.05f);
            if (CLOAK_DISTORTION){
                vec2 slope = vec2(alphaW - alphaE, alphaS - alphaN);  // points out of the body at the outline
                vec2 ripple = vec2(sin(time * 3.1f + crnt_pos.y * 0.11f), cos(time * 2.7f + crnt_pos.x * 0.09f));
                vec2 bend = (slope * CLOAK_LENS_PX + ripple * CLOAK_RIPPLE_PX) * v_cloak;
                vec3 behind = texture(screenTex, (gl_FragCoord.xy + bend) / SCREEN_SIZE).rgb;
                vec3 cloaked = mix(behind, CLOAK_EDGE_COLOR, edge * shimmer * CLOAK_DISTORTION_EDGE);
                out_color.rgb = mix(out_color.rgb, cloaked, v_cloak);  // eases back to the sprite as the cloak ends
            } else {
                out_color.rgb = mix(out_color.rgb, CLOAK_EDGE_COLOR, v_cloak * edge * shimmer);
                out_color.a *= mix(1.0f, CLOAK_BODY_ALPHA + CLOAK_EDGE_ALPHA * edge * shimmer, v_cloak);
            }
        }

        // Lava sink: once melting (after the drop), a hot self-lit rim on the surface line and a glow climbing the body
        if (effectNo == 5){
            float aboveSurface = v_texture.y - sinkCut;
            float heat = sinkMelt * (1.0f - smoothstep(0.0f, LAVA_SINK_HEAT_HEIGHT, aboveSurface));
            out_color.rgb = mix(out_color.rgb, LAVA_SINK_RIM_COLOR * 0.9f, heat * 0.75f);
            float rim = sinkMelt * (1.0f - smoothstep(0.0f, LAVA_SINK_RIM_WIDTH, aboveSurface));  // no glow during the drop
            out_color.rgb = mix(out_color.rgb, LAVA_SINK_RIM_COLOR, rim);
        }

        // Lava surface tiles: lava-coloured pixels (red far above green and blue) glow with the animated pattern,
        // keeping a little of the sprite's own shading; rock and floor pixels stay lit as usual
        if (effectNo == 4){
            float lavaMask = smoothstep(0.3f, 0.5f, texel.r - max(texel.g, texel.b));
            if (lavaMask > 0.0f){
                vec3 lava = lavaColor(crnt_pos.xy) * (0.55f + 0.55f * texel.r);
                out_color.rgb = mix(out_color.rgb, min(lava, vec3(1.0f)), lavaMask);
            }
        }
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
        out_color = texel;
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
        out_color = texel;
    }
}
"""
fragment_src1 = fragment_src1.replace("__GROUND_SQUASH__", repr(lighting.GROUND_SQUASH))
fragment_src1 = fragment_src1.replace("__SCREEN_SIZE__", f"vec2({float(screen_width)}, {float(screen_height)})")
fragment_src1 = fragment_src1.replace("__CLOAK_DISTORTION__", "true" if CLOAK_DISTORTION else "false")

vertex_src2 = """
# version 330 core

layout(location = 0) in vec3 a_position;
layout(location = 1) in vec2 a_texture_uv;
layout(location = 2) in vec4 a_color;
layout(location = 3) in vec3 translation;
layout(location = 4) in vec3 scale;
layout(location = 5) in vec2 a_tex_index;
layout(location = 6) in vec4 a_effect_params;

uniform mat4 projection;
uniform mat4 view;

out vec4 v_color;
out vec2 v_texture;
out float z_texture0;
out float z_texture1;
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
    mat4 model = BuildTranslation(translation) * BuildScale(scale);
    gl_Position = projection * view * model * vec4(a_position, 1.0f);
    v_texture = a_texture_uv;
    v_color = a_color;
    z_texture0 = a_tex_index.x;
    z_texture1 = a_tex_index.y;
    effect_params = a_effect_params;
}
"""

#Fragment shader definition
fragment_src2 = """
# version 330 core

in vec4 v_color;
in vec2 v_texture;
in float z_texture0;
in float z_texture1;
in vec4 effect_params;

out vec4 out_color;

uniform int switcher;
uniform sampler2DArray s_texture;

vec4 OverlayTexture(vec4 texel, vec4 overlay_texel){ 
    if (overlay_texel.a > 0){
        texel.rgb *= texel.a; //premultiply source 
        overlay_texel.rgb *= overlay_texel.a; //premultiply source 
        vec4 finalCol;
        finalCol.rgb = overlay_texel.rgb + (texel.rgb * (1 - overlay_texel.a));       
        finalCol.a = overlay_texel.a + (texel.a * (1.0 - overlay_texel.a));
        return finalCol;
    }
    return texel;    
}

vec4 GetTexture(float z_index){
    if (z_index != 0){
        return texture(s_texture, vec3(v_texture, z_index));
    }
}

vec4 GetHpTexel(float hp, float max_hp, float bar_size){
    float step = bar_size / max_hp;
    float missing_hp = max_hp - hp;
    float x_offset = step * missing_hp / bar_size;
    vec2 tex_uv = vec2(v_texture.x + x_offset, v_texture.y);
    
    vec4 hp_texel = texture(s_texture, vec3(tex_uv, 1));
    vec4 mask_texel = texture(s_texture, vec3(v_texture, 2));
    if (mask_texel.a == 1.0){
        return hp_texel;
    }
    return vec4(0);
}

vec4 SetAlpha(vec4 texel){
    texel.a = texel.a * v_color.a;
    return texel;
}

void DiscardTransparent(vec4 texel){
    if (texel.a < 0.05){
        discard;
    }
}

vec4 Over(vec4 dst, vec3 src_rgb, float src_a){ //straight-alpha 'src over dst'
    float out_a = src_a + dst.a * (1.0 - src_a);
    if (out_a <= 0.0){
        return vec4(0.0);
    }
    vec3 rgb = (src_rgb * src_a + dst.rgb * dst.a * (1.0 - src_a)) / out_a;
    return vec4(rgb, out_a);
}

//Runic menu text (effect 3) in the blood palette. The texture comes from utilities/runic_glyphs.py: A = glyph,
//R = blurred glyph (height map: rounded, tube-like strokes), G = soft drop shadow, B = halo (wide glyph blur).
//Lit from the top-left. highlight (0..1, linear in time) = hover glow: eased (slow start), spreading from the middle of
//the text outward, from the idle colour to bright crimson, with a red halo bleeding around the glyphs.
//palette: 0 = button (dark ruby), 1 = title/label (old blood), 2 = game title (old blood, glows evenly over the whole
//word and always keeps a faint halo; the menu pulses its highlight). uv.y = 1 is the top.
const vec3 RUNIC_BUTTON_IDLE = vec3(110.0, 18.0, 26.0) / 255.0;
const vec3 RUNIC_TITLE_IDLE = vec3(88.0, 16.0, 16.0) / 255.0;
const vec3 RUNIC_LIT = vec3(204.0, 26.0, 26.0) / 255.0;
const vec3 RUNIC_HALO = vec3(142.0, 15.0, 15.0) / 255.0;
const float RUNIC_HALO_STRENGTH = 0.8;
const float RUNIC_TITLE_BASE_HALO = 0.15;
vec4 RunicText(float highlight, float palette){
    vec2 px = 1.0 / vec2(textureSize(s_texture, 0).xy);
    vec4 maps = texture(s_texture, vec3(v_texture, z_texture0));
    float gx = texture(s_texture, vec3(v_texture + vec2(px.x, 0.0), z_texture0)).r - texture(s_texture, vec3(v_texture - vec2(px.x, 0.0), z_texture0)).r;
    float gy = texture(s_texture, vec3(v_texture + vec2(0.0, px.y), z_texture0)).r - texture(s_texture, vec3(v_texture - vec2(0.0, px.y), z_texture0)).r;

    float facing = (gx - gy) * 0.7071;  //slope facing the top-left light: > 0 lit edge, < 0 shaded edge
    float lit = 1.0 + clamp(facing * 2.0, -0.18, 0.40);  //bounded bevel (measured: shaded edge ~0.8x, lit edge ~1.35x)
    float vertical = mix(0.90, 1.06, smoothstep(0.2, 0.85, v_texture.y));
    float edge = mix(0.96, 1.0, smoothstep(0.1, 0.45, maps.r));

    bool game_title = palette > 1.5;
    float from_middle = game_title ? 0.0 : abs(v_texture.x - 0.5) * 2.0;  //the title pulses evenly
    float glow = pow(clamp(highlight * 1.25 - from_middle * 0.25, 0.0, 1.0), 3.0);
    vec3 idle = palette > 0.5 ? RUNIC_TITLE_IDLE : RUNIC_BUTTON_IDLE;
    vec3 base = mix(idle, RUNIC_LIT, glow);
    float shading = 1.0 + (lit - 1.0) * mix(1.0, 0.5, glow);  //the lit glow is flatter
    edge = edge + (1.0 - edge) * glow * 0.5;
    vec3 fill = clamp(base * shading * vertical * edge, 0.0, 1.0);

    float halo_glow = game_title ? max(glow, RUNIC_TITLE_BASE_HALO) : glow;
    vec4 col = vec4(0.0, 0.0, 0.0, maps.g);
    col = Over(col, RUNIC_HALO, maps.b * halo_glow * RUNIC_HALO_STRENGTH);
    col = Over(col, fill, maps.a);
    col.a *= v_color.a;
    return col;
}

//Menu background (effect 4): the painting (layer 0) with its blood lit as if the fire's light changes. Layer 1 is the
//blood mask (images/menu/main_blood.png): R = how wet the blood is, G = how much the fire on the right lights it.
//time: seconds (effect_params.y). Subtle on purpose: the blood should look wet and lit, never filtered.
const vec2 MENU_BG_SIZE = vec2(1480.0, 854.0);              //the painting in px (the quad is the same size)
const vec3 MENU_FIRE_EMBER = vec3(255.0, 92.0, 13.0) / 255.0; //art style: Ember
const vec3 MENU_FIRE_HOT = vec3(255.0, 219.0, 115.0) / 255.0; //art style: White heat
const vec3 MENU_GLINT_RED = vec3(204.0, 26.0, 26.0) / 255.0;  //art style: Hit red
const float MENU_FIRE_WARMTH = 0.08;    //steady extra light on fully fire-lit blood...
const float MENU_FIRE_FLICKER = 0.13;   //...and its flicker, +- on fully fire-lit blood
const float MENU_FIRE_GLOW = 0.06;      //warm colour added by the firelight (lets dark blood pick up a glow)
const float MENU_SHEEN_STRENGTH = 0.14; //the drifting wet glint's peak, added on fully wet blood
const float MENU_SHEEN_SCALE = 60.0;    //glint noise cell size in px (stretched 1.6x horizontally)
const vec2 MENU_SHEEN_DRIFT = vec2(0.12, -0.04); //glint drift in noise cells per second
const float MENU_SWING_DEPTH = 0.05;    //very slow brightness swing of the blood, +-...
const float MENU_SWING_PERIOD = 11.0;   //...over this many seconds

float bgHash(vec2 p){
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float bgNoise(vec2 p){
    vec2 cell = floor(p);
    vec2 f = fract(p);
    vec2 u = f * f * (3.0 - 2.0 * f);
    return mix(mix(bgHash(cell), bgHash(cell + vec2(1.0, 0.0)), u.x),
               mix(bgHash(cell + vec2(0.0, 1.0)), bgHash(cell + vec2(1.0, 1.0)), u.x), u.y);
}

//-1..1: a few incommensurate sines plus noise that varies slowly across the picture, so it moves like firelight and
//not like a dimmer switch
float MenuFireFlicker(float time, vec2 px){
    float waves = 0.5 * sin(time * 7.3) + 0.3 * sin(time * 11.9 + 1.7) + 0.2 * sin(time * 3.1 + 0.4);
    float gusts = bgNoise(vec2(time * 4.0, px.x / 180.0 + px.y / 400.0)) * 2.0 - 1.0;
    return clamp(0.55 * waves + 0.6 * gusts, -1.0, 1.0);
}

//The sword drip, drawn by formula in image px (y down). Each drip: a trickle slides down the blade's lower edge into the
//painted strand and down to its end (leaving a fading wet trail), a bead swells there, stretches, breaks off, falls onto
//the pile and splashes. One drip per DRIP_SLOT seconds, started DRIP_JITTER * hash later, so drips come 3-5 s apart;
//size, timings and landing are hashed per drip. Points measured on the painting (images/menu/main.png).
const vec2 DRIP_TRICKLE_START = vec2(926.0, 417.0);  //on the blade's lower edge
const vec2 DRIP_STRAND_TOP = vec2(876.0, 455.0);     //where the painted strand leaves the blade
const vec2 DRIP_STRAND_END = vec2(875.0, 482.0);     //the strand's end: the bead swells here
const float DRIP_LAND_Y = 512.0;                     //the top of the pile under the strand
const vec4 DRIP_BOX = vec4(855.0, 410.0, 945.0, 528.0); //(x0, y0, x1, y1): nothing of the drip is drawn outside
const float DRIP_SLOT = 4.0;
const float DRIP_JITTER = 1.0;
const float DRIP_TRICKLE_TIME = 0.8;     //+ up to 0.4 s
const float DRIP_SWELL_TIME = 0.6;       //+ up to 0.4 s
const float DRIP_BREAK_TIME = 0.15;
const float DRIP_SPLASH_TIME = 0.3;
const float DRIP_RADIUS = 1.8;           //the bead at break-off, + up to 0.8 px
const float DRIP_HEAD_RADIUS = 1.4;      //the trickle's head
const float DRIP_TRAIL_HALF_WIDTH = 0.9;
const float DRIP_TRAIL_FADE = 1.2;       //seconds for the wet trail to dry into the painting
const float DRIP_TRAIL_ALPHA = 0.5;
const float DRIP_GRAVITY = 1150.0;       //px/s^2: the ~28 px fall takes about 0.2 s
const vec3 DRIP_BLOOD = vec3(142.0, 15.0, 15.0) / 255.0;  //art style: Fresh blood
const vec3 DRIP_RIM = vec3(61.0, 8.0, 6.0) / 255.0;       //art style: Old blood
const vec3 DRIP_BEAD = vec3(74.0, 20.0, 15.0) / 255.0;    //the bead and drop: the painted strand is about (55, 28, 22)

//Straight-alpha 'over' for the drip layer (the gui Over() takes a vec4 destination)
vec4 DripOver(vec4 dst, vec3 rgb, float a){
    return a > 0.0 ? Over(dst, rgb, clamp(a, 0.0, 1.0)) : dst;
}

//A blob (ellipse) of blood lit from the fire on the right: dark rim, a highlight up and to the right
vec4 DripBlob(vec4 acc, vec2 px, vec2 centre, vec2 radius, float flicker){
    vec2 q = (px - centre) / radius;
    float nd = length(q);
    float d = (nd - 1.0) * min(radius.x, radius.y);
    float a = (1.0 - smoothstep(-0.5, 0.5, d)) * smoothstep(0.3, 0.75, min(radius.x, radius.y));  //thin shapes fade, never shimmer
    if (a <= 0.0){
        return acc;
    }
    vec3 col = mix(DRIP_BEAD, DRIP_RIM * 0.7, smoothstep(0.4, 1.0, nd));
    float spec = 1.0 - smoothstep(0.05, 0.4, length(q - vec2(0.35, -0.35)));
    col = mix(col, mix(MENU_GLINT_RED, MENU_FIRE_HOT, 0.35), spec * (0.45 + 0.2 * flicker));
    return DripOver(acc, col, a * 0.95);
}

//Distance from p to the segment a-b, and how far along it (0..1) the nearest point is
vec2 SegmentDistance(vec2 p, vec2 a, vec2 b){
    vec2 ab = b - a;
    float h = clamp(dot(p - a, ab) / dot(ab, ab), 0.0, 1.0);
    return vec2(length(p - a - ab * h), h);
}

//One drip, t seconds after it started (t >= 0); n: the drip's number (seeds its hashes)
vec4 DripAt(vec2 px, float t, float n, float flicker){
    vec4 acc = vec4(0.0);
    float trickleTime = DRIP_TRICKLE_TIME + 0.4 * bgHash(vec2(n, 1.0));
    float swellTime = DRIP_SWELL_TIME + 0.4 * bgHash(vec2(n, 2.0));
    float radius = DRIP_RADIUS + 0.8 * bgHash(vec2(n, 3.0));
    float landY = DRIP_LAND_Y + (bgHash(vec2(n, 4.0)) - 0.5) * 8.0;

    //Trickle: the head runs the path (blade edge, then the strand), easing in; the trail behind it dries
    float len1 = length(DRIP_STRAND_TOP - DRIP_TRICKLE_START);
    float len2 = length(DRIP_STRAND_END - DRIP_STRAND_TOP);
    float pathLen = len1 + len2;
    float headS = pathLen * pow(min(t / trickleTime, 1.0), 1.3);
    vec2 seg1 = SegmentDistance(px, DRIP_TRICKLE_START, DRIP_STRAND_TOP);
    vec2 seg2 = SegmentDistance(px, DRIP_STRAND_TOP, DRIP_STRAND_END);
    vec2 near = seg1.x < seg2.x ? vec2(seg1.x, seg1.y * len1) : vec2(seg2.x, len1 + seg2.y * len2);
    if (near.y <= headS){
        float passedAt = trickleTime * pow(near.y / pathLen, 1.0 / 1.3);
        float dry = 1.0 - smoothstep(0.0, DRIP_TRAIL_FADE, t - passedAt);
        float a = (1.0 - smoothstep(DRIP_TRAIL_HALF_WIDTH - 0.5, DRIP_TRAIL_HALF_WIDTH + 0.5, near.x)) * dry * DRIP_TRAIL_ALPHA;
        acc = DripOver(acc, mix(DRIP_BEAD, DRIP_BLOOD, 0.3), a);
    }
    if (t < trickleTime){
        vec2 head = headS < len1 ? mix(DRIP_TRICKLE_START, DRIP_STRAND_TOP, headS / len1)
                                 : mix(DRIP_STRAND_TOP, DRIP_STRAND_END, (headS - len1) / len2);
        return DripBlob(acc, px, head, vec2(DRIP_HEAD_RADIUS), flicker);
    }

    //Swell, then stretch and break: the bead hangs from the strand's end on a neck that thins to nothing
    float tb = t - trickleTime;
    if (tb < swellTime + DRIP_BREAK_TIME){
        float r = mix(DRIP_HEAD_RADIUS, radius, smoothstep(0.0, 1.0, tb / swellTime));
        float u = clamp((tb - swellTime) / DRIP_BREAK_TIME, 0.0, 1.0);
        vec2 centre = DRIP_STRAND_END + vec2(0.0, r * 0.7 + 3.0 * u);
        vec2 neck = SegmentDistance(px, DRIP_STRAND_END, centre);
        float neckRadius = r * 0.55 * (1.0 - u);
        float a = (1.0 - smoothstep(neckRadius - 0.5, neckRadius + 0.5, neck.x)) * smoothstep(0.3, 0.75, neckRadius);
        acc = DripOver(acc, DRIP_BEAD, a * 0.95);
        return DripBlob(acc, px, centre, vec2(r * (1.0 - 0.15 * u), r * (1.0 + 0.5 * u)), flicker);
    }

    //Fall under gravity, stretched by its speed; what is left on the strand shrinks back
    float tf = tb - swellTime - DRIP_BREAK_TIME;
    float y0 = DRIP_STRAND_END.y + radius * 0.7 + 3.0;
    float landTime = sqrt(2.0 * max(landY - radius - y0, 1.0) / DRIP_GRAVITY);
    if (tf < 0.25){
        acc = DripBlob(acc, px, DRIP_STRAND_END + vec2(0.0, 1.0), vec2(radius * 0.5 * (1.0 - tf / 0.25)), flicker);
    }
    if (tf < landTime){
        float speed = DRIP_GRAVITY * tf;
        vec2 centre = vec2(DRIP_STRAND_END.x, y0 + 0.5 * DRIP_GRAVITY * tf * tf);
        return DripBlob(acc, px, centre, vec2(radius * 0.85, radius * (1.15 + min(speed / 600.0, 0.5))), flicker);
    }

    //Splash: a flat ring spreading on the pile and a few droplets kicked up, fading out
    float ts = tf - landTime;
    if (ts < DRIP_SPLASH_TIME){
        float k = ts / DRIP_SPLASH_TIME;
        float fade = pow(1.0 - k, 1.5);
        vec2 land = vec2(DRIP_STRAND_END.x, landY);
        vec2 ringRadius = vec2(1.5 + 5.0 * k, 0.8 + 1.4 * k);
        float ring = abs(length((px - land) / ringRadius) - 1.0) * ringRadius.y;
        acc = DripOver(acc, DRIP_BEAD, (1.0 - smoothstep(0.4, 1.1, ring)) * fade * 0.9);
        for (int i = 0; i < 3; i++){
            float hx = bgHash(vec2(n, 10.0 + float(i)));
            float hy = bgHash(vec2(n, 20.0 + float(i)));
            vec2 drop = land + vec2((hx - 0.5) * 80.0 * ts, -(40.0 + 40.0 * hy) * ts + 0.5 * DRIP_GRAVITY * 0.6 * ts * ts);
            if (drop.y <= landY + 1.0){
                vec4 droplet = DripBlob(vec4(0.0), px, drop, vec2(0.85), flicker);
                acc = DripOver(acc, droplet.rgb, droplet.a * fade);
            }
        }
    }
    return acc;
}

//The drip layer (straight alpha) at image px: the current drip and, early in its slot, the one before (still splashing)
vec4 SwordDrip(vec2 px, float time, float flicker){
    if (px.x < DRIP_BOX.x || px.x > DRIP_BOX.z || px.y < DRIP_BOX.y || px.y > DRIP_BOX.w){
        return vec4(0.0);
    }
    float n = floor(time / DRIP_SLOT);
    vec4 acc = vec4(0.0);
    for (int back = 1; back >= 0; back--){
        float m = n - float(back);
        float t = time - m * DRIP_SLOT - DRIP_JITTER * bgHash(vec2(m, 0.0));
        if (t >= 0.0){
            vec4 drip = DripAt(px, t, m, flicker);
            acc = DripOver(acc, drip.rgb, drip.a);
        }
    }
    return acc;
}

vec4 MenuBlood(float time){
    vec4 texel = SetAlpha(texture(s_texture, vec3(v_texture, z_texture0)));
    vec3 mask = texture(s_texture, vec3(v_texture, 1.0)).rgb;
    float wet = mask.r;
    float fire = mask.g;
    vec2 px = vec2(v_texture.x, 1.0 - v_texture.y) * MENU_BG_SIZE;  //image px, y down like the painting
    float flicker = MenuFireFlicker(time, px);
    vec3 col = texel.rgb;

    if (wet > 0.002){
        float light = fire * (MENU_FIRE_WARMTH + MENU_FIRE_FLICKER * flicker);
        col = col * (1.0 + light) + MENU_FIRE_EMBER * MENU_FIRE_GLOW * fire * (1.0 + flicker) * 0.5;

        vec2 sheenUv = px / vec2(MENU_SHEEN_SCALE * 1.6, MENU_SHEEN_SCALE) + MENU_SHEEN_DRIFT * time;
        float glint = smoothstep(0.68, 0.95, bgNoise(sheenUv)) * wet * MENU_SHEEN_STRENGTH;
        glint *= 0.7 + 0.3 * flicker * fire;
        col += mix(MENU_GLINT_RED, MENU_FIRE_HOT, 0.25 + 0.5 * fire) * glint;

        col *= 1.0 + wet * MENU_SWING_DEPTH * sin(time * 6.2832 / MENU_SWING_PERIOD);
    }

    vec4 drip = SwordDrip(px, time, flicker);
    col = mix(col, drip.rgb, drip.a);
    return vec4(clamp(col, 0.0, 1.0), texel.a);
}

void main()
{
    float effectNo = effect_params[0];
    vec4 texel = texture(s_texture, vec3(v_texture, z_texture0));
    texel = SetAlpha(texel);

    if (effectNo == 3){
        texel = RunicText(effect_params[1], effect_params[2]);
    }

    if (effectNo == 4){  //menu background
        texel = MenuBlood(effect_params[1]);
    }
    
    if (effectNo == 1){
        texel = OverlayTexture(texel, GetTexture(z_texture1));
    }

    if (effectNo == 2){
        vec4 hp_texel = GetHpTexel(effect_params[1], effect_params[2], effect_params[3]);
        texel = OverlayTexture(texel, hp_texel);
        if (effect_params[3] == 634){
            texel = OverlayTexture(texel, GetTexture(3));
        }
    }

    DiscardTransparent(texel);
    out_color = texel;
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
light_pos_radius_height_loc1 = None
light_color_intensity_loc1 = None
light_softness_loc1 = None
rotation_loc1 = None
ambient_lght_loc1 = None
lght_src_count1 = None
lighting_enabled_loc1 = None
time_loc1 = None
alpha_loc1 = None

AMBIENT_LIGHT = 0.23   # brightness of unlit areas
LIGHT_SOFTNESS = lighting.LIGHT_SOFTNESS  # k in the soft light ceiling (defined in lighting, shared with shadow_casts); higher = brighter single lights, faster saturation
lighting_enabled = True  # debug toggle (L key); uploaded every frame by instance_renderer.set_lights

view_loc2 = None
proj_loc2 = None
switcher_loc2 = None

#Shader program compilation
def prepare_GL_env():
    global entity_shader
    global gui_shader

    global view_loc1
    global proj_loc1
    global switcher_loc1
    global light_pos_radius_height_loc1
    global light_color_intensity_loc1
    global light_softness_loc1
    global ambient_lght_loc1
    global lght_src_count1
    global lighting_enabled_loc1
    global time_loc1
    global alpha_loc1

    global view_loc2
    global proj_loc2
    global switcher_loc2

    entity_shader = compileProgram(compileShader(vertex_src1, GL_VERTEX_SHADER), compileShader(fragment_src1, GL_FRAGMENT_SHADER))
    gui_shader = compileProgram(compileShader(vertex_src2, GL_VERTEX_SHADER), compileShader(fragment_src2, GL_FRAGMENT_SHADER))

    glUseProgram(entity_shader)
    glClearColor(0,0,0,1)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    create_menu_look_at_and_projection_matrix()

    #Shader uniforms
    view_loc1 = glGetUniformLocation(entity_shader, "view")
    proj_loc1 = glGetUniformLocation(entity_shader, "projection")
    switcher_loc1 = glGetUniformLocation(entity_shader, "switcher")
    alpha_loc1 = glGetUniformLocation(entity_shader, "alpha")
    light_pos_radius_height_loc1 = glGetUniformLocation(entity_shader, "lightPosRadiusHeight")
    light_color_intensity_loc1 = glGetUniformLocation(entity_shader, "lightColorIntensity")
    light_softness_loc1 = glGetUniformLocation(entity_shader, "lightSoftness")
    ambient_lght_loc1 = glGetUniformLocation(entity_shader, "ambientLight")
    lght_src_count1 = glGetUniformLocation(entity_shader, "lightSourceCount")
    lighting_enabled_loc1 = glGetUniformLocation(entity_shader, "lightingEnabled")
    time_loc1 = glGetUniformLocation(entity_shader, "time")

    glUniformMatrix4fv(proj_loc1, 1, GL_FALSE, projection)
    glUniform1f(ambient_lght_loc1, AMBIENT_LIGHT)
    glUniform1f(light_softness_loc1, LIGHT_SOFTNESS)
    glUniform1i(lighting_enabled_loc1, 1)  # GLSL uniforms default to 0 = fullbright
    # screenTex on unit 1: two sampler types on the same unit (s_texture is on 0) would make every draw invalid
    glUniform1i(glGetUniformLocation(entity_shader, "screenTex"), 1)

    glUseProgram(gui_shader)

    view_loc2 = glGetUniformLocation(gui_shader, "view")
    proj_loc2 = glGetUniformLocation(gui_shader, "projection")
    switcher_loc2 = glGetUniformLocation(gui_shader, "switcher")

    glUniformMatrix4fv(proj_loc2, 1, GL_FALSE, projection)
    glUniformMatrix4fv(view_loc2, 1, GL_FALSE, look_at_matrix2)

def create_menu_look_at_and_projection_matrix():
    global projection
    global look_at_matrix2

    projection = pyrr.matrix44.create_orthogonal_projection_matrix(-screen_width//2, screen_width//2, -screen_height//2, screen_height//2, 0, 10000)
    look_at_matrix2 = pyrr.matrix44.create_look_at(pyrr.Vector3([0, 0, 10000]), pyrr.Vector3([0, 0, 0]), pyrr.Vector3([0, 1, 0]))

def update_camera(camera_x, camera_y):
    global look_at_matrix1

    look_at_matrix1 = pyrr.matrix44.create_look_at(pyrr.Vector3([camera_x, camera_y, 10000]), pyrr.Vector3([camera_x, camera_y, 0]), pyrr.Vector3([0, 1, 0]))
    glUniformMatrix4fv(view_loc1, 1, GL_FALSE, look_at_matrix1)
    