shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_lambert_wrap, specular_disabled;
varying float alpha;
void vertex(){
    float age=fract(TIME*.155+INSTANCE_CUSTOM.x);
    vec3 p=MODEL_MATRIX[3].xyz;
    p+=vec3(age*age*2.45+.18*sin(7.*age+TIME),age*4.6,.24*sin(9.*age+TIME*.7));
    alpha=.165*(1.-age)*smoothstep(.0,.135,age);
    MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],vec4(p,1.));
    VERTEX.xy*=.53+age*2.37;
}
void fragment(){
    ALBEDO=vec3(.68,.65,.7);
    EMISSION=vec3(.27,.27,.34);
    ROUGHNESS=1.;
    ALPHA=alpha*(1.-smoothstep(.08,.5,length(UV-.5)));
}
