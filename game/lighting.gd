extends WorldEnvironment

# Reserve layer 2 for fixtures. A light inside an opaque lantern would otherwise
# cast the lantern's own shadow over its entire pool of light.
const FIXTURES = 2
const WEATHER = 4
const SHUTTER = preload("res://shutter.gd")

func configure(model: Node3D, rooms: Array):
    var env = Environment.new()
    environment = env
    env.background_mode = Environment.BG_SKY
    env.sky = Sky.new()
    env.sky.process_mode = Sky.PROCESS_MODE_QUALITY
    var sky_material = ShaderMaterial.new()
    sky_material.shader = preload("res://twilight.gdshader")
    sky_material.set_shader_parameter("blue_hour",preload("res://blue_hour.exr"))
    env.sky.sky_material = sky_material
    env.ambient_light_source = Environment.AMBIENT_SOURCE_SKY
    env.ambient_light_sky_contribution = 1.0
    env.ambient_light_energy = .51
    env.reflected_light_source = Environment.REFLECTION_SOURCE_SKY
    env.tonemap_mode = Environment.TONE_MAPPER_AGX
    env.tonemap_exposure = .61
    env.tonemap_agx_contrast = 1.32
    env.adjustment_enabled = true
    env.adjustment_saturation = 1.15
    env.glow_enabled = true
    env.glow_normalized = true
    env.glow_intensity = .48
    env.glow_strength = .96
    env.glow_bloom = .009
    env.glow_hdr_threshold = 1.32
    env.glow_hdr_luminance_cap = 8.0
    env.glow_blend_mode = Environment.GLOW_BLEND_MODE_ADDITIVE
    env.fog_enabled = true
    env.fog_light_color = Color("5d72cd")
    env.fog_light_energy = .25
    env.fog_density = .0078
    env.fog_aerial_perspective = .08
    env.fog_sky_affect = .05
    var moon = DirectionalLight3D.new()
    moon.position = Vector3(.505,.589,-1.)
    add_child(moon)
    moon.look_at(Vector3.ZERO)
    moon.light_color = Color("b7ceff")
    moon.light_energy = .37
    moon.shadow_enabled = true
    moon.shadow_blur = 1.9
    moon.shadow_bias = .035
    moon.shadow_normal_bias = .76
    moon.directional_shadow_blend_splits = true
    moon.directional_shadow_max_distance = 56
    moon.directional_shadow_fade_start = .78
    if RenderingServer.get_current_rendering_method() != "forward_plus" or not RenderingServer.get_rendering_device(): return
    for part in model.find_children("*","MeshInstance3D",true,false):
        if part.name == "Twin gas lanterns": part.layers = FIXTURES
        if part.name.begins_with("Carolton Pass") or part.name == "Snowfield":
            part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
    env.ssao_enabled = true
    env.ssao_radius = 1.13
    env.ssao_intensity = 4.45
    env.ssao_power = 1.76
    env.ssao_detail = .76
    env.ssao_light_affect = .87
    env.ssil_enabled = true
    env.ssil_radius = 2.45
    env.ssil_intensity = .68
    env.ssr_enabled = true
    env.ssr_max_steps = 40
    env.ssr_depth_tolerance = .16
    env.volumetric_fog_enabled = true
    env.volumetric_fog_length = 39
    env.volumetric_fog_density = .004
    env.volumetric_fog_albedo = Color("cbd6ff")
    env.volumetric_fog_anisotropy = .38
    env.volumetric_fog_ambient_inject = .35
    env.volumetric_fog_sky_affect = .08
    env.volumetric_fog_temporal_reprojection_amount = .86
    # Box projection keeps reflected windows in place inside the buildings.
    # Outside, blend into the sky away from the market and the frozen pond.
    for room in rooms:
        var center = Vector2(room[0],room[1]) + Vector2(0,room[4]*.5).rotated(room[2])
        _probe(Vector3(center.x,2,-center.y), Vector3(room[3],4.25,room[4]), room[2], true)
    _probe(Vector3(0,3,5),Vector3(36,13,37),0,false)
    _probe(Vector3(11.8,2.3,.86),Vector3(13,8,14),0,false)
    compositor = Compositor.new()
    compositor.compositor_effects = [SHUTTER.new()]
    get_viewport().size_changed.connect(_resolution)
    _resolution()

func _resolution():
    # Limit the cost of Retina fullscreen. Keep the interface native.
    var vp = get_viewport()
    var pixels = get_window().size
    if pixels.x <= 0 or pixels.y <= 0: return
    vp.scaling_3d_scale = clampf(sqrt(1600.0*900.0/(pixels.x*pixels.y)), .375, 1.)

func _probe(point: Vector3, extent: Vector3, angle: float, inside: bool):
    var probe = ReflectionProbe.new()
    # Exclude moving flakes and smoke from the cached cubemap.
    probe.cull_mask &= ~WEATHER
    probe.position = point
    probe.rotation.y = angle
    probe.size = extent
    probe.blend_distance = .54 if inside else 3.2
    probe.box_projection = inside
    probe.interior = inside
    probe.max_distance = 11 if inside else 52
    probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
    probe.update_mode = ReflectionProbe.UPDATE_ONCE
    probe.mesh_lod_threshold = 3.
    probe.intensity = .87
    add_child(probe)
