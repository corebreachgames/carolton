shader_type sky;

float random2(vec2 v) {
    vec3 p=fract(v.xyx*vec3(.1031,.11369,.13787));
    p+=dot(p,p.yzx+19.19);
    return fract((p.x+p.y)*p.z);
}
void sky(){
    vec3 dir=EYEDIR;
    float h=max(0.,dir.y);
    vec3 horizon=vec3(.727,.254,.191);
    vec3 sky=mix(horizon,vec3(.056,.081,.236),smoothstep(.04,.386,h));
    sky=mix(sky,vec3(.005,.011,.062),smoothstep(.29,.84,h));
    vec2 uv=vec2(atan(dir.x,dir.z),asin(h))*148.;
    float r=random2(floor(uv));
    sky+=step(.968,r)*smoothstep(.23,.55,h)*(1.-smoothstep(0.,.142,length(fract(uv)-.5)))*vec3(.772,.854,1.48);
    float d=distance(dir,normalize(vec3(.505,.589,-1.)));
    sky+=vec3(1.,.875,.688)*(.27*exp(-8.*d)+.87*exp(-32.*d)+3.5*(1.-smoothstep(.045,.047,d)));
    COLOR=sky;
}
