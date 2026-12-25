extends CompositorEffect

# Keep the scene copy in the renderer's own per-viewport buffer cache. It is
# resized with the target and is never read back to the CPU.
const SOURCE = preload("res://shutter.glsl")
var rd: RenderingDevice
var shader: RID
var pipeline: RID
var linear: RID
var nearest: RID

func _init():
    effect_callback_type = EFFECT_CALLBACK_TYPE_POST_TRANSPARENT
    access_resolved_color = true
    access_resolved_depth = true
    needs_motion_vectors = true
    RenderingServer.call_on_render_thread(_prepare)

func _prepare():
    rd = RenderingServer.get_rendering_device()
    if not rd: return
    shader = rd.shader_create_from_spirv(SOURCE.get_spirv())
    if not shader.is_valid(): return
    pipeline = rd.compute_pipeline_create(shader)
    var state = RDSamplerState.new()
    nearest = rd.sampler_create(state)
    state.mag_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
    state.min_filter = RenderingDevice.SAMPLER_FILTER_LINEAR
    linear = rd.sampler_create(state)

func _notification(what):
    if what == NOTIFICATION_PREDELETE and rd:
        # The pipeline and cached uniform sets depend on the shader RID.
        for resource in [shader, linear, nearest]:
            if resource.is_valid(): rd.free_rid(resource)

func _binding(slot: int, texture: RID, sampler := RID()) -> RDUniform:
    var u = RDUniform.new()
    u.binding = slot
    u.uniform_type = RenderingDevice.UNIFORM_TYPE_IMAGE
    if sampler.is_valid():
        u.uniform_type = RenderingDevice.UNIFORM_TYPE_SAMPLER_WITH_TEXTURE
        u.add_id(sampler)
    u.add_id(texture)
    return u

func _render_callback(_type, data):
    if not pipeline.is_valid(): return
    var buffers: RenderSceneBuffersRD = data.get_render_scene_buffers()
    if not buffers: return
    var size = buffers.get_internal_size()
    if size.x <= 0 or size.y <= 0: return
    if not buffers.has_texture(&"shutter", &"source"):
        buffers.create_texture(&"shutter", &"source", RenderingDevice.DATA_FORMAT_R16G16B16A16_SFLOAT,
            RenderingDevice.TEXTURE_USAGE_SAMPLING_BIT | RenderingDevice.TEXTURE_USAGE_STORAGE_BIT,
            RenderingDevice.TEXTURE_SAMPLES_1, size, 1, 1, true, false)
    var source = buffers.get_texture(&"shutter", &"source")
    for view in buffers.get_view_count():
        var color = buffers.get_color_layer(view)
        var velocity = buffers.get_velocity_layer(view)
        if not velocity.is_valid(): continue
        # The resolved Metal attachment cannot be used as a transfer source.
        # Ping-pong through a storage image so nearby taps never race a write.
        for phase in [0, 1]:
            var uniforms = [_binding(0,color if phase == 0 else source,linear),
                            _binding(1,velocity,nearest),
                            _binding(2,buffers.get_depth_layer(view),nearest),
                            _binding(3,source if phase == 0 else color)]
            var bindings = UniformSetCacheRD.get_cache(shader, 0, uniforms)
            var list = rd.compute_list_begin()
            rd.compute_list_bind_compute_pipeline(list, pipeline)
            rd.compute_list_bind_uniform_set(list, bindings, 0)
            rd.compute_list_set_push_constant(list, PackedInt32Array([phase]).to_byte_array(), 4)
            rd.compute_list_dispatch(list, ceili(size.x/8.0), ceili(size.y/8.0), 1)
            rd.compute_list_end()
