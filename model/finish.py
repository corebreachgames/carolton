"""Build seamless, metre-scaled finishes and a linear twilight panorama in Blender."""
from pathlib import Path
import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def noise(rng, shape, x, y=None):
    """Periodic Gaussian fields. Frequency is measured in cycles per tile."""
    h, w = shape
    fx = np.fft.rfftfreq(w) * w / x
    fy = np.fft.fftfreq(h) * h / (y or x)
    band = np.exp(-.5 * (fx[None, :]**2 + fy[:, None]**2))
    field = np.fft.irfft2(np.fft.rfft2(rng.standard_normal(shape)) * band)
    return ((field-field.mean())/field.std()).astype('f')


def image(name, pixels, hdr=False):
    h, w, _ = pixels.shape
    im = bpy.data.images.new(name, width=w, height=h, alpha=False, float_buffer=hdr)
    im.colorspace_settings.name = 'Non-Color' if not hdr else 'Linear Rec.709'
    rgba = np.ones((h, w, 4), dtype='f')
    rgba[:, :, :3] = pixels
    im.pixels.foreach_set(rgba.ravel())
    im.update()
    im.file_format = 'OPEN_EXR' if hdr else 'PNG'
    if hdr:
        im.filepath_raw = str(ROOT/'game'/'blue_hour.exr')
        settings=bpy.context.scene.render.image_settings
        settings.file_format='OPEN_EXR'
        settings.color_mode='RGB'
        settings.color_depth='16'
        settings.exr_codec='ZIP'
        im.save_render(im.filepath_raw)
        settings.file_format='PNG'
        settings.color_depth='8'
        im=bpy.data.images.load(im.filepath_raw)
    im.pack()
    return im


def panorama():
    # Equirectangular, south pole first. The lower hemisphere is bounce from snow.
    rng = np.random.default_rng(236)
    h, w = 1024, 2048
    y, x = np.indices((h, w), dtype='f')
    a = 2*np.pi*(x+.5)/w
    b = np.pi*((y+.5)/h-.5)
    z = np.sin(b)
    def fade(t):
        t = np.clip(t, 0, 1)
        return t*t*(3-2*t)
    def mix(lo, hi, t):
        return np.array(lo, dtype='f') + (np.array(hi,dtype='f')-lo)*t[:,:,None]
    dusk = .5+.5*np.cos(a-4.7)
    sky = mix([.49,.124,.15], [.93,.281,.16], dusk)
    sky = mix(sky, [.094,.067,.197], fade((z-.03)/.31))
    sky = mix(sky, [.013,.029,.101], fade((z-.24)/.26))
    sky = mix(sky, [.002,.006,.034], fade((z-.42)/.52))
    sky = mix([.092,.113,.211], sky, fade((z+.11)/.21))
    # Wisps of high cloud lit from below, a clear zenith and an icy lunar halo.
    cloud = sum(noise(rng,(h,w),6*2**k,13*2**k)*.54**k for k in range(5))
    bands = fade((cloud+.22)*.52)*fade(z/.24)*(1-fade((z-.22)/.49))
    sky += bands[:,:,None]*np.array([.121,.048,.055])
    stars = rng.random((h,w)) > .9972
    sky += (stars*rng.uniform(.15,2.7,(h,w))*np.cos(b)*fade((z-.23)/.25)*(1-bands))[:,:,None]*[.74,.87,1.]
    # Godot panorama longitude starts on +Z. Match the directional light to the disc.
    moon = np.arctan2(.505,-1.)
    altitude = np.arctan2(.589, np.hypot(1.,.505))
    dot = np.cos(b)*np.cos(altitude)*np.cos(a-moon)+z*np.sin(altitude)
    d = np.arccos(np.clip(dot,-1,1))
    halo = .107*np.exp(-7*d)+1.44*np.exp(-32*d)+.05*np.exp(-((d-.158)/.034)**2)
    sky += halo[:,:,None]*[.87,.91,1.]
    disc = (1-fade((d-.040)/.003))*(6.8+.48*cloud)
    sky += disc[:,:,None]*[1.,.878,.684]
    return image('Carolton • Blue hour', sky, True)


