extends Node3D

const START := Vector2(-1.82,-16.4)
const START_YAW := -.11
const RADIUS := 0.268
var bridge: Vector2
var path_end: Vector2
var gazebo: Vector2
var bounds: Vector2
const MUSIC_DB := -18.0
const STEP_METERS := 1.84
var data: Dictionary
var rooms: Array
var eye := Camera3D.new()
var foot := START
var yaw := START_YAW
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
    rooms=data.houses+[data.greenhouse]
    bridge=Vector2(data.bridge[0],data.bridge[1])
    path_end=Vector2(data.path_end[0],data.path_end[1])
    gazebo=Vector2(data.gazebo.center[0],data.gazebo.center[1])
    bounds=Vector2(data.radius[0],data.radius[1])
    var model=preload("res://village.glb").instantiate()
    add_child(model)
    for b in data.boxes:
        boxes.append(Rect2(b[0],b[1],b[2]*.5,b[3]*.5))
        turns.append(b[4])
    for d in data.doors+[data.engine_bay]:
        var leaf=model.find_child(d[0],true,false)
        assert(leaf != null)
        var right:Node3D=null
        if d.size()>4:
            right=model.find_child(d[4],true,false)
            assert(right != null)
        doors.append([leaf,Vector2(d[1],d[2]),0.0,d[3],right,d[5] if right else .83])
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
    env.ambient_light_energy=.194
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
    env.fog_light_energy=.178
    env.fog_density=.0076
    env.fog_sky_affect=.09
    var moon=DirectionalLight3D.new()
    add_child(moon)
    moon.rotation_degrees=Vector3(-51,-38,0)
    moon.light_color=Color("a1baff")
    moon.light_energy=.297
    moon.shadow_enabled=true
    moon.directional_shadow_max_distance=72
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
        light.distance_fade_begin=35
        light.distance_fade_length=10
        if l[5]=="fire": fires.append(light)
        add_child(light)

func indoors(p:Vector2,pad:float=0.0)->bool:
    for h in rooms:
        var q=(p-Vector2(h[0],h[1])).rotated(-h[2])
        if absf(q.x)<h[3]*.5+pad and q.y > -pad and q.y<h[4]+pad:return true
    return false

func snowfall():
    var snow=MultiMeshInstance3D.new()
    var mm=MultiMesh.new()
    mm.transform_format=MultiMesh.TRANSFORM_3D
    mm.use_custom_data=true
    mm.mesh=QuadMesh.new()
    var extent := bounds + Vector2(3,4)
    mm.instance_count=roundi(12.1*extent.x*extent.y)
    var mat=ShaderMaterial.new()
    mat.shader=preload("res://flurry.gdshader")
    snow.material_override=mat
    for i in mm.instance_count:
        var p=extent*Vector2(randf_range(-1,1),randf_range(-1,1))
        while indoors(p,.62) or p.distance_squared_to(gazebo)<3.35*3.35:
            p=extent*Vector2(randf_range(-1,1),randf_range(-1,1))
        mm.set_instance_transform(i,Transform3D(Basis.IDENTITY,Vector3(p.x,0,-p.y)))
        mm.set_instance_custom_data(i,Color(randf()*TAU,randf_range(.38,1.1),randf()*16,randf_range(.45,1.15)))
    snow.multimesh=mm
    snow.custom_aabb=AABB(Vector3(-extent.x,-1,-extent.y),Vector3(2*extent.x,19,2*extent.y)).grow(1)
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
        # The engine bay has an open leaf against each jamb.
        for door in doors:
            if door[2]<.94:continue
            var a=door[3]
            var local=(p-door[1]).rotated(-a)
            var jamb=door[5] if door[4] and local.x>0 else -door[5]
            var nearest=Vector2(jamb,clampf(local.y,0,1.66))
            var gap=local-nearest
            if gap.length()<RADIUS+.1:
                p+=(gap.normalized()*(RADIUS+.1)-gap).rotated(a)
        var radii=bounds-Vector2.ONE*RADIUS
        foot=(p/radii).limit_length()*radii

func swing(dt:float):
    for door in doors:
        var near=foot.distance_to(door[1])<2.92
        if near and door[2]==0 and bell:
            bell.pitch_scale=randf_range(.795,1.082)
            bell.play()
        door[2]=move_toward(door[2],1.0 if near else 0.0,dt*2.55)
        door[0].rotation.y=smoothstep(0,1,door[2])*1.57
        if door[4]:door[4].rotation.y=-door[0].rotation.y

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
            yaw=START_YAW
            pitch=.169
    if e is InputEventMouseButton and e.pressed:
        Input.mouse_mode=Input.MOUSE_MODE_CAPTURED
        paused_walk=false
        hint.hide()
    if e is InputEventMouseMotion and Input.mouse_mode==Input.MOUSE_MODE_CAPTURED:
        yaw-=e.relative.x*.0021
        pitch=clampf(pitch-e.relative.y*.0021,-1.43,1.43)

func key(k): return float(Input.is_physical_key_pressed(k))

func gazebo_height(p:Vector2)->float:
    var q=(p-gazebo).rotated(-data.gazebo.angle)
    # Project onto the three distinct face normals of the hexagon.
    var extent=maxf(absf(q.y),.8660254*absf(q.x)+.5*absf(q.y))
    if extent<=data.gazebo.edge:return data.gazebo.deck
    if absf(q.x)>1.11 or q.y>=0:return 0
    # Ease the camera up the three stone treads.
    return data.gazebo.deck*smoothstep(0,1,1+(q.y+data.gazebo.edge)/data.gazebo.run)

