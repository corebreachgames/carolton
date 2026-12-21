"""Build Bellweather, from the south looking north. One unit is one metre."""
import bpy, math, random, json, os
from math import pi, sin, cos, sqrt, atan2, tau
from mathutils import Vector, Matrix
from pathlib import Path
from contextlib import contextmanager

root=Path(__file__).resolve().parents[1]
random.seed(1225)
rand=random.uniform
pick=random.choice
scene=bpy.context.scene
scene.name='Bellweather • Christmas Eve'
# Run from factory defaults in a separate background process.
for obj in list(scene.objects): bpy.data.objects.remove(obj,do_unlink=True)
scene.render.resolution_x=1920
scene.render.resolution_y=1080
scene.render.resolution_percentage=100
M={}
def mat(name,color,power=0,metal=0,rough=.46):
    m=bpy.data.materials.new(name)
    rgb=tuple((int(color[i:i+2],16)/255)**2.2 for i in (0,2,4))+(1,)
    m.diffuse_color=rgb
    m.use_nodes=True
    bs=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    for k,v in [('Base Color',rgb),('Metallic',metal),('Roughness',rough),('Emission Color',rgb),('Emission Strength',power)]:
        bs.inputs[k].default_value=v
    M[name]=m
for name,c in dict(snow='eff8ff',blueice='c2d8f3',fir='12463f',spruce='206054',pine='327458',juniper='142f38',
  iron='222437',coal='1c1b2b',oak='985034',cider='cc8046',wood='633129',beam='462329',walnut='361e24',
  cream='ffdfac',ivory='fff2d4',honey='f2b666',butter='ffd783',brass='d89339',brick='ad4639',wine='852339',
  cherry='d02636',cranberry='a4112b',slate='3b4461',ink='233349',roof='206061',teal='126064',mint='76aaa1',
  stone='807583',rock='534c5b',mortar='9b9094',paver='aeb3c8',pale='c1c4d7',path='979db6',blush='e68982',
  pages='efd1a2',wool='c74954',umber='784238',plum='6e3955',cocoa='4d2928',leather='8b4829',copper='b45537',
  glacier='9bb1d0',cliff='637397',ridge='455376',haze='909bc3',frost='d9e9ff',pink='e887a2',sage='96ba72').items():
    mat(name,c)
mat('gold','ffc252',.16,.45,.28)
mat('ice','70bace',.09,.22,.18)
mat('ruby','d8132b',.1,.18,.21)
for name,c,w in [('window','ffb74e',3.1),('pane','ffdb84',3.3),('lamp','ffcf75',7),('wick','ffe5ad',11),('fire','ff7014',5),('red','ff263a',4),('cyan','33d9ff',3),('lilac','9961ff',3),('green','59ff92',3),('type','ffda86',1.15),('coalglow','fa4c16',1.6)]:
    mat(name,c,w)

meta=dict(lights=[],boxes=[],doors=[],houses=[],smoke=[],radius=[31,24],flames=[])
T=Matrix.Identity(4)
@contextmanager
def at(x=0,y=0,z=0,a=0):
    global T
    old=T
    T=T@Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')
    yield
    T=old
def pos(x,y,z): return tuple(T@Vector((x,y,z)))
def angle(): return atan2(T[1][0],T[0][0])
def solid(x,y,w,d):
    meta['boxes'].append([*pos(x,y,0)[:2],w,d,angle()])
def glow(x,y,z,energy,radius,kind='lantern'):
    meta['lights'].append([*pos(x,y,z),energy,radius,kind])
def collection(name):
    global group
    group=bpy.data.collections.new(name)
    scene.collection.children.link(group)
V=[]; F=[]; C=[]; S=[]
def push(verts,faces,m,smooth=False):
    i=len(V)
    V.extend(T@Vector(p) for p in verts)
    for f in faces:
        F.append(tuple(i+k for k in f)); C.append(m); S.append(smooth)
def flush(name,bevel=0,pivot=(0,0,0)):
    if not V:return
    mesh=bpy.data.meshes.new(name)
    center=Vector(pivot)
    mesh.from_pydata([p-center for p in V],[],F)
    slots={m:i for i,m in enumerate(dict.fromkeys(C))}
    for m in slots: mesh.materials.append(M[m])
    mesh.polygons.foreach_set('material_index',[slots[c] for c in C])
    mesh.polygons.foreach_set('use_smooth',S)
    mesh.update()
    o=bpy.data.objects.new(name,mesh)
    o.location=center
    group.objects.link(o)
    if bevel:
        b=o.modifiers.new('Glazed edges','BEVEL')
        b.width=bevel
        b.segments=2
        b.harden_normals=True
        b.use_clamp_overlap=False
        b.angle_limit=.76
    V.clear();F.clear();C.clear();S.clear()
    return o
cube_faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
corners=[(-1,-1),(1,-1),(1,1),(-1,1)]
def box(x,y,z,w,d,h,m,ry=0,rx=0,rz=0):
    R=Matrix.Rotation(rz,3,'Z')@Matrix.Rotation(ry,3,'Y')@Matrix.Rotation(rx,3,'X')
    p=Vector((x,y,z))
    push([p+R@Vector((i*w*.5,j*d*.5,k*h*.5)) for k in [-1,1] for i,j in corners],cube_faces,m)
def beam(p,q,w,m,d=None):
    v=Vector(q)-Vector(p)
    r=v.to_track_quat('Z','Y').to_matrix()
    push([Vector(p)+r@Vector((i*w/2,j*(d or w)/2,k*v.length)) for k in [0,1] for i,j in corners],cube_faces,m)
def tube(p,q,r,m,n=10,r2=None):
    v=Vector(q)-Vector(p)
    R=v.to_track_quat('Z','Y').to_matrix()
    push([Vector(p)+R@Vector((s*cos(i*tau/n),s*sin(i*tau/n),h)) for h,s in [(0,r),(v.length,r if r2 is None else r2)] for i in range(n)],
        [tuple(reversed(range(n))),tuple(range(n,n*2))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],m)
def cyl(x,y,z,r,h,m,n=12,top=None):
    tube((x,y,z-h/2),(x,y,z+h/2),r,m,n,top)
def ball(x,y,z,r,m,d=None,h=None,n=10,l=6,ry=0):
    R=Matrix.Rotation(ry,3,'Y')
    v=[Vector((x,y,z))+R@Vector((r*cos(i*tau/n)*sin(j*pi/l),(d or r)*sin(i*tau/n)*sin(j*pi/l),(h or r)*cos(j*pi/l))) for j in range(1,l) for i in range(n)]
    last=len(v)-n
    v.extend([(x,y,z+(h or r)),(x,y,z-(h or r))] if not ry else [Vector((x,y,z))+R@Vector((0,0,k*(h or r))) for k in [1,-1]])
    f=[]
    for i in range(n):
        k=(i+1)%n
        f.extend([(len(v)-2,i,k),(len(v)-1,k+last,i+last)])
        for j in range(0,last,n):f.append((i+j,i+j+n,k+j+n,k+j))
    push(v,f,m,True)
def chain(points,r,m,n=6):
    for p,q in zip(points,points[1:]): tube(p,q,r,m,n)
def arch(x,y,z,r,m,t=.075):
    chain([(x+r*cos(i*pi/18),y,z+r*sin(i*pi/18)) for i in range(19)],t,m,8)
