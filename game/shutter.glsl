#[compute]
#version 450
layout(local_size_x=8, local_size_y=8, local_size_z=1) in;
layout(set=0, binding=0) uniform sampler2D scene;
layout(set=0, binding=1) uniform sampler2D motion;
layout(set=0, binding=2) uniform sampler2D depth;
layout(rgba16f, set=0, binding=3) uniform restrict writeonly image2D result;

layout(push_constant, std430) uniform Params { int copy_only; } params;

void main() {
    ivec2 pixel = ivec2(gl_GlobalInvocationID.xy);
    ivec2 size = imageSize(result);
    if (any(greaterThanEqual(pixel, size))) return;
    vec2 uv = (vec2(pixel)+0.5)/vec2(size);
    vec4 center = texelFetch(scene, pixel, 0);
    if (params.copy_only != 0) {
        imageStore(result, pixel, center);
        return;
    }
    vec2 velocity = texelFetch(motion, pixel, 0).xy;
    float travel = length(velocity * vec2(size));
    // Ignore jitter and disocclusions on camera cuts. Short shutter for first person.
    if (travel < 1.5 || travel > 0.19 * size.x) {
        imageStore(result, pixel, center);
        return;
    }
    vec2 stride = velocity * min(0.34, 14.0 / travel) / 6.0;
    float z = texelFetch(depth, pixel, 0).r;
    vec3 sum = center.rgb;
    float weight = 1.0;
    for (int i = -3; i <= 3; ++i) {
        if (i == 0) continue;
        vec2 pos = uv + float(i)*stride;
        // Relative reverse-Z rejection protects silhouettes against bright windows.
        float sample_z = textureLod(depth, pos, 0).r;
        float dz = abs(sample_z-z) / max(max(z, sample_z), 0.00001);
        float w = (1.0-smoothstep(0.04, 0.19, dz))*(1.0-0.12*abs(float(i)));
        sum += textureLod(scene, pos, 0).rgb * w;
        weight += w;
    }
    imageStore(result, pixel, vec4(sum/weight, center.a));
}