func update_view():
    var v=foot-bridge
    height=gazebo_height(foot)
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
    var offset := foot-path_end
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
    for door in doors:
        var axis=Vector2.UP.rotated(door[3])
        var center=door[1]+axis*.12
        foot=center+axis*3.1
        swing(1)
        for j in 75:
            move_player(-axis*.081)
            swing(1./60)
        var inside=indoors(foot) and foot.distance_to(center-axis*2.975)<.08 and door[2]>.95
        if door[0].name=="Door_Florist":
            var aisle=foot
            move_player(axis.orthogonal()*3.95)
            update_view()
            var reached=foot.distance_to(aisle+axis.orthogonal()*3.95)<.03 and height>.1
            move_player(-axis.orthogonal()*3.95)
            print("Greenhouse aisle and return ",reached," at ",foot)
            if not reached or foot.distance_to(aisle)>.03:failed=true
        if door[4] and door[4].rotation.y> -1.5:failed=true
        for j in 75:
            move_player(axis*.081)
            swing(1./60)
        swing(1)
        var ok=inside and not indoors(foot) and door[2]==0.0
        print(door[0].name, " enter, exit, close ",ok," at ",foot)
        if not ok:failed=true
        # The wall next to each entrance must still stop the player.
        foot=center+axis*1.8+axis.orthogonal()*(door[5]+.48)
        move_player(-axis*2.55)
        if indoors(foot):failed=true
    foot=bridge-Vector2(4.05,0)
    move_player(Vector2(4.05,0))
    update_view()
    if height<.73:failed=true
    move_player(Vector2(4.05,0))
    print("Across the bridge ",foot)
    if foot.x<bridge.x+4:failed=true
    var outward=Vector2.UP.rotated(data.gazebo.angle)
    var junction=gazebo-outward*(gazebo.x/outward.x)
    foot=junction
    move_player(gazebo-junction)
    update_view()
    var entered=foot.distance_to(gazebo)<.02 and absf(height-data.gazebo.deck)<.01
    for side in range(1,6):
        foot=gazebo
        move_player(outward.rotated(side*PI/3)*3.5)
        if foot.distance_to(gazebo)>data.gazebo.edge:failed=true
    foot=gazebo
    move_player(junction-gazebo)
    update_view()
    var returned=foot.distance_to(junction)<.02 and height==0
    print("Gazebo entry and return ",entered and returned)
    if not entered or not returned:failed=true
    foot=path_end
    move_player(Vector2(0,-22))
    print("Southern perimeter ",foot)
    if absf(foot.y+bounds.y-RADIUS)>.01: failed=true
    for i in 72:
        var v=Vector2.RIGHT.rotated(TAU*i/72)
        foot=v*(bounds-Vector2.ONE*(RADIUS+.01))
        move_player(v*2)
        if (foot/bounds).length()>1:failed=true
    print("Entrances, walls, bridge and mountain ring passed: ",not failed)
    get_tree().quit(1 if failed else 0)

func capture():
    var folder=OS.get_cmdline_user_args()[-1]
    var views=[
        ["arrival",eye.position,Vector3.ZERO],
        ["square",Vector3(-6.93,1.64,4.21),Vector3(1.4,3.44,-1.3)],
        ["postcard",Vector3(-5.3,7.55,20.2),Vector3(.37,6.04,-1.67)],
        ["bridge",Vector3(bridge.x-4.65,1.64,-bridge.y),Vector3(23,2.52,-.2)],
        ["aerial",Vector3(.01,48,16),Vector3.ZERO]]
    var pavilion=Vector3(gazebo.x,3.58,-gazebo.y)
    views.append(["gazebo",pavilion+Vector3(9.24,2.22,-.15),pavilion])
    views.append(["gazebo_inside",Vector3(gazebo.x,1.64+data.gazebo.deck,-gazebo.y),Vector3(0,3.33,0)])
    views.append(["south_road",Vector3(.42,1.64,13.85),Vector3(-3.42,2.54,23.06)])
    var station=data.houses[3]
    var front=Vector2(station[0],station[1])
    var approach=Vector2.UP.rotated(station[2])
    var outside=front+approach*9.98-approach.orthogonal()*9.18
    var facade=front-approach*1.2-approach.orthogonal()*1.25
    views.append(["firehouse",Vector3(outside.x,7.74,-outside.y),Vector3(facade.x,4.33,-facade.y)])
    var shop=data.doors[5]
    var entrance=Vector2(shop[1],shop[2])
    var out=Vector2.UP.rotated(shop[3])
    var left=out.orthogonal()
    var viewpoint=entrance+out*12.45+left*1.64
    var storefront=entrance-out*.3+left*.45
    views.append(["nursery",Vector3(viewpoint.x,7.67,-viewpoint.y),Vector3(storefront.x,5.07,-storefront.y)])
    var aisle_start=entrance-out*2.8
    var flowers=aisle_start+left*4.8+out*.92
    views.append(["greenhouse",Vector3(aisle_start.x,1.73,-aisle_start.y),Vector3(flowers.x,1.89,-flowers.y)])
    for door in doors:
        if door[4] or door[0].name=="Door_Firehouse":
            var point=door[1]+approach*2.5
            views.append([door[0].name,Vector3(point.x,1.64,-point.y),Vector3(door[1].x,1.62,-door[1].y)])
    for i in [0,1,2,5,6]:
        var h=data.houses[i]
        var x=Vector2(h[0],h[1])
        var axis=Vector2.UP.rotated(h[2])
        if i==5:x=entrance+axis*.12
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
    puffs.custom_aabb=AABB(Vector3(-bounds.x,6,-bounds.y),Vector3(2*bounds.x,14,2*bounds.y))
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