def disc(x,y,z,r,m,depth=.06,n=32):
    tube((x,y+depth/2,z),(x,y-depth/2,z),r,m,n)
def ring(x,y,z,r,t,m):
    chain([(x+r*cos(i*tau/28),y,z+r*sin(i*tau/28)) for i in range(29)],t,m,8)
def star(x,y,z,r,m):
    v=[(x+sin(i*pi/5)*r*(1 if i%2==0 else .45),y,z+cos(i*pi/5)*r*(1 if i%2==0 else .45)) for i in range(10)]+[(x,y-.26*r,z),(x,y+.26*r,z)]
    push(v,[(i,10,(i+1)%10) for i in range(10)]+[(i,(i+1)%10,11) for i in range(10)],m)
font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Georgia Bold.ttf')
def label(x,y,z,s,w,h,m='type'):
    c=bpy.data.curves.new(s,'FONT'); c.body=s; c.font=font
    c.align_x='CENTER'; c.align_y='CENTER'; c.space_character=1.12
    c.extrude=.008; c.resolution_u=4
    o=bpy.data.objects.new(s,c); group.objects.link(o)
    o.matrix_world=T@Matrix.Translation((x,y,z))@Matrix.Rotation(pi/2,4,'X')
    c.materials.append(M[m])
    bpy.context.view_layer.update()
    c.size=min(w/o.dimensions.x,h/max(o.dimensions.y,.01))
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    mesh=bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    bpy.data.objects.remove(o,do_unlink=True)
    o=bpy.data.objects.new(s,mesh); group.objects.link(o)
    o.matrix_world=T@Matrix.Translation((x,y,z))@Matrix.Rotation(pi/2,4,'X')
def bow(x,y,z,r):
    for s in [-1,1]:
        ball(x+s*.54*r,y,z+.04*r,.58*r,'ruby',.32*r,.39*r,ry=-s*.34)
        box(x+s*.32*r,y,z-.52*r,.31*r,.13*r,1.1*r,'cherry',-s*.4)
    ball(x,y-.14*r,z,.31*r,'gold')
def wreath(x,y,z,r):
    ring(x,y,z,r,.205*r,'fir')
    for i in range(22):
        a=i*tau/22
        X=x+cos(a)*r; Z=z+sin(a)*r
        ball(X,y,Z,r*.28,pick(['spruce','pine','fir']),n=7,l=4)
        if i%2==0:ball(X,y-r*.25,Z,r*.11,pick(['lamp','ruby','cherry']),n=6,l=4)
    bow(x,y-r*.28,z+r,.55*r)
def garland(x,y,z,w,sag):
    for i in range(33):
        u=i/32
        X=x+w*(u-.5);Z=z-sag*sin(pi*u)
        ball(X,y,Z,.15,pick(['fir','spruce','pine']),.12,.128,7,4)
        if i%3==1: ball(X,y-.115,Z-.065,.047,'lamp',n=7,l=4)
    for u in [-.5,.5]:bow(x+w*u,y-.145,z,.23)

def window(x,y,z,w=1.24,h=1.53,curved=False,glass='window',shutters=False):
    # Built-up casing, divided lights and snow on the stone sill
    with at(x,y,z):
        if curved:
            disc(0,-.104,h/2,w/2+.12,'beam',.17)
            disc(0,-.205,h/2,w/2,glass)
            arch(0,-.232,h/2,w/2+.045,'cream')
            for i in range(1,6):
                a=i*pi/6
                tube((0,-.252,h/2),(cos(a)*w*.5,-.252,h/2+sin(a)*w*.5),.026,'beam',6)
        box(0,-.10,0,w+.26,.2,h+.18,'beam')
        box(0,-.205,0,w,.06,h,glass)
        for s in [-1,1]:
            box(s*(w/2+.065),-.228,0,.107,.102,h+.16,'cream')
            if shutters:
                X=s*(w/2+.325)
                box(X,-.107,0,.36,.13,h,'teal')
                for i in range(8):box(X,-.193,h*(i/8-.43),.32,.04,.065,'spruce',rx=.32)
                for t in [-1,1]:box(X,-.22,t*h*.38,.4,.054,.043,'iron')
        for i in range(1,3 if w<1.6 else 4):
            box(w*(i/(2 if w<1.6 else 3)-.5),-.261,0,.05,.07,h,'beam')
        for u in [-.16,.19,.5]:box(0,-.254,h*u,w+.05,.066,.054,'beam')
        box(0,-.22,-h/2-.09,w+.46,.4,.15,'oak')
        ball(0,-.285,-h/2+.006,w*.59,'snow',.197,.076)
        if not curved:box(0,-.19,h/2+.12,w+.42,.28,.14,'cream')
        # corresponding inner recess
        box(0,.257,0,w+.27,.09,h+.25,'oak')
        box(0,.314,0,w,.04,h,'window')
        box(0,.364,0,.052,.067,h,'wood')
        for u in [-.19,.2]:box(0,.364,h*u,w,.067,.052,'wood')
        box(0,.35,-h/2-.096,w+.35,.32,.13,'wood')
def door(key,paint):
    for s in [-1,1]:
        x=s*.94
        box(x,-.066,1.28,.22,.38,2.56,'beam')
        box(x,-.275,1.27,.125,.064,2.5,'gold')
        for z in [.18,2.45]:box(x,-.1,z,.31,.43,.25,'cream')
    box(0,-.04,2.6,2.05,.39,.21,'beam')
    box(0,-.47,.055,2.24,1.18,.11,'stone')
    box(0,-.99,.061,2.23,.1,.07,'snow')
    arch(0,-.21,2.56,.915,'ivory',.12)
    push([(.856*cos(i*pi/24),-.184,2.56+.856*sin(i*pi/24)) for i in range(25)],[tuple(range(25))],'window')
    for i in range(7):
        a=i*pi/6
        tube((0,-.23,2.56),(.84*cos(a),-.23,2.56+.84*sin(a)),.032,'wood')
    flush(key+' • porch')
    for i in range(8):box((i-3.5)*.207,.103,1.282,.205,.165,2.45,paint)
    for s in [-1,1]:
        for z,h in [(.56,.7),(1.69,1.18)]:
            box(s*.397,.008,z,.68,.06,h,'walnut')
            box(s*.397,-.036,z,.59,.055,h-.09,'brass')
            box(s*.397,-.077,z,.537,.04,h-.15,paint)
            box(s*.397,.198,z,.65,.052,h,'oak')
        ball(.645,.11+s*.269,1.04,.084,'gold')
        tube((.645,.11,1.04),(.645,.11+s*.235,1.04),.047,'gold')
    wreath(0,-.166,1.76,.345)
    pivot=pos(-.83,.12,0)
    flush('Door_'+key,0,pivot)
    meta['doors'].append(['Door_'+key,*pos(0,.12,0)[:2],angle()])

def gable(w,y,d,z,rise,m):
    push([(x,t,h) for t in [y,y+d] for x,h in [(-w/2,z),(w/2,z),(0,z+rise)]],
        [(0,1,2),(5,4,3),(0,3,4,1),(1,4,5,2),(2,5,3,0)],m)
