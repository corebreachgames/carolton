extends Node3D

const START := Vector2(-3.75,-13.4)
const RADIUS := 0.268
const BRIDGE := Vector2(8.539,-1.283)
# Last row of cobbles on the south road in model/village.py.
const PATH_END := Vector2(0,-21)
const MUSIC_DB := -18.0
const STEP_METERS := 1.84
var data: Dictionary
var eye := Camera3D.new()
var foot := START
var yaw := -0.204
var pitch := 0.169
var boxes: Array[Rect2] = []
var turns: Array[float] = []
var doors := []
var fires := []
var elapsed := 0.0
# Start halfway through the cycle so the first footfall comes promptly.
var step_phase := 0.5
var sway := 0.0
var height := 0.0
var preview := false
var paused_walk := false
var hint := Label.new()
var exit_prompt := preload("res://exit_prompt.gd").new()
var exit_armed := true
var quitting := false

func _ready():
    data=JSON.parse_string(FileAccess.get_file_as_string("res://layout.json"))
    var model=preload("res://village.glb").instantiate()
    add_child(model)
    for b in data.boxes:
        boxes.append(Rect2(b[0],b[1],b[2]*.5,b[3]*.5))
        turns.append(b[4])
    for d in data.doors:
        var leaf=model.find_child(d[0],true,false)
        assert(leaf != null)
        doors.append([leaf,Vector2(d[1],d[2]),0.0])
    eye.fov=70
    eye.near=.038
    eye.far=185
    add_child(eye)
    atmosphere()
    snowfall()
    chimney_smoke()
    add_child(hint)
    add_child(exit_prompt)
    exit_prompt.quit_requested.connect(quit_village)
    hint.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
    hint.offset_top=-70
    hint.horizontal_alignment=HORIZONTAL_ALIGNMENT_CENTER
    hint.add_theme_font_size_override("font_size",18)
    hint.add_theme_color_override("font_color",Color("fff4df"))
    hint.add_theme_color_override("font_shadow_color",Color("151128"))
    hint.add_theme_constant_override("shadow_outline_size",5)
    hint.text="W A S D   Walk       •       Mouse   Look       •       Shift   Brisk walk       •       Esc   Release mouse       •       M   Sound       •       N   Music"
    var args=OS.get_cmdline_user_args()
    if "--check" in args:
        check_walk()
        return
    if "--views" in args:
        preview=true
        hint.hide()
        capture()
        return
    wind=audio("wind",-25,true)
    embers=audio("embers",-70,true)
    music=audio("carol",MUSIC_DB-18.0,true)
    bell=audio("bell",-23)
    snow_step=audio("snow",-26)
    floor_step=audio("floor",-27)
    # Let each quiet tail finish even at the briskest walking pace.
    snow_step.max_polyphony=3
    floor_step.max_polyphony=3
    Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
    update_view()

func atmosphere():
    var world=WorldEnvironment.new()
    var env=Environment.new()
    world.environment=env
    add_child(world)
    env.background_mode=Environment.BG_SKY
    env.sky=Sky.new()
    var skymat=ShaderMaterial.new()
    skymat.shader=preload("res://twilight.gdshader")
    env.sky.sky_material=skymat
    env.ambient_light_source=Environment.AMBIENT_SOURCE_COLOR
    env.ambient_light_color=Color("92adff")
    env.ambient_light_energy=.287
    env.reflected_light_source=Environment.REFLECTION_SOURCE_SKY
    env.tonemap_mode=Environment.TONE_MAPPER_ACES
    env.tonemap_white=5.0
    env.tonemap_exposure=.57
    env.glow_enabled=true
    env.glow_intensity=.482
    env.glow_strength=.886
    env.glow_bloom=.018
    env.glow_hdr_threshold=.938
    env.glow_blend_mode=Environment.GLOW_BLEND_MODE_ADDITIVE
    env.ssao_enabled=true
    env.ssao_radius=1.5
    env.ssao_intensity=2.38
    env.ssao_power=1.65
    env.fog_enabled=true
    env.fog_light_color=Color("8795d7")
    env.fog_light_energy=.228
    env.fog_density=.009
    env.fog_sky_affect=.09
    var moon=DirectionalLight3D.new()
    add_child(moon)
    moon.rotation_degrees=Vector3(-51,-38,0)
    moon.light_color=Color("a1baff")
    moon.light_energy=.37
    moon.shadow_enabled=true
    moon.directional_shadow_max_distance=56
    moon.shadow_blur=1.6
    for l in data.lights:
        var light=OmniLight3D.new()
        light.position=Vector3(l[0],l[2],-l[1])
        light.light_energy=l[3]*(.65 if l[5]=="inside" else 1.0)
        light.omni_range=l[4]
        light.omni_attenuation=1.48
        light.light_color=Color("ff9e48") if l[5]!="fire" else Color("ff792d")
        light.light_size=.16
        light.light_specular=.189
        light.distance_fade_enabled=true
        light.distance_fade_begin=26
        light.distance_fade_length=10
        if l[5]=="fire": fires.append(light)
        add_child(light)