# Finish name, tile width in metres, mean roughness, standard deviation,
# RMS surface slope per axis and metal fraction.
FINISHES = {
    'Powder': ('snow frost haze', 3.7, .78, .075, .127, 0),
    'Granite': ('rock stone mortar paver pale path cliff ridge glacier blueice', 1.52, .63, .115, .181, 0),
    'Timber': ('oak cider wood beam walnut umber chestnut cocoa clapboard', 1.76, .48, .10, .099, 0),
    'Fired clay': ('brick terracotta clay russet shingle roof slate', .83, .54, .105, .123, 0),
    'Needles': ('fir spruce pine juniper leaf sage bottle', .64, .56, .103, .137, 0),
    'Metal': ('gold gilt brass pewter copper iron', .61, .265, .078, .032, .9),
    'Glass': ('nursery glass|window|pane|lamp|wick|fire|red|cyan|lilac|green|type|coalglow|amber|apricot|green_glass|garnet|cobalt', 1.25, .17, .044, .018, 0),
    'Ice': ('ice', 2.76, .152, .069, .046, 0),
    'Fabric': ('wool wine cranberry canopy pages', .52, .71, .066, .103, 0),
    'Glaze': ('', .88, .315, .078, .044, 0),
}


def maps(index, name, rough, variation, slope):
    rng = np.random.default_rng(1225+index)
    size = 512 if name in ('Powder','Granite','Timber','Ice') else 256
    def n(x, y=None):
        return noise(rng, (size,size), x, y)
    # Integrate slopes across several frequency bands to retain form in mip levels.
    low, mid, fine = n(3), n(17), n(size/5)
    field = low*.57 + mid*.34 + fine*.23
    height = low*4 + mid + fine*.19
    u,v = np.indices((size,size), dtype='f')/size
    if name=='Powder':
        height = 10*n(3,5) + 2.35*n(9,14) + mid*.65 + fine*.18 + .16*n(191)
        field = .43*low + .24*mid + .53*fine
    elif name=='Granite':
        height += .47*n(36)+.27*n(67) - .65*np.maximum(-mid-1.,0)
        field = .52*low+.55*mid+.32*fine
    elif name=='Timber':
        grain = np.sin(2*np.pi*(u*28+.63*n(2,7)+.19*n(5,23)))
        height = n(3,27)+grain*.37+.23*n(9,96)
        field = .29*low+height*.67
    elif name=='Fired clay':
        height += np.minimum(fine+.98,0)*.64
    elif name=='Needles':
        height = n(28,5)+n(56,11)*.46
    elif name in ('Metal','Ice'):
        scuffs = np.maximum(n(6,79)-1.53,0)
        height = 3*low+.18*mid+.16*scuffs
        field += .61*scuffs
    elif name=='Fabric':
        height = np.sin(u*96*np.pi)*np.cos(v*96*np.pi)+2*low
    gradient = np.stack([np.roll(height,1,i)-np.roll(height,-1,i) for i in (1,0)],axis=2)
    gradient *= slope/gradient.std()
    normal = np.dstack((gradient,np.ones_like(low)))
    normal /= np.linalg.norm(normal,axis=2,keepdims=True)
    r = np.clip(rough+variation*field/field.std(),.085,.98)
    return (image(name+' normal',normal*.5+.5), image(name+' roughness',np.dstack((r,r,r))))


def project(mesh, widths):
    # Unwrap each polygon on its dominant plane, in object space so doors carry the grain.
    def read(items, attr, dims, dtype):
        out = np.empty(len(items)*dims,dtype=dtype)
        items.foreach_get(attr,out)
        return out.reshape(-1,dims) if dims>1 else out
    faces = mesh.polygons
    normal = read(faces,'normal',3,'f')
    axis = np.abs(normal).argmax(axis=1)
    # Vertical walls keep V upright, horizontal faces follow the ground.
    a = np.where(axis==0,1,0)
    b = np.where(axis==2,1,2)
    scale = 1/np.array([widths[m.name] for m in mesh.materials])[read(faces,'material_index',1,'i')]
    flip = np.where((normal[np.arange(len(axis)),axis]<0) ^ (axis==1), -1, 1)
    face = np.repeat(np.arange(len(axis)),read(faces,'loop_total',1,'i'))
    vertex = read(mesh.loops,'vertex_index',1,'i')
    p = read(mesh.vertices,'co',3,'f')
    uv = np.empty((len(vertex),2),dtype='f')
    uv[:,0] = p[vertex,a[face]]*(flip*scale)[face]
    uv[:,1] = p[vertex,b[face]]*scale[face]
    mesh.uv_layers.new(name='Surface',do_init=False).data.foreach_set('uv',uv.ravel())