def roof(w,d,z,rise,m):
    # ridge runs north
    a=atan2(rise,w/2)
    for s in [-1,1]:
        length=sqrt((w/2)**2+rise**2)+.64
        box(s*w/4,d/2,z+rise/2,length,d+1,.245,m,s*a)
        box(s*w/4,d/2,z+rise/2+.237,length+.04,d+1.075,.32,'snow',s*a)
        box(s*w/4,-.56,z+rise/2-.11,length,.15,.16,'brass',s*a)
        for i in range(int(length*3)):
            t=i/(length*3)
            X=s*w*t/2
            ball(X,-.531,z+rise*(1-t)+.235,rand(.18,.33),'snow',.125,rand(.105,.24),8,5)
            if i%2==0:ball(X,-.652,z+rise*(1-t)-.23,.063,'lamp',n=7,l=4)
        for i in range(int(d*3)):
            Y=i/3
            ball(s*(w/2+.23),Y,z+.04,.26,'snow',.34,rand(.17,.31),8,5)
            if random.random()<.38:
                cyl(s*(w/2+.23),Y,z-.3,.014,rand(.29,.72),'frost',6,.082)
def chimney(x,y,z):
    box(x,y,z,.88,.86,2.55,'brick')
    for i in range(8):
        box(x,y,z-1.05+i*.29,.91,.89,.038,'umber')
        box(x+(-1)**i*.18,y-.44,z-.91+i*.29,.027,.04,.24,'umber')
    box(x,y,z+1.23,1.02,1.04,.23,'beam')
    box(x,y,z+1.38,1.04,1.06,.119,'snow')
    for s in [-1,1]:
        cyl(x+s*.23,y,z+1.57,.18,.45,'copper');cyl(x+s*.23,y,z+1.8,.226,.118,'brick')
    meta['smoke'].append(pos(x,y,z+1.85))
def awning(x,z,w,color):
    for i in range(9):
        X=x+w*(i/9-4/9); m=color if i%2==0 else 'ivory'
        box(X,-.695,z,w/9+.002,1.49,.107,m,rx=.31)
        box(X,-1.38,z-.324,w/9,.087,.225,m)
        ball(X,-1.38,z-.43,w/18,m,.048,.12,8,4)
        ball(X,-.28,z+.214,w/12,'snow',.34,.096,7,4)
def sign(s,w,z,y=-.47,color='teal'):
    for d,b,m in [(0,.17,'walnut'),(-.067,.09,'gold'),(-.106,0,color)]:
        box(0,y+d,z,w+b,.145,.59+b,m)
    label(0,y-.187,z,s,w-.4,.355)
    for t in [-1,1]:ball(t*(w/2-.106),y-.196,z,.049,'gold')
    ball(0,y-.082,z+.391,w*.51,'snow',.16,.084)
def clock(x,y,z,r):
    disc(x,y,z,r,'iron',.19)
    disc(x,y-.11,z,.864*r,'pane')
    ring(x,y-.153,z,r*.93,.052,'gold')
    for i in range(12):
        a=i*pi/6
        box(x+.71*r*sin(a),y-.17,z+.71*r*cos(a),.048,.062,r*.17,'beam',a)
    for a,L in [(-1.16,.44),(.825,.64)]:
        beam((x,y-.213,z),(x+L*r*sin(a),y-.213,z+L*r*cos(a)),.068,'iron')
    disc(x,y-.237,z,.093,'ruby')
def spire(x,y,z,w,h,m):
    for t,W,H,c in [(0,1.15,.24,'beam'),(.18,1.08,.14,'gold'),(.29,1.05,.15,'snow')]:
        box(x,y,z+t,w*W,w*W,H,c)
    push([(x+i*w*k,y+j*w*k,z+t) for k,t in [(.55,.32),(.045,h+.32)] for i,j in corners],cube_faces,m)
    for i,j in corners:
        tube((x+i*w*.556,y+j*w*.556,z+.3),(x+i*w*.045,y+j*w*.045,z+h+.32),.056,'gold')
    ball(x,y,z+h+.41,.177,'gold')
    cyl(x,y,z+h+.71,.068,.57,'gold',8,.009)
def chapel(w,d,e):
    gable(w,0,d,e,3.87,'cream')
    roof(w,d,e,3.87,'roof')
    for s in [-1,1]:
        x=s*3.625
        box(x,-.37,5.18,2.14,1.86,10.36,'ivory')
        solid(x,-.5,2.32,1.85)
        for dx in [-.965,.965]:
            box(x+dx,-1.328,5.22,.22,.23,10.37,'wood')
            box(x+dx,-1.465,5.22,.065,.069,10.33,'gold')
        for z in [.37,3.69,7.44,7.87,10.24]:
            box(x,-.37,z,2.46,2.22,.265,'beam')
            box(x,-.37,z+.16,2.53,2.27,.08,'gold')
            box(x,-.37,z+.244,2.57,2.3,.11,'snow')
        for z in [1.94,5.46,8.94]:
            with at(x,-1.32,z):
                window(0,0,0,.855,1.32,True,'pane')
        for a in [pi/2,-pi/2,pi]:
            with at(x,-.37,0,a):
                for z in [8.96,5.46]: window(0,-1.076,z,.87,1.3,True,'window')
        spire(x,-.37,10.45,2.3,2.77,'gold')
        for j in [-2,-1,0,1,2]:
            tube((x+j*.417,-1.664,10.82),(x+j*.03,-.486,13.5),.049,'brass')
        glow(x,-2.15,10.77,1.57,4.6,'tower')
        glow(x,-2.09,5.66,1.18,3.8,'tower')

        box(s*2.02,-.24,3.73,.4,.64,7.46,'wood')
        box(s*2.02,-.59,3.73,.18,.09,7.42,'gold')
        spire(s*2.02,-.19,7.44,.74,1.38,'gold')
        for Y in [1,3.5,6,8.5]:
            box(s*(w/2+.086),Y,3.24,.43,.39,6.48,'stone')
            box(s*(w/2+.086),Y,6.48,.53,.5,.13,'snow')
    # Rose window with amber tracery and jewel lights
    for side in [-1,1]:
        with at(0,-.22 if side==-1 else d+.22,5.85,0 if side==-1 else pi):
            disc(0,0,0,1.67,'wood',.3)
            ring(0,-.188,0,1.58,.102,'gold')
            disc(0,-.179,0,1.397,'window')
            for i in range(12):
                a=i*pi/6
                x=.959*cos(a);z=.959*sin(a)
                disc(x,-.223,z,.265,'wood')
                disc(x,-.27,z,.204,['red','cyan','lilac','pane'][i%4])
                tube((0,-.242,0),(x*.78,-.242,z*.78),.053,'wood')
            disc(0,-.271,0,.578,'wine');star(0,-.34,0,.504,'wick')
    for s in [-1,1]: garland(s*.96,-.51,3.89,1.88,.35)
    with at(0,-.17,8.55):wreath(0,0,0,.6)
    box(0,1.65,11.52,.149,.18,1.79,'gold');box(0,1.65,11.88,.908,.18,.149,'gold')

def gift(x,y,z,r,m=None):
    with at(x,y,z,rand(-.62,.62)):
        m=m or pick(['cherry','teal','wine','mint','honey','ruby'])
        box(0,0,.433*r,r,r,.866*r,m)
        box(0,0,.82*r,1.06*r,1.06*r,.17*r,m)
        for a,b in [(1.08,.16),(.16,1.08)]:box(0,0,.46*r,a*r,b*r,.93*r,'gold')
        bow(0,0,.95*r,.24*r)
def candle(x,y,z,h=.26):
    cyl(x,y,z+.025,.122,.05,'brass')
    cyl(x,y,z+h*.5,.069,h,'ivory')
    ball(x,y,z+h+.066,.042,'wick',.042,.093,7,4)