func indoors(p:Vector2,pad:float=0.0)->bool:
    for h in data.houses:
        var q=(p-Vector2(h[0],h[1])).rotated(-h[2])
        if absf(q.x)<h[3]*.5+pad and q.y > -pad and q.y<h[4]+pad:return true
    return false

func snowfall():
    var snow=MultiMeshInstance3D.new()
    var mm=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    mm.use_custom_data=true
    mm.mesh=QuadMesh.new()
    mm.instance_count=11500
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://flurry.gdshader")
    snow.material_override=mat
    for i in mm.instance_count:
        var p=Vector2(randf_range(-34,34),randf_range(-28,28))
        while indoors(p,.62): p=Vector2(randf_range(-34,34),randf_range(-28,28))
        mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(p.x,0,-p.y)))
        mm.set_instance_custom_data(i,Color(randf()*TAU,randf_range(.38,1.1),randf()*16,randf_range(.45,1.15)))
    snow.multimesh=mm
    snow.custom_aabb=AABB(Vector3(-36,-1,-30),Vector3(72,19,60))
    add_child(snow)

func move_player(delta:Vector2):
    var steps=maxi(1,ceili(delta.length()/.104))
    for j in steps:
        var p=foot+delta/steps
        for i in boxes.size():
            var b=boxes[i]
            var diff=p-b.position
            if diff.length_squared()>(b.size.length_squared()+8.0):continue
            var q=diff.rotated(-turns[i])
            var normal=q-q.clamp(-b.size,b.size)
            var dist=normal.length()
            if dist>0 and dist<RADIUS:p+=normal.rotated(turns[i])*((RADIUS-dist)/dist)
        # The open door rests along the left side of the entrance.
        for i in doors.size():
            if doors[i][2]<.94:continue
            var a=data.doors[i][3]
            var local=(p-doors[i][1]).rotated(-a)
            var nearest=Vector2(-.83,clampf(local.y,0,1.65))
            var gap=local-nearest
            if gap.length()<RADIUS+.1:
                p+=(gap.normalized()*(RADIUS+.1)-gap).rotated(a)
        var radii=Vector2(data.radius[0],data.radius[1])-Vector2.ONE*RADIUS
        foot=(p/radii).limit_length()*radii

func swing(dt:float):
    for door in doors:
        var near=foot.distance_to(door[1])<2.92
        if near and door[2]==0 and bell:
            bell.pitch_scale=randf_range(.795,1.082)
            bell.play()
        door[2]=move_toward(door[2],1.0 if near else 0.0,dt*2.55)
        door[0].rotation.y=smoothstep(0,1,door[2])*1.57

func _input(e):
    if preview or quitting:return
    if exit_prompt.visible:
        if e.is_action_pressed("ui_cancel"):
            get_viewport().set_input_as_handled()
            exit_prompt.stay()
        return
    if e is InputEventKey and e.pressed and not e.echo:
        if e.keycode==KEY_ESCAPE:
            paused_walk=!paused_walk
            Input.mouse_mode=Input.MOUSE_MODE_VISIBLE if paused_walk else Input.MOUSE_MODE_CAPTURED
            hint.text="Click to return to the village"
            hint.visible=paused_walk
            hint.modulate.a=1
        if e.keycode==KEY_F11:
            var win=get_window()
            win.mode=Window.MODE_WINDOWED if win.mode==Window.MODE_FULLSCREEN else Window.MODE_FULLSCREEN
        if e.keycode==KEY_M:
            muted=!muted
            AudioServer.set_bus_mute(0,muted)
        if e.keycode==KEY_N:
            music_on=!music_on
            music.stream_paused=not music_on
        if e.keycode in [KEY_EQUAL, KEY_PLUS, KEY_KP_ADD]:
            music_db=minf(music_db+2.0,-8.0)
        if e.keycode in [KEY_MINUS, KEY_KP_SUBTRACT]:
            music_db=maxf(music_db-2.0,-40.0)
        if e.keycode==KEY_R:
            foot=START
            yaw=-.204
            pitch=.169
    if e is InputEventMouseButton and e.pressed:
        Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
        paused_walk=false
        hint.hide()
    if e is InputEventMouseMotion and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED:
        yaw-=e.relative.x*.0021
        pitch=clampf(pitch-e.relative.y*.0021,-1.43,1.43)

