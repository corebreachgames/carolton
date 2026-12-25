@tool
extends EditorScenePostImport

# Embedded glTF images arrive without a mip chain. Build one per shared map
# once on import, including the renormalized small levels for normal maps.
func _post_import(scene):
    var filtered = {}
    var visited = {}
    for instance in scene.find_children("*", "MeshInstance3D", true, false):
        for i in instance.mesh.get_surface_count():
            var surface = instance.get_active_material(i)
            if not surface is StandardMaterial3D or visited.has(surface): continue
            visited[surface] = true
            if surface.ao_enabled: surface.ao_light_affect = .9
            surface.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
            for slot in [&"normal_texture", &"roughness_texture", &"ao_texture"]:
                var texture = surface.get(slot)
                if not texture: continue
                if not filtered.has(texture):
                    var pixels = texture.get_image()
                    pixels.generate_mipmaps(slot == &"normal_texture")
                    var mip = ImageTexture.create_from_image(pixels)
                    mip.resource_name = texture.resource_name
                    filtered[texture] = mip
                surface.set(slot, filtered[texture])
    return scene