def plant(x,y,z,r):
    cyl(x,y,z+r*.54,r*.68,r*1.08,'copper',10,r)
    cyl(x,y,z+r*1.006,r*1.099,r*.27,'brick')
    for i in range(7):
        a=i*tau/7
        X=x+r*.76*cos(a); Y=y+r*.76*sin(a)
        ball(X,Y,z+r*1.34,.61*r,'pine',h=.77*r,n=7,l=4)
        for j in range(5):
            t=j*tau/5
            ball(X+cos(t)*r*.273,Y+sin(t)*r*.273,z+1.97*r,r*.246,'cherry',h=r*.16,n=6,l=4)
        ball(X,Y,z+2.051*r,.144*r,'gold',n=6,l=4)
def loaf(x,y,z):
    ball(x,y,z+.103,.278,'cider',.153,.136)
    for t in [-1,0,1]:box(x+t*.113,y,z+.224-abs(t)*.023,.029,.164,.018,'cream',rz=-.38)
def bookrow(x,y,z,count):
    for i in range(count):
        X=x+i*.142;h=rand(.29,.49)
        box(X,y,z+h/2,.135,.277,h,pick(['wine','teal','ink','oak','brick','fir']))
        for u in [.18,.81]:box(X,y-.145,z+h*u,.13,.016,.017,'gold')
def bench(x,y,a=0,m='oak'):
    with at(x,y,0,a):
        solid(0,.014,2.34,.73)
        for i in range(4):box(0,-.231+i*.154,.554,2.38,.146,.088,m)
        for s in [-.947,.947]:
            for t in [-.212,.212]:box(s,t,.298,.112,.112,.595,'iron')
            box(s,.297,.77,.094,.096,.92,'iron',rx=-.1)
            box(s,-.008,.475,.135,.75,.095,'iron')
        for z in [.885,1.128]:box(0,.317,z,2.36,.109,.206,m)
        for s in [-1,1]:ball(s*1.06,.25,1.128,.042,'gold')
def hearth(d):
    y=d-.51
    solid(0,y-.33,2.84,1.28)
    box(0,y,2.24,2.37,.63,4.48,'brick')
    for i in range(12):
        box(0,y-.323,i*.315,2.395,.035,.026,'stone')
        for k in range(3):box(k*.7-.885+.323*(i%2),y-.325,i*.315+.156,.027,.035,.31,'stone')
    box(0,y-.38,.822,1.88,.16,1.32,'coal')
    for s in [-1,1]:
        box(s*1.068,y-.461,.827,.37,.51,1.655,'stone')
        box(s*1.068,y-.461,.21,.51,.62,.343,'rock')
    box(0,y-.43,1.573,2.46,.62,.29,'stone')
    box(0,y-.431,1.78,2.73,.74,.179,'wood')
    box(0,y-.72,.145,2.75,1.25,.21,'rock')
    for i in range(4):tube((-.79,y-.84+.078*i,.3+.045*i),(.77,y-.84+.078*i,.33+.045*i),.091,'walnut')
    for i in range(12):
        x=rand(-.688,.688)
        h=rand(.27,.61)*(1-.45*abs(x))
        ball(x,y-.654,.46+h*.49,.137,'fire',.144,h,7,5,rand(-.27,.27))
        ball(x,y-.777,.46+h*.23,.092,'lamp',.085,h*.57,7,4)
    glow(0,y-1.21,1.07,4.5,4.7,'fire')
    wreath(0,y-.416,2.639,.497)
    for s in [-1,1]:
        for i in range(2):candle(s*(.84+.26*i),y-.55,1.87,.37+i*.16)
        box(s*.633,y-.838,1.496,.255,.132,.567,'cherry',-.19*s)
        ball(s*.73,y-.838,1.218,.244,'cherry',.116,.128)
        box(s*.58,y-.841,1.72,.315,.15,.139,'ivory')
def shelf(x,y,key):
    with at(x,y):
        solid(0,0,1.874,.62)
        box(0,.213,1.383,1.79,.089,2.767,'walnut')
        for s in [-1,1]:box(s*.884,0,1.38,.105,.573,2.76,'wood')
        for i in range(5):
            z=.193+i*.631
            box(0,0,z,1.9,.65,.11,'oak')
            box(0,-.327,z,1.86,.024,.034,'gold')
            if i==4:continue
            if key=='Bakery':
                for X in [-.53,0,.53]:loaf(X,-.02,z+.055)
            elif key=='Florist':
                for X in [-.55,0,.55]:plant(X,0,z+.055,.187)
            elif key=='Firehouse':
                for X in [-.53,0,.53]:
                    cyl(X,0,z+.098,.23,.076,'iron')
                    ball(X,0,z+.213,.208,'ruby',.219,.178)
                    star(X,-.21,z+.21,.089,'gold')
            elif key=='Inn' or key=='Baths':
                for X in [-.62,-.31,0,.31,.62]:
                    c=pick(['teal','fir','wine','copper','mint'])
                    cyl(X,0,z+.236,.103,.357,c)
                    cyl(X,0,z+.447,.048,.153,c)
                    cyl(X,0,z+.533,.053,.06,'brass')
                    cyl(X,0,z+.234,.106,.151,'cream')
            else: bookrow(-.739,0,z+.054,11)
def table(x,y,key):
    with at(x,y):
        solid(0,0,1.55,1.08)
        for s,t in corners:box(s*.59,t*.377,.51,.124,.124,1,'wood')
        box(0,0,1,1.554,1.08,.134,'oak')
        box(0,0,1.083,.49,1.093,.018,'wine')
        if key=='Florist':
            for i in [-.49,0,.49]:plant(i,0,1.09,.223)
        elif key=='Bakery':
            for i in [-.45,0,.45]:
                for j in [-.23,.23]:loaf(i,j,1.09)
        else:
            candle(0,.13,1.105,.386)
            for X in [-.466,.466]:
                cyl(X,-.116,1.11,.179,.04,'ivory')
                cyl(X,-.116,1.216,.103,.195,'teal')
                cyl(X,-.116,1.317,.094,.014,'cocoa')
                ring(X+.111,-.116,1.224,.064,.017,'teal')