func key(k): return float(Input.is_physical_key_pressed(k))

func update_view():
    var v=foot-BRIDGE
    height=0
    if absf(v.y)<1.0 and absf(v.x)<4.12:height=.74*(1.0-v.x*v.x/16.0)+.05
    if indoors(foot):height=.128
    eye.position=Vector3(foot.x,1.64+height-sway*cos(TAU*step_phase)*.027,-foot.y)
    eye.rotation=Vector3(pitch,yaw,0)

func _process(dt):
    elapsed+=dt
    for i in fires.size():
        fires[i].light_energy=2.69+.411*sin(13*elapsed+i)+.36*sin(19.51*elapsed)
    if preview or paused_walk or exit_prompt.visible:return
    hint.modulate.a=1.0-smoothstep(4,6,elapsed)
    dt=minf(dt,.08)
    yaw+=dt*1.65*(key(KEY_LEFT)-key(KEY_RIGHT))
    pitch=clampf(pitch+dt*(key(KEY_UP)-key(KEY_DOWN)),-1.43,1.43)
    var v=Vector2(key(KEY_D)-key(KEY_A),key(KEY_W)-key(KEY_S)).normalized().rotated(yaw)
    var step=v*dt*(5.3 if key(KEY_SHIFT) else 3.24)
    var before=foot
    move_player(step)
    var distance=foot.distance_to(before)
    # Each step sounds at the low point of the bob. Keep fractional travel
    # across frames so the cadence stays the same at different frame rates.
    step_phase+=distance/STEP_METERS
    var footfall := step_phase>=1.0
    if footfall:
        step_phase-=1.0
    sway=move_toward(sway,float(distance>.001),dt*5.0)
    swing(dt)
    update_view()
    soundscape(footfall,dt)
    check_path_end()

func check_path_end():
    var offset := foot-PATH_END
    # Include the short stretch of snow beyond the road up to the mountain.
    if absf(offset.x)>3.0 or offset.y>2.5:
        exit_armed=true
    elif exit_armed and absf(offset.x)<=1.35 and offset.y<=.4:
        exit_armed=false
        hint.hide()
        exit_prompt.open()

func quit_village():
    if quitting:return
    quitting=true
    exit_prompt.explore.disabled=true
    exit_prompt.leave.disabled=true
    var sounds=[music,wind,embers,snow_step,floor_step,bell]
    var fade=create_tween().set_parallel()
    for player in sounds:
        fade.tween_property(player,"volume_db",-80.0,.18)
    await fade.finished
    for player in sounds:player.stop()
    # Allow the mixer to release the looping streams before shutdown.
    await get_tree().create_timer(.12).timeout
    get_tree().quit()

func check_walk():
    preview=true
    var failed=false
    for i in data.houses.size():
        var h=data.houses[i]
        var door=doors[i]
        var axis=Vector2.UP.rotated(h[2])
        var center=Vector2(h[0],h[1])
        foot=center+axis*3.1
        swing(1)
        for j in 75:
            move_player(-axis*.081)
            swing(1./60)
        var inside=indoors(foot) and foot.distance_to(center-axis*2.975)<.08 and door[2]>.95
        for j in 75:
            move_player(axis*.081)
            swing(1./60)
        swing(1)
        var ok=inside and not indoors(foot) and door[2]==0.0
        print(door[0].name, " enter, exit, close ",ok," at ",foot)
        if not ok:failed=true
        # Approach to the right of the door must be stopped by the wall.
        foot=center+axis*1.8+axis.orthogonal()*1.72
        move_player(-axis*2.55)
        if indoors(foot):failed=true
    foot=BRIDGE-Vector2(4.05,0)
    move_player(Vector2(4.05,0))
    update_view()
    if height<.73:failed=true
    move_player(Vector2(4.05,0))
    print("Across the bridge ",foot)
    if foot.x<BRIDGE.x+4:failed=true
    foot=Vector2(0,-21)
    move_player(Vector2(0,-22))
    print("Southern perimeter ",foot)
    if foot.y < -24 or foot.y > -22: failed=true
    for i in 72:
        var v=Vector2.RIGHT.rotated(TAU*i/72)
        foot=v*Vector2(30.72,23.72)
        move_player(v*2)
        if (foot/Vector2(31,24)).length()>1:failed=true
    print("Entrances, walls, bridge and mountain ring passed: ",not failed)
    get_tree().quit(1 if failed else 0)

