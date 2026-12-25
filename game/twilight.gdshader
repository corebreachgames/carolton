shader_type sky;

// Same scene-linear panorama for visible sky, irradiance and specular prefilter.
uniform sampler2D blue_hour : filter_linear, repeat_enable;

void sky() {
    vec2 uv = vec2(atan(EYEDIR.x, EYEDIR.z) / TAU, 0.5 - asin(clamp(EYEDIR.y, -1.0, 1.0)) / PI);
    COLOR = textureLod(blue_hour, uv, 0.0).rgb * vec3(0.72, 0.71, 1.0);
}