def room(key,w,d,e,church):
    for j in range(int(d*3)):
        box(0,(j+.5)/3,.064,w-.24,.329,.093,pick(['oak','cider','umber','oak']))
    box(0,d/2,e-.097 if church else 3.81,w-.18,d,.16,'wood')
    for i in range(1,int(d),2):
        box(0,i,e-.236 if church else 3.64,w-.21,.246,.259,'beam')
    for s in [-1,1]:
        box(s*(w/2-.264),d/2,.56,.095,d-.37,.91,'wood')
        box(s*(w/2-.315),d/2,1.018,.16,d-.37,.105,'cider')
    for u,c,z in [(0,'wine',.125),(.12,'gold',.134),(.186,'cranberry',.14),(.291,'wine',.147)]:
        box(0,d*.432,z,2.34-u,d*.615-u,.012,c)
    for s in [-1,1]:
        for i in range(15):box(s*.886,d*(.174+.037*i),.163,.091,.091,.009,'cream',rz=.785)
    for y in [d*.32,d*.683]:
        z=4.52 if church else 3.209
        cyl(0,y,(e+z)/2 if church else (3.69+z)/2,.029,(e-z) if church else (3.69-z),'iron')
        cyl(0,y,z,.395,.24,'brass',12,.109)
        ball(0,y,z-.113,.212,'lamp',h=.24)
        glow(0,y,z-.36,3.85,6.4,'inside')
    if church:
        for s in [-1,1]:
            for i in range(4):bench(s*2.48,1.72+i*1.261,pi,'oak')
            for i in range(5):
                X=s*(1.48+i*.41)
                h=5.35-i*.664
                cyl(X,d-.57,h/2,.171,h,'gold')
                cyl(X,d-.57,h-.16,.18,.118,'brass')
        box(0,d-1.29,.638,2.51,.93,1.14,'wood')
        box(0,d-1.29,1.25,2.83,1.06,.139,'ivory')
        solid(0,d-1.29,2.83,1.06)
        for i in range(-3,4):candle(i*.356,d-1.29,1.321,.55-abs(i)*.09)
        disc(0,.0+d-.29,3.68,1.236,'teal')
        ring(0,d-.365,3.68,1.17,.062,'gold')
        star(0,d-.432,3.68,.97,'lamp')
        glow(0,d-2,2.2,4,5,'inside')
    else:
        hearth(d)
        for s in [-1,1]:
            shelf(s*(w/2-1.367),d-.708,key)
            X=s*(w/2-1.416)
            if key=='Baths':
                for y in [2.25,4.52]:
                    cyl(X,y,.555,.887,.894,'oak',18,1)
                    for z in [.312,.842]:cyl(X,y,z,.94+z*.098,.082,'iron',18)
                    cyl(X,y,1.006,.895,.022,'ice',24)
                    solid(X,y,1.94,1.94)
                    for j in range(15):ball(X+rand(-.52,.52),y+rand(-.52,.52),1.034,rand(.059,.14),'snow')
            elif key=='Firehouse':
                if s==-1:
                    cyl(X,3.66,1.87,.095,3.67,'gold')
                    solid(X,3.66,.26,.26)
                    for i in range(5):cyl(X,3.66,.236+i*.162,.64,.152,'wine',18)
                else:
                    for u in [-.38,.38]:box(X+u,3.4,1.733,.098,.125,3.41,'oak',rx=-.213)
                    for i in range(9):box(X,3.08+.079*i,.284+i*.354,.89,.12,.084,'brass')
                    solid(X,3.4,1,.89)
            else:
                table(X,3.87,key)
                if key=='School':table(X,1.855,key)
                elif key=='Inn':bench(X,2.58,pi)
                elif key=='Florist':plant(X,1.75,.119,.474);solid(X,1.75,.96,.96)
                else:bench(X,2.55,pi)
        if key=='School':
            with at(-w/2+.27,3.457,2.29,-pi/2):
                box(0,0,0,2.956,.129,1.638,'oak')
                box(0,-.075,0,2.797,.058,1.49,'fir')
                label(0,-.116,.18,'Merry Christmas',2.444,.393,'ivory')
                for i in [-1,0,1]:star(i*.48,-.143,-.297,.148,'ivory')
    flush(key+' • interior')

def house(key,title,x,y,a,w,d,wall,paint,tiles):
    collection(key)
    church=key=='Chapel'
    e=7.46 if church else 6.25
    meta['houses'].append([x,y,a,w,d])
    with at(x,y,0,a):
        for s in [-1,1]:
            X=s*(w/4+.425)
            box(X,.12,e/2,w/2-.85,.24,e,wall)
            solid(X,.08,w/2-.85,.56)
            box(s*(w/2-.12),d/2,e/2,.24,d,e,wall)
            solid(s*(w/2-.12),d/2,.44,d)
            box(X,-.083,.337,w/2-.85,.32,.659,'rock')
            for j in range(4):
                Z=.77+j*1.68
                box(s*(w/2-.128),-.056,Z,.39,.41,1.616,'wood' if key in ['Inn','Bakery'] else 'brick')
                for i in range(4):box(s*(w/2-.128),-.076,Z-.6+i*.42,.42,.45,.058,'cream')
        box(0,.12,(e+2.52)/2,1.7,.24,e-2.52,wall)
        box(0,d-.12,e/2,w,.24,e,wall);solid(0,d-.12,w,.41)
        for z,h,m in [(.295,.59,'rock'),(3.573,.246,'wood'),(3.774,.087,'cream'),(e-.054,.218,'beam')]:
            if z>1:box(0,-.077,z,w+.31,.32,h,m)
            box(0,d+.025,z,w+.31,.22,h,m)
            for s in [-1,1]:box(s*w/2,d/2,z,.27,d,h,m)
        flush(key+' • masonry',.021)
        door(key,paint)
        for s in [-1,1]:
            with at(s*w/2,d/2,0,s*pi/2):
                for t in [-1,1]:
                    window(t*d*.22,0,2.591 if church else 2.03,1.309,3.329 if church else 1.609,church,'pane' if church else 'window')
                    if not church:window(t*d*.22,0,4.975,1.097,1.463)
                glow(0,-1.1,1.68,1.23,4)
        with at(0,d,0,pi):
            for i in [-1,0,1]:window(i*2.226,0,4.988,1.119,1.449,church)
        if church:chapel(w,d,e)
        else:
            for s in [-1,1]:
                X=s*w*.291
                window(X,0,1.843,1.893,1.837,key in ['Baths','School'],'pane')
                window(X,0,4.935,1.158,1.461,False,'window',True)
                garland(X,-.426,.992,1.936,.268)
                if key in ['Bakery','Florist','Inn']:awning(X,3.188,2.56,paint)
                if key in ['Bakery','Inn']:
                    box(s*1.315,-.127,4.904,.175,.238,2.44,'beam')
                    box(s*(w*.42),-.134,4.897,.164,.22,2.43,'beam')
                    for t in [-1,1]:beam((s*(w*.42),-.167,4.946),(s*(w*.42+.58),-.167,4.946+t*1.093),.131,'beam')
                glow(X,-.947,1.864,1.79,4.56,'window')
            if key in ['Inn','Baths','School']:
                with at(-w/2,d/2,0,-pi/2):
                    gable(d,0,w,e,2.5,wall)
                    roof(d,w,e,2.51,tiles)
                if key=='Baths':
                    for s in [-1,1]:
                        X=s*2.337
                        cyl(X,-.027,6.304,1.807,.41,'wood',16)
                        cyl(X,-.027,6.575,1.904,.16,'snow',16)
                        cyl(X,-.027,7.825,1.913,2.52,'brick',16,.22)
                        for j in range(8):cyl(X,-.027,6.68+j*.292,1.947-j*.193,.093,'copper',16)
                        ball(X,-.027,9.016,.327,'snow',h=.238)
                        ball(X,-.027,9.398,.155,'gold')
                elif key=='School':
                    box(0,.64,7.773,2.25,2.32,3.21,'cream')
                    for t in [-1,1]:box(t*1.074,-.574,7.8,.187,.224,3.192,'wood')
                    clock(0,-.59,8.019,.91)
                    spire(0,.64,9.326,2.382,2.12,'slate')
                else:
                    gable(4.529,-.617,3.788,e-.07,2.937,'cream')
                    with at(0,-.566):roof(4.53,3.805,e,2.941,tiles)
                    with at(0,-.629):window(0,0,7.112,.92,1.22,True)
            else:
                gable(w,0,d,e,3.386,wall);roof(w,d,e,3.395,tiles)
                for i in [-2,-1,0,1,2]:
                    X=i*w*.162; H=3.395-abs(X)*6.79/w
                    box(X,-.101,e+H/2,.179,.225,H,'wood')
                for s in [-1,1]:
                    beam((s*w*.454,-.166,e),(s*.32,-.166,e+2.55),.171,'wood')
                if key=='Firehouse':clock(0,-.328,7.491,.925)
                else:window(0,-.182,7.27,1.098,1.294,True,'pane')
            if key=='Firehouse':
                with at(0,-.44,4.928):
                    disc(0,0,0,.88,'wine')
                    ring(0,-.051,0,.864,.06,'gold');label(0,-.097,0,'Nº 1',1.339,.63)
            else:wreath(0,-.327,4.997,.596)
            sign(title,3.912,3.79,-.588,'wine' if paint=='cherry' else 'teal')
            chimney(-w*.32,d*.713,8.576)
            for side in [-1,1]:
                glow(side*w*.29,-1.12,5.066,.78,3.273,'window')
            if key in ['Bakery','Florist']:
                for side in [-1,1]:
                    X=side*w*.291
                    box(X,-.358,1.247,2.09,.475,.103,'wood')
                    for item in [-1,0,1]:
                        if key=='Florist': plant(X+item*.626,-.439,1.303,.23)
                        else: loaf(X+item*.626,-.439,1.303)

        glow(0,-1.488,2.637,2.638,5.6)
        for s in [-1,1]:
            for i in range(4):
                X=s*(1.425+i*.549)
                ball(X,-.405,.058,.434,'snow',.347,.142+.048*sin(i),9,5)
        flush(key+' • eaves and lights')
        room(key,w,d,e,church)