func capture():
    var folder=OS.get_cmdline_user_args()[-1]
    var views=[
        ["arrival",eye.position,Vector3.ZERO],
        ["square",Vector3(-6.93,1.64,4.21),Vector3(1.4,3.44,-1.3)],
        ["postcard",Vector3(-4.5,6.38,15.09),Vector3(.37,4.987,-1.67)],
        ["bridge",Vector3(3.98,1.64,1.283),Vector3(17,2.52,-.2)],
        ["aerial",Vector3(.01,36,12),Vector3.ZERO]]
    for i in [1,0,6]:
        var h=data.houses[i]
        var x=Vector2(h[0],h[1])
        var axis=Vector2.UP.rotated(h[2])
        for dist in [6.1,2.23,-1.17]:
            var p=x+axis*dist
            var q=x-axis*4
            views.append([doors[i][0].name+str(dist),Vector3(p.x,1.75,-p.y),Vector3(q.x,3.99 if dist>4 else 1.69,-q.y)])
    for item in views:
        if item[0]=="arrival":update_view()
        else:
            eye.position=item[1]
            eye.look_at(item[2])
            foot=Vector2(eye.position.x,-eye.position.z)
        swing(1)
        for i in 7: await RenderingServer.frame_post_draw
        get_viewport().get_texture().get_image().save_png(folder+"/"+item[0]+".png")
    await get_tree().process_frame
    get_tree().quit()

func chimney_smoke():
    var puffs=MultiMeshInstance3D.new()
    var mm=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    mm.use_custom_data=true
    mm.mesh=QuadMesh.new()
    mm.instance_count=data.smoke.size()*13
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://puffs.gdshader")
    puffs.material_override=mat
    for i in mm.instance_count:
        var p=data.smoke[floori(i/13.0)]
        mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(p[0],p[2],-p[1])))
        mm.set_instance_custom_data(i,Color(i*.076923+floorf(i/13.)*.219,0,0))
    puffs.multimesh=mm
    puffs.custom_aabb=AABB(Vector3(-30,6,-24),Vector3(60,14,48))
    add_child(puffs)

var wind:AudioStreamPlayer
var embers:AudioStreamPlayer
var music:AudioStreamPlayer
var music_on:=true
var music_db:=MUSIC_DB
var bell:AudioStreamPlayer
var snow_step:AudioStreamPlayer
var floor_step:AudioStreamPlayer
var muted:=false
func audio(file:String,db:float,loop=false)->AudioStreamPlayer:
    var player=AudioStreamPlayer.new()
    add_child(player)
    player.stream=load("res://"+file+".wav")
    player.volume_db=db
    if loop:
        player.stream.loop_mode=AudioStreamWAV.LOOP_FORWARD
        player.stream.loop_end=roundi(player.stream.get_length()*player.stream.mix_rate)
        player.play()
    return player

func soundscape(footfall:bool,dt:float):
    var nearest=20.0
    for fire in fires:nearest=minf(nearest,eye.position.distance_to(fire.position))
    var inside=indoors(foot)
    var db=-22.0 if not inside else -37.0
    wind.volume_db=move_toward(wind.volume_db,db,dt*16)
    embers.volume_db=move_toward(embers.volume_db,-16-4*nearest if inside else -70.0,dt*41)
    # Ease the whole arrangement back without pumping on individual steps.
    var hearth=1.0-smoothstep(1.2,5.5,nearest) if inside else 0.0
    var target_db=music_db-3.0*sway-5.5*hearth
    var rate=15.0 if elapsed<1.5 else 4.0
    music.volume_db=move_toward(music.volume_db,target_db,dt*rate)
    if footfall:
        var stride := floor_step if inside or height>.01 else snow_step
        stride.pitch_scale=randf_range(.94,1.04)
        stride.play()
