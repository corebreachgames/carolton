# Run in a window with --disable-vsync --script /absolute/path/to/tests/render_walk.gd
extends SceneTree

func _initialize():
    measure.call_deferred()

func measure():
    var scene=load("res://square.tscn").instantiate()
    root.add_child(scene)
    scene.preview=true
    scene.hint.hide()
    var world=scene.find_children("*","WorldEnvironment",true,false)[0]
    var materials={}
    for obj in scene.find_children("*","MeshInstance3D",true,false):
        for i in obj.mesh.get_surface_count():
            var m=obj.get_active_material(i)
            if materials.has(m):continue
            if not m.normal_enabled or not m.normal_texture or not m.roughness_texture:
                push_error("Missing surface maps on "+m.resource_name)
                quit(1)
                return
            materials[m]=true
    print("Mapped materials ",materials.size())
    if not root.use_taa or not world.compositor or not materials.size():
        push_error("Run with the Forward+ renderer and a display")
        quit(1)
        return
    var timings=[]
    var calls=[]
    var triangles=[]
    # A repeatable pan and walk from the road toward the square.
    for i in range(-120,240):
        var t=maxf(i,0)/240.0
        scene.foot=Vector2(-1.82,-16.4+11.2*t)
        scene.yaw=-.11+.83*sin(t*TAU)
        scene.update_view()
        var start=Time.get_ticks_usec()
        await RenderingServer.frame_post_draw
        if i>=0:
            timings.append((Time.get_ticks_usec()-start)/1000.0)
            calls.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_DRAW_CALLS_IN_FRAME))
            triangles.append(root.get_render_info(Viewport.RENDER_INFO_TYPE_VISIBLE,Viewport.RENDER_INFO_PRIMITIVES_IN_FRAME))
    for a in [timings,calls,triangles]:a.sort()
    if not world.compositor.compositor_effects[0].pipeline.is_valid():
        push_error("Motion pass did not initialize")
        quit(1)
        return
    print("Window ",root.size," scale ",root.scaling_3d_scale," TAA ",root.use_taa)
    print("Median/p95 frame ms ",timings[120]," / ",timings[228]," median calls ",calls[120]," primitives ",triangles[120])
    await scene.quit_village()