house('Chapel','',-2.6,10,.075,9.2,9,'cream','teal','roof')
house('Inn','THE HOLLY INN',-12.44,7.177,.715,8,7,'butter','wine','brick')
house('Baths','BATH HOUSE',-16.4,-1,1.535,7.8,7,'brick','teal','copper')
house('Firehouse','FIRE STATION',-11.85,-9.644,2.314,7.6,7,'ivory','cherry','slate')
house('School','VILLAGE SCHOOL',8.97,9.09,-.553,8.18,7,'honey','teal','brick')
house('Florist','WINTER FLORIST',16.584,.662,-1.485,7.6,7,'blush','teal','roof')
house('Bakery','GINGERBREAD',8.79,-10.12,-2.486,8,7,'cream','cherry','slate')

def fir(x,y,h,festive=False,block=True,z=0):
    with at(x,y,z):
        r=h*(.279 if festive else .237)
        cyl(0,0,h*.218,r*.141,h*.44,'wood',9)
        if block:solid(0,0,1.47*r,1.47*r)
        for j in range(5):
            Z=h*(.145+j*.146)
            R=r*(1-j*.159)
            H=h*(.38-j*.022)
            # Scalloped, layered boughs, with low pockets of snow
            n=32 if festive else 16
            for snow in [False,True]:
                c='snow' if snow else ['juniper','fir','spruce','fir','pine'][j]
                v=[];f=[]
                for k,(radius,height) in enumerate([(.078,0),(1,0),(.609,.274),(.033,1)]):
                    for i in range(n):
                        a=i*tau/n+j
                        drop=.05*cos(i*pi)+.034*sin(a*3)
                        rr=radius*R*(1+.076*cos(i*pi))
                        zz=Z+H*(height-drop*(1-height))
                        if snow:
                            rr*=.912 if not festive else .808
                            zz+=H*(.122 if not festive else .207)*(1-height)+.022
                        v.append((rr*cos(a),rr*sin(a),zz))
                        if k<3:
                            u=k*n+i;b=k*n+(i+1)%n
                            f.append((u,b,b+n,u+n))
                f.append(tuple(range(n*3,n*4)))
                push(v,f,c,True)
            if festive:
                N=56-j*7
                for k in range(2):
                    pts=[]
                    for i in range(N+1):
                        a=tau*i/N+.28*j+.5*k
                        u=.112+.343*k+.116*sin(6*a+j)
                        radius=R*(1.136-u*.84)
                        X,Y=radius*cos(a),radius*sin(a)
                        zz=Z+u*H
                        pts.append((X,Y,zz))
                        if i%2==0:ball(X,Y,zz,.082,pick(['wick','lamp','red','green','lamp','cyan']),n=8,l=4)
                        if i%4==1:ball(X,Y,zz-.147,rand(.094,.178),pick(['gold','ruby','ruby','mint']),n=10,l=6)
                        if i%13==3 and k==0:
                            with at(X,Y,zz,a+pi/2):bow(0,0,0,.269)
                    chain(pts,.035 if k else .055,'gold' if k else 'cherry')
        if festive:
            for a in [0,pi/2]:
                with at(a=a): star(0,0,h*1.055,.59,'lamp')
            glow(0,0,h*1.073,2.3,4)
collection('Market square')
for j in range(24):
    a=tau*j/24
    with at(a=a):
        box(0,2.725,.205,.701,.48,.388,pick(['rock','stone','mortar']))
        ball(0,2.721,.411,.427,'snow',.299,.11,8,4)
        solid(0,2.73,.735,.55)
cyl(0,0,.17,2.69,.324,'snow',32)
for i in range(3):
    for j in range(4):
        a=i*.81+j*pi/2
        glow((1.98-.32*i)*cos(a),(1.98-.32*i)*sin(a),2.71+1.37*i,.71,3.04,'tree')

fir(0,0,7.14,True,False,.235)
for i in range(29):
    a=tau*i/29
    gift(2.085*cos(a),2.085*sin(a),.327,rand(.335,.696))
for i in range(7):
    a=tau*i/7;glow(2.13*cos(a),2.13*sin(a),1.53,1.67,4.2,'tree')
flush('The giving tree')
for x,y,a in [(-3.96,.15,-pi/2),(.49,3.83,pi),(-.43,-3.84,0)]:
    bench(x,y,a)
    with at(x,y,0,a):ball(0,.322,1.257,1.266,'snow',.13,.082)
flush('Oak benches',.022)
def lamp(x,y,a=0):
    with at(x,y,0,a):
        solid(0,0,.48,.48)
        for z,r,h,c,u in [(.14,.312,.28,'iron',.258),(.37,.218,.31,'iron',.19),(.558,.227,.106,'gold',.227),(1.813,.123,2.552,'iron',.074),(2.69,.148,.094,'gold',.148),(3.164,.095,.566,'iron',.043)]:
            cyl(0,0,z,r,h,c,10,u)
        ball(0,0,3.5,.118,'gold')
        for s in [-1,1]:
            X=s*.553
            chain([(0,0,2.452),(s*.236,0,2.527),(X,0,2.906),(X,0,3.079)],.055,'iron')
            tube((0,0,2.966),(X,0,2.966),.061,'iron')
            cyl(X,0,3.067,.256,.13,'iron',6,.145)
            cyl(X,0,3.403,.148,.563,'lamp',6,.254)
            for j in range(6):
                b=j*tau/6
                tube((X+.15*cos(b),.15*sin(b),3.105),(X+.26*cos(b),.26*sin(b),3.703),.019,'iron',6)
            cyl(X,0,3.755,.34,.172,'iron',6,.126)
            cyl(X,0,3.848,.314,.172,'snow',6,.088)
            ball(X,0,3.948,.072,'gold')
        wreath(0,-.106,2.36,.265)
        glow(0,-.11,3.351,6.74,7.8)
