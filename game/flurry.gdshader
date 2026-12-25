shader_type spatial;
render_mode cull_disabled, depth_draw_never, diffuse_lambert_wrap, specular_disabled;
varying float alpha;
void vertex(){
    vec4 d=INSTANCE_CUSTOM;
    vec3 p=MODEL_MATRIX[3].xyz;
    float t=TIME*d.y+d.x;
    p.y=mod(d.z-TIME*d.w,16.);
    p.x+=sin(t)*.42;
    p.z+=cos(.63*t)*.31;
    float dist=length(CAMERA_POSITION_WORLD-p);
    alpha=smoothstep(.28,1.9,dist)*(1.-smoothstep(14.,32.,dist))*(.53+.28*cos(t));
    MODELVIEW_MATRIX=VIEW_MATRIX*mat4(INV_VIEW_MATRIX[0],INV_VIEW_MATRIX[1],INV_VIEW_MATRIX[2],vec4(p,1.));
    VERTEX.xy*=.019+.027*d.y;
}
void fragment(){
    ALBEDO=vec3(.89,.94,1.);
    EMISSION=vec3(.71,.89,1.29);
    ROUGHNESS=.88;
    ALPHA=alpha*(1.-smoothstep(.1,.5,length(UV-.5)));
}
