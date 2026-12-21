"""Render the ceramic models in isolation, without changing the saved world.
Run with Blender --background Carolton.blend --python model/portraits.py
"""
import bpy
import json
from mathutils import Vector, Matrix
from math import pi
from pathlib import Path
import sys

root=Path(__file__).resolve().parents[1]
out=root/'previews'/'buildings'
out.mkdir(parents=True,exist_ok=True)
scene=bpy.context.scene
data=json.loads((root/'game/layout.json').read_text())
camera=scene.camera
camera.data.lens=63
scene.render.resolution_x=960
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
scene.render.film_transparent=False
if hasattr(scene,'eevee') and hasattr(scene.eevee,'taa_render_samples'):
    scene.eevee.taa_render_samples=24
# Each portrait uses the original collection and front lanterns, on a temporary
# gilt-edged oval snow base. Keep the village's moon and a navy studio sky.
buildings=[x[0].removeprefix('Door_') for x in data['doors']]
for ob in list(scene.objects):
    ob.hide_render=ob!=camera and ob.name!='Moon'
world=bpy.data.worlds.new('Blue velvet')
scene.world=world
world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
bg.inputs[0].default_value=(.023,.043,.106,1)
bg.inputs[1].default_value=.76
scene.view_settings.exposure=.19

def studio_light(name,energy,color,sz):
    lamp=bpy.data.lights.new(name,'AREA')
    lamp.energy=energy
    lamp.color=color
    lamp.size=sz
    obj=bpy.data.objects.new(name,lamp)
    scene.collection.objects.link(obj)
    return obj

fill=studio_light('Softbox',1850,(1,.731,.51),8)
rim=studio_light('Rim',2630,(.394,.655,1),7)
sky=studio_light('Skylight',1380,(.853,.865,1),7)
def aim(o,p,q):
    o.location=p
    o.rotation_euler=(q-p).to_track_quat('-Z','Y').to_euler()

def pedestal(x,y,z,r,h,m):
    bpy.ops.mesh.primitive_cylinder_add(vertices=112,radius=1,depth=h,location=(0,0,0))
    ob=bpy.context.object
    for pt in ob.data.vertices:
        pt.co.x*=r
        pt.co.y*=r*.919
    ob.data.materials.append(bpy.data.materials[m])
    mod=ob.modifiers.new('China rim','BEVEL')
    mod.width=h*.391
    mod.segments=4
    ob.matrix_world=frame@Matrix.Translation((x,y,z))
    return ob

def lamp_in_frame(ob):
    p=frame.inverted()@ob.location
    return -3.4<p.y<d+.8 and abs(p.x)<w*.64

studies=[
    ('School',.128,6.051,1.19,6.834),
    ('Chapel',-.064,6.891,1.474,7.918),
    ('Inn',.137,5.978,1.925,6.926),
    ('BrewHouse',.19,6.33,1.818,6.859),
    ('Firehouse',.749,6.153,2.082,7.518),
    ('Florist',-.119,6.013,1.031,8.027),
    ('Theater',.088,5.911,1.984,6.793),
    ('Gazebo',-.338,4.495,0,4.68)]
selected=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for key,a,focus,center,radius in studies:
    if selected and key not in selected:continue
    if key=='Gazebo':
        gazebo=data['gazebo']
        x,y=gazebo['center']
        heading,w,d=gazebo['angle'],5.7,2.7
    else:
        x,y,heading,w,d=data['houses'][buildings.index(key)]
    if key=='Florist':
        _,x,y,heading=data['doors'][buildings.index(key)]
        w=12.6
    frame=Matrix.Translation((x,y,0))@Matrix.Rotation(heading,4,'Z')
    def point(x,y,z):return frame@Vector((x,y,z))
    objs=[ob for ob in bpy.data.collections[key].objects if ob.name!='Gazebo • garden walk']
    for obj in objs:obj.hide_render=False
    for obj in bpy.data.collections['Blue hour'].objects:
        if obj.type=='LIGHT' and obj.data.type=='POINT':
            obj.hide_render=not lamp_in_frame(obj)
    offset={'Firehouse':.91,'Florist':-.45}.get(key,0)
    feet=[pedestal(offset,center,z,radius+inset,h,m) for z,inset,h,m in [
        (-.493,-.136,.211,'leaf'),(-.371,0,.109,'gold'),(-.19,.072,.404,'snow')]]
    aim(fill,point(-7,-9,13),point(0,0,4))
    aim(rim,point(7,8,12),point(0,1,6))
    aim(sky,point(2,-4,19),point(0,1,6))
    target=point(offset,center,focus-.845)
    direction=Matrix.Rotation(heading+a,3,'Z')@Vector((0,-1,.419 if key in ('Firehouse','Florist') else .269))
    distance={'Chapel':20.7,'School':18.1,'Firehouse':18.9,'Florist':20.1,'Gazebo':12.77}.get(key,16.95)*camera.data.lens/36
    aim(camera,target+direction.normalized()*distance,target)
    scene.render.filepath=str(out/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    for obj in objs:obj.hide_render=True
    for obj in feet:bpy.data.objects.remove(obj,do_unlink=True)