lamps=[(-5.7,-6.81), (3.55,-7.6),(-6.67,5.67),(3.04,6.38),(-12.25,2.964),(-12.38,-5.37),(12.779,4.965),(13.31,-5.82),(-6.83,-15.62),(3.765,-16.164),(-8.646,12.61),(4.048,14.37),(19.314,6.36),(-19.324,-6.33),(14.44,-8.995)]
for i,(x,y) in enumerate(lamps):lamp(x,y,.29*sin(i*4))
flush('Twin gas lanterns')
def swag(p,q):
    pts=[]
    for i in range(41):
        u=i/40
        x,y=[a+(b-a)*u for a,b in zip(p,q)]
        z=3.412-.647*sin(u*pi)
        pts.append((x,y,z))
        if i%2==1:
            tube((x,y,z),(x,y,z-.115),.018,'iron',5)
            ball(x,y,z-.141,.062,'wick' if i%6!=3 else 'lamp',h=.086,n=7,l=4)
    chain(pts,.018,'iron')
for i,j in [(8,0),(9,1),(0,5),(5,4),(4,2),(2,10),(3,11),(3,6),(6,7),(7,1)]:swag(lamps[i],lamps[j])
flush('Festoon lights')

collection('Mill pond')
# A walkable arched bridge, with stone balusters and gilt finials
with at(8.539,-1.283):
    n=48
    edge=[(3.61*cos(i*tau/n),3.067*sin(i*tau/n),.038) for i in range(n)]
    push(edge,[tuple(range(n))],'ice')
    for i,(x,y,z) in enumerate(edge):
        if abs(y)<1.08:continue
        ball(x,y,z,.531,'snow',.39,rand(.141,.297),9,4)
        if i%4==0:ball(x*.927,y*.927,z,.29,'stone',.28,.209,8,4)
    for s in [-1,1]:
        solid(0,1.932*s,6.65,2.14)
        solid(0,.958*s,8.14,.22)
        pts=[]
        for j in range(9):
            x=j-4; h=.74*(1-(x/4)**2)
            pts.append((x,s*.943,h+1.006))
            box(x,s*.943,h+.47,.213,.216,1.087,'stone')
            for u in [.18,.909]:box(x,s*.943,h+u,.297,.304,.139,'cream')
            if j%2==0:ball(x,s*.943,h+1.171,.144,'gold')
            if j>0:beam(pts[-2],pts[-1],.165,'stone')
        chain([(x,y,z+.098) for x,y,z in pts],.072,'snow')
    for i in range(32):
        x=(i-15.5)/4
        box(x,0,.74*(1-(x/4)**2)-.058,.262,2.146,.226,'oak',.0925*x)
    for x,y,h in [(2.637,2.56,3.84),(-1.949,2.936,4.72),(1.84,-2.93,3.47)]:
        fir(x,y,h)
    for x,y in [(-.31,-1.884),(1.036,1.687)]:
        ball(x,y,.222,.379,'ivory',.239,.24)
        chain([(x+.204,y,.274),(x+.371,y,.552),(x+.285,y,.763),(x+.41,y,.832)],.083,'ivory')
        ball(x+.419,y,.829,.119,'ivory')
        tube((x+.482,y,.808),(x+.745,y,.778),.073,'cider',7,.014)
        for t in [-1,1]:ball(x+.457,y+t*.098,.869,.023,'coal',n=6,l=4)
flush('The swan bridge')
collection('The village lanes')
for x,y,a in [(-13.938,3.438,1.206),(4.76,10.613,-.351),(15.619,-4.696,-1.587),(-6.198,-13.897,2.667)]:
    with at(x,y,0,a):
        box(0,0,1.41,1.356,1.312,2.82,'cherry')
        box(0,0,.156,1.517,1.493,.274,'iron')
        box(0,0,2.847,1.531,1.507,.196,'ruby')
        ball(0,0,2.972,.917,'snow',.888,.16)
        solid(0,0,1.45,1.45)
        for a2 in [0,pi/2,-pi/2,pi]:
            with at(a=a2):
                box(0,-.662,1.379,1.026,.063,2.072,'wine')
                for i in range(3):
                    for j in range(6):box((i-1)*.312,-.697,.581+j*.319,.261,.036,.268,'window')
                box(0,-.68,2.636,1.106,.065,.234,'ivory')
                label(0,-.721,2.638,'TELEPHONE',.986,.127,'iron')
        glow(0,-1.036,1.844,1.52,3.658)
flush('Telephone kiosks',.012)

def snowman(x,y,a):
    with at(x,y,0,a):
        solid(0,0,.976,.976)
        for z,r in [(.48,.622),(1.196,.459),(1.823,.376)]:ball(0,0,z,r,'snow',n=16,l=9)
        cyl(0,0,2.124,.494,.071,'ink')
        cyl(0,0,2.342,.326,.431,'ink',16,.271)
        cyl(0,0,2.215,.334,.102,'wine');ball(0,0,2.554,.32,'snow',h=.073)
        tube((0,-.322,1.824),(.088,-.712,1.766),.084,'cider',10,.017)
        for i in [-1,1]:
            ball(i*.148,-.33,1.918,.046,'coal')
            tube((i*.31,0,1.187),(i*.991,-.123,1.726),.046,'wood',7,.024)
        for i in range(5):ball((i-2)*.062,-.333,1.679+.014*(i-2)**2,.021,'coal')
        for z in [.97,1.161,1.329]:ball(0,-.439,z,.053,'coal')
        cyl(0,0,1.526,.372,.166,'cherry',18)
        box(.202,-.433,1.273,.201,.076,.587,'cherry',-.286)