def apply(scene, materials):
    widths = {}
    for index,(name,(names,tile,r,var,slope,metal)) in enumerate(FINISHES.items()):
        surfaces = names.split('|') if '|' in names else names.split()
        if name=='Glaze':
            surfaces = materials.keys()-widths.keys()
        normal, roughness = maps(index,name,r,var,slope)
        for key in surfaces:
            widths[key] = tile*8 if key in ('cliff','ridge','glacier','haze','frost') else tile
            tree = materials[key].node_tree
            bs = next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
            bs.inputs['Metallic'].default_value=metal
            relief=tree.nodes.new('ShaderNodeTexImage')
            relief.image=normal
            relief.location=(-960,-320)
            bump=tree.nodes.new('ShaderNodeNormalMap')
            bump.location=(-573,-305)
            tree.links.new(relief.outputs[0],bump.inputs['Color'])
            tree.links.new(bump.outputs[0],bs.inputs['Normal'])
            finish=tree.nodes.new('ShaderNodeTexImage')
            finish.image=roughness
            finish.location=(-960,45)
            channels=tree.nodes.new('ShaderNodeSeparateColor')
            channels.location=(-573,45)
            tree.links.new(finish.outputs[0],channels.inputs[0])
            tree.links.new(channels.outputs[1],bs.inputs['Roughness'])
    for obj in scene.objects:
        if obj.type=='MESH':
            project(obj.data,widths)


def ground_occlusion(scene):
    """Bake short-range hemisphere visibility on the snow, independent of the camera."""
    from mathutils.bvhtree import BVHTree
    ground = scene.objects['Snowfield']
    vertices, triangles = [], []
    for obj in scene.objects:
        if obj.type!='MESH' or obj==ground or obj.name.startswith(('Door_', 'Engine_', 'Carolton Pass')):
            continue
        # Include only static faces close enough to occlude the ground.
        mesh = obj.data
        points = np.empty(len(mesh.vertices)*3,dtype='f')
        mesh.vertices.foreach_get('co',points)
        points = points.reshape(-1,3)
        if points[:,2].min()>1.6: continue
        points = points @ np.array(obj.matrix_world.to_3x3()).T + np.array(obj.matrix_world.translation)
        faces = np.empty(len(mesh.loop_triangles)*3,dtype='i')
        mesh.loop_triangles.foreach_get('vertices',faces)
        faces = faces.reshape(-1,3)
        faces = faces[points[faces,2].min(axis=1)<1.6]
        triangles.extend((faces+len(vertices)).tolist())
        vertices.extend(points.tolist())
    tree = BVHTree.FromPolygons(vertices,triangles,all_triangles=True)
    side = 1024
    span = np.array(ground.dimensions[:2])
    z = max(v.co.z for v in ground.data.vertices)+.003
    xs, ys = np.outer(span, (np.arange(side)+.5)/side-.5)
    # Stratify a cosine-weighted hemisphere, with a short distance fade.
    directions = []
    for i in range(16):
        r = np.sqrt((i+.5)/16)
        directions.append((r*np.cos(i*2.4),r*np.sin(i*2.4),np.sqrt(1-r*r)))
    ao = np.ones((side,side),dtype='f')
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            origin=(x,y,z)
            if tree.find_nearest(origin,1.6)[0] is None: continue
            hits=(tree.ray_cast(origin,d,1.6)[3] for d in directions)
            ao[j,i] -= sum((1-t/1.6)**2 for t in hits if t is not None)/16
    for axis in (0,1):
        ao = (2*ao+np.roll(ao,1,axis)+np.roll(ao,-1,axis))*.25
    uv = ground.data.uv_layers.new(name='Footprint',do_init=False)
    for loop in ground.data.loops:
        uv.data[loop.index].uv = np.array(ground.data.vertices[loop.vertex_index].co[:2])/span+.5
    ground.data.uv_layers.active_index=0
    surface = ground.data.materials[0].copy()
    surface.name='Windblown snow'
    ground.data.materials[0]=surface
    tree=surface.node_tree
    uv_node=tree.nodes.new('ShaderNodeUVMap')
    uv_node.uv_map=uv.name
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=image('Snow contact',np.repeat(ao[:,:,None],3,axis=2))
    output=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree')
    output.interface.new_socket(name='Occlusion',in_out='INPUT',socket_type='NodeSocketFloat')
    node=tree.nodes.new('ShaderNodeGroup')
    node.node_tree=output
    uv_node.location=(-1290,430)
    tex.location=(-960,430)
    node.location=(-573,430)
    tree.links.new(uv_node.outputs[0],tex.inputs[0])
    tree.links.new(tex.outputs[0],node.inputs[0])