snowman(-4.932,-7.482,.376)
snowman(5.64,6.928,-.543)
flush('Snow folk')
# Horse and the little delivery wagon from the photograph
with at(-8.521,-1.582,0,1.23):
    solid(.152,0,4.85,1.625)
    for t in [-1,1]:
        for x in [.791,1.986]:
            ring(x,t*.821,.493,.452,.053,'iron')
            disc(x,t*.821,.493,.093,'gold',.237)
            for i in range(12):
                a=i*pi/6
                tube((x,t*.821,.493),(x+.445*cos(a),t*.821,.493+.445*sin(a)),.023,'oak',6)
        box(1.393,t*.693,1.137,2.05,.1,.596,'wine')
        box(1.393,t*.693,1.445,2.081,.131,.067,'gold')
        beam((.606,t*.53,.826),(-1.156,t*.423,1.034),.073,'wood')
    box(1.395,0,.81,2.11,1.424,.198,'oak')
    for x in [.431,2.354]:box(x,0,1.136,.122,1.419,.573,'wine')
    for i in range(6):gift(.831+.55*(i//2),(-1)**i*.308,.931,rand(.46,.645))
    gift(1.453,.066,1.542,.485)
    ball(-.951,0,1.22,.828,'leather',.393,.476,16,9)
    ball(-1.553,0,1.68,.345,'leather',.269,.656,14,8,-.436)
    ball(-1.96,0,2.028,.492,'leather',.229,.245,14,8,-.318)
    ball(-2.326,0,1.882,.171,'walnut',.209,.164)
    chain([(-.257,0,1.391),(-.025,0,1.173),(.074,0,.638)],.119,'walnut')
    for i in range(8):ball(-1.189-i*.062,0,1.623+i*.08,.138,'walnut',.177,.175)
    for t in [-1,1]:
        ball(-1.771,t*.147,2.303,.066,'leather',.056,.16,ry=.185)
        ball(-1.968,t*.226,2.098,.047,'coal')
        chain([(-2.19,t*.24,1.818),(-2.115,t*.23,2.216),(-1.71,t*.19,2.224)],.028,'cherry')
        chain([(-2.181,t*.232,1.948),(-.643,t*.433,1.46),(.521,t*.566,1.444)],.016,'brass')
        for X in [-1.437,-.453]:
            pt=(X+t*.103,t*.239,.552)
            tube((X,t*.212,1.208),pt,.161,'leather',9,.091)
            tube(pt,(X-t*.061,t*.211,.109),.082,'leather',9,.071)
            cyl(X-t*.061,t*.211,.099,.124,.174,'coal',9,.087)
    ball(-.853,0,1.482,.416,'wine',.41,.247)
flush('Christmas deliveries')

collection('Snow and granite')
box(0,0,-.214,71,60,.417,'snow')
def cobbles(x,y,a,width=5):
    with at(x,y,0,a):
        for j in range(width):
            if abs(j-width//2)==width//2 and random.random()<.367:continue
            box((j-width//2)*.366+rand(-.034,.034),rand(-.034,.034),rand(-.047,-.022),rand(.309,.356),rand(.216,.267),.116,pick(['pale','pale','path','paver']),rz=rand(-.081,.081))
for i in range(134):
    a=i*tau/134
    cobbles(6.196*sin(a),-6.196*cos(a),a-pi/2,7)
for x,y,a,w,d in meta['houses']+[(0,-21,pi,0,0)]:
    for j in range(int((sqrt(x*x+y*y)-6.5)/.297)):
        u=j*.297
        X=x+sin(a)*u;Y=y-cos(a)*u
        if 4<X<12.32 and -4.57<Y<2.06:continue
        cobbles(X,Y,a)
flush('Frosted cobblestones',.027)
def in_house(x,y,pad=0):
    for X,Y,a,w,d in meta['houses']:
        u=(x-X)*cos(a)+(y-Y)*sin(a);v=(y-Y)*cos(a)-(x-X)*sin(a)
        if abs(u)<w*.5+pad and -pad<v<d+pad:return True
    return False
for i in range(420):
    a=rand(0,tau);r=rand(.37,1.113)
    x=31*r*cos(a); y=24*r*sin(a)
    if abs(x)<2.2 and y<0 or in_house(x,y,1.45):continue
    if r>.81 or r>.522 and random.random()<.29:
        h=rand(3.27,8.745)
        if min(math.hypot(x-X,y-Y) for X,Y in lamps)<1.28: continue
        fir(x,y,h,False,r<1.06)
        ball(x,y,.039,h*.237,'snow',h*.262,h*.083,9,5)
    elif r>.66:
        ball(x,y,0,rand(.532,2.222),'snow',rand(.424,1.947),rand(.178,.657))
flush('The pine woods')
# Continuous concentric ridges, ridgelines with spurs converging at the peaks
for layer in range(3):
    n=192
    v=[];f=[]
    peaks=[rand(.38,1.0) for i in range(32)]
    rings=10
    for j in range(rings+1):
        u=j/rings
        for i in range(n):
            a=tau*i/n
            peak=peaks[i//6]*(1-(i%6)/6)+peaks[(i//6+1)%32]*(i%6)/6
            b=a+.031*sin(a*17)*u+rand(-.008,.008)*u
            r=1+layer*.55+u*(.564+layer*.364)+u*(.082*sin(13*a)+.053*sin(31*a)+rand(-.046,.046))
            z=-.137+u**1.32*(peak*(14+layer*14)+rand(-1.136,1.136)+1.057*sin(a*37))
            v.append((r*31*cos(b),r*24*sin(b),z))
            if j>0:
                q=(j-1)*n+i;t=(j-1)*n+(i+1)%n
                for face in [(q,q+n,t),(t,q+n,t+n)]:
                    f.append(face)
    V.extend(Vector(p) for p in v)
    for face in f:
        A,B,D=[V[k] for k in face]; normal=(B-A).cross(D-A).normalized()
        c=['snow','frost','haze'][layer] if normal.z>.56 or A.z>13+layer*8 else pick([['glacier','cliff','blueice'],['ridge','cliff','glacier'],['cliff','haze']][layer])
        F.append(face);C.append(c);S.append(False)
    flush('Bellweather Pass '+str(layer+1))

# Export the playable geometry before adding the Blender-only sky and lighting rig.
(root/'game'/'layout.json').write_text(json.dumps(meta,indent=1))
bpy.context.view_layer.update()
bpy.ops.export_scene.gltf(filepath=str(root/'game'/'village.glb'),export_apply=True,export_yup=True,export_animations=False)
collection('Blue hour')
world=bpy.data.worlds.new('Winter sky')
scene.world=world
world.use_nodes=True
bg=next(n for n in world.node_tree.nodes if n.type=='BACKGROUND')
nodes=world.node_tree.nodes
links=world.node_tree.links
tex=nodes.new('ShaderNodeTexCoord')
split=nodes.new('ShaderNodeSeparateXYZ')
grad=nodes.new('ShaderNodeValToRGB')
grad.color_ramp.elements[0].color=(.474,.192,.19,1)
grad.color_ramp.elements[1].color=(.01,.025,.096,1)
grad.color_ramp.elements[1].position=.7
grad.color_ramp.elements.new(.327).color=(.068,.095,.284,1)
inv=nodes.new('ShaderNodeMath');inv.operation='MULTIPLY';inv.inputs[1].default_value=-1
links.new(tex.outputs['Normal'],split.inputs[0])
links.new(split.outputs[2],inv.inputs[0])
links.new(inv.outputs[0],grad.inputs[0])
links.new(grad.outputs[0],bg.inputs[0])
tex.location=(-1050,0);split.location=(-850,0);inv.location=(-650,0);grad.location=(-461,0)

bg.inputs[1].default_value=.584
def light(name,p,energy,c,size):
    l=bpy.data.lights.new(name,'POINT');l.energy=energy;l.color=c;l.shadow_soft_size=size
    o=bpy.data.objects.new(name,l);o.location=p;group.objects.link(o);return o
for x,y,z,E,r,k in meta['lights']:
    o=light(k,(x,y,z),E*71,(1,.422,.104),.79)
    o.data.use_shadow=k=='inside'
sun=light('Moon',(-11,-8,22),1.218,(.365,.513,1),1)
sun.data.type='SUN';sun.data.angle=.237
sun.rotation_euler=(.693,-.39,-.528)
cam=bpy.data.cameras.new('Postcard')
cam.lens=19.5
o=bpy.data.objects.new('Postcard',cam);group.objects.link(o)
o.location=(-4.5,-15.09,6.38)
o.rotation_euler=(Vector((.37,1.67,3.78))-o.location).to_track_quat('-Z','Y').to_euler()
scene.camera=o
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        s=area.spaces.active
        s.overlay.show_overlays=False
        s.region_3d.view_perspective='CAMERA'
        s.region_3d.view_camera_zoom=10
        s.shading.color_type='MATERIAL'
        s.shading.show_cavity=True
        s.shading.type='RENDERED'
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Bellweather.blend'),compress=True)
