"""Build Carolton, from the south looking north. One unit is one metre."""
import bpy, math, random, json, os
from math import pi, sin, cos, sqrt, atan2, tau
from mathutils import Vector, Matrix
from pathlib import Path
from contextlib import contextmanager

root=Path(__file__).resolve().parents[1]
import sys
sys.path.insert(0,str(root/'model'))
import finish
random.seed(1225)
rand=random.uniform
pick=random.choice
scene=bpy.context.scene
scene.name='Carolton • Christmas Eve'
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
  pages='efd1a2',wool='c74954',umber='784238',cocoa='4d2928',copper='b45537',
  glacier='9bb1d0',cliff='637397',ridge='455376',haze='909bc3',frost='d9e9ff',pink='e887a2',sage='96ba72').items():
    mat(name,c)
mat('gold','ffc252',.16,.45,.28)
mat('ice','70bace',.09,.22,.18)
mat('ruby','d8132b',.1,.18,.21)
for name,c,w in [('window','ffb74e',3.1),('pane','ffdb84',3.3),('lamp','ffcf75',7),('wick','ffe5ad',11),('fire','ff7014',5),('red','ff263a',4),('cyan','33d9ff',3),('lilac','9961ff',3),('green','59ff92',3),('type','ffda86',1.15),('coalglow','fa4c16',1.6)]:
    mat(name,c,w)

rx,ry=40,32
bridge=(11.8,-.86)
path_end=(0,3-ry)
meta=dict(lights=[],boxes=[],doors=[],houses=[],smoke=[],radius=[rx,ry],
          bridge=bridge,path_end=path_end,flames=[])
T=Matrix.Identity(4)
@contextmanager
def at(x=0,y=0,z=0,a=0,*,scale=1,tilt=0):
    global T
    old=T
    T=T@Matrix.Translation((x,y,z))@Matrix.Rotation(a,4,'Z')
    if scale!=1:T=T@Matrix.Scale(scale,4)
    if tilt:T=T@Matrix.Rotation(tilt,4,'Y')
    try:
        yield
    finally:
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
        b.segments=1 if name.startswith('Frosted cobblestones') else 2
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
    return o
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
        box(x,-.066,1.28,.22,.38,2.56,'leaf' if key=='Firehouse' else 'beam')
        box(x,-.275,1.27,.125,.064,2.5,'gold')
        for z in [.18,2.45]:box(x,-.1,z,.31,.43,.25,'cream')
    box(0,-.04,2.6,2.05,.39,.21,'beam')
    box(0,-.47,.055,2.24,1.18,.11,'stone')
    box(0,-.99,.061,2.23,.1,.07,'snow')
    arch(0,-.21,2.56,.915,'leaf' if key=='Firehouse' else 'ivory',.12)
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
    lettering=[]
    if key=='Firehouse':
        for s in SIDES:
            x=s*.395
            box(x,-.116,1.416,.408,.081,1.43,'leaf')
            box(x,-.162,1.416,.302,.042,1.305,'apricot')
            for t in SIDES:
                tube((x+.145*t,-.206,.78),(x-.145*t,-.206,2.051),.026,'walnut')
            for h in [.799,1.416,2.039]:disc(x,-.224,h,.054,'brass')
            ball(.128*s,-.176,1.133,.061,'gold')
    elif key in ('School','Inn','Florist'):
        for s in SIDES:
            X=s*.392
            box(X,-.108,1.633,.49,.047,1.226,'leaf')
            for j in range(4):
                for i in [-1,1]:
                    box(X+i*.106,-.139,1.203+j*.283,.164,.031,.24,'apricot' if j%2 else 'pane')
            ball(s*.129,-.17,1.012,.065,'gold')
    elif key=='Theater':
        lettering=plaque(0,-.164,1.69,['OPEN'],.883,.364,'gold','porcelain','walnut')
    elif key=='Chapel':
        for s in SIDES:frond(s*.396,-.112,1.471,.336)
    elif key!='BrewHouse':wreath(0,-.166,1.76,.345)
    pivot=pos(-.83,.12,0)
    leaf=flush('Door_'+key,0,pivot)
    # The plaque is part of the leaf, but its text meshes need the same hinge.
    for line in lettering:
        line.parent=leaf
        line.location-=leaf.location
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
# Painted ceramic architecture. Local Y points indoors. The entry is at (0,0).
SIDES = (-1,1)
mat('terracotta','a7482d')
mat('russet','823324')
mat('clay','c76039')
mat('pewter','89929a',0,.38)
mat('biscuit','f6cf92')
mat('porcelain','ffedcd',.21)
mat('chestnut','713920')
mat('leaf','194a33')
mat('amber','ff9634',1.32)
mat('apricot','ffca6e',1.8)
mat('plaster','f7e1b8')
mat('gilt','ffce69',.18,.35,.26)
mat('scarlet','cd2025',.075,.12,.31)
mat('green_glass','5cdba9',1.45)
mat('garnet','c22234',1.85)
mat('cobalt','405bbe',1.56)

def plaque(x,y,z,lines,w,h,edge='walnut',face='porcelain',text='walnut'):
    with at(x,y,z):
        for i,(m,p) in enumerate([(edge,.21),('gold',.105),(face,0)]):
            box(0,-.049*i,0,w+p,.115,h+p,m)
        margin=.756 if 'BREW HOUSE' in lines else .56 if 'ELEMENTARY' in lines else .22
        lettering=[]
        for i,line in enumerate(lines):
            lettering.append(label(0,-.168,h*(.5-(i+.5)/len(lines)),line,w-margin,h*.68/len(lines),text))
        for s in SIDES:
            for t in SIDES:disc(s*(w*.5+.067),-.13,t*(h*.5+.05),.043,'gold')
        ball(0,-.048,h/2+.12,w*.54,'snow',.125,.065)
        return lettering

def swag_red(x,y,z,w,fall):
    for i,m in enumerate(['gold','wine','scarlet','cherry']):
        chain([(x+w*(j/20-.5),y-.018*i,z-(fall+i*.037)*sin(j*pi/20)) for j in range(21)],.041 if i else .027,m)
    for s in SIDES:ball(x+s*w*.5,y-.037,z,.076,'gold')

def frond(x,y,z,size):
    for i in [-2,-1,0,1,2]:
        a=i*.566
        ball(x+size*.55*sin(a),y,z+size*.55*cos(a),size*.162,'gilt',.075,size*.537,ry=a)
    ball(x,y-.078,z+.052,.094,'brass')

def lights(x,y,z,w,n):
    for j in range(n):
        ball(x+w*(j/(n-1)-.5),y,z,.043,'lamp',n=7,l=4)

def sash(x,y,z,w,h,n=2,rows=3,trim='leaf',curve=False,lead='porcelain',glass='pane'):
    # Glazing is individually set into a dark recess, like the checkerboard
    # light openings on the china houses.
    with at(x,y,z):
        box(0,-.061,0,w+.18,.164,h+.16,trim)
        if curve:
            disc(0,-.06,h/2,w/2+.088,trim,.16)
            disc(0,-.145,h/2,w/2,glass,.042)
            arch(0,-.206,h/2,w/2+.004,lead,.042)
            for i in range(1,4):
                a=i*pi/4
                tube((0,-.2,h/2),(w*.5*cos(a),-.2,h/2+w*.5*sin(a)),.023,lead,6)
        box(0,-.17,0,w+.074,.049,h+.069,lead)
        for i in range(n):
            for j in range(rows):
                c=glass if (i+j)%2==0 else 'apricot'
                box(w*((i+.5)/n-.5),-.199,h*((j+.5)/rows-.5),w/n-.046,.028,h/rows-.048,c)
        box(0,-.138,-h*.5-.11,w+.35,.376,.145,trim)
        ball(0,-.23,-h*.5-.025,w*.59,'snow',.17,.059)
        if not curve:box(0,-.131,h*.5+.115,w+.316,.295,.139,trim)

def brick_post(x,y,z,h,w=.37):
    count=round(h/.281)
    box(x,y,z+h/2,w-.022,w-.023,h,'umber')
    for j in range(count):
        box(x,y,z+h*(j+.5)/count,w+.076*(j%2),w+.076*((j+1)%2),h/count-.025,('terracotta','clay','brick','copper')[j%4])

def archway(x,y,z,r,c):
    arch(x,y,z,r,c,.132)
    for s in SIDES:
        box(x+s*r,y,z/2,.189,.292,z,c)
        box(x+s*r,y,.223,.30,.40,.432,'rock')

def tiles_on_slope(w,d,z,rise,base,side):
    # Low relief courses with staggered scalloped ends.
    a=atan2(rise,w/2)
    L=math.hypot(rise,w/2)
    n=max(2,round((d+.62)/.324)); rows=max(2,round(L/.273))
    for j in range(rows):
        l=(j+.12)*L/rows
        for i in range(n):
            y=(i+.35+.31*(j%2))*(d+.62)/n-.31
            x=side*((L-l)*cos(a)+.093*sin(a))
            h=z+l*sin(a)+.093*cos(a)
            m=base
            if base=='terracotta': m=('terracotta','brick','terracotta','russet','terracotta','clay')[(i*7+j*11+j*i)%6]
            ball(x,y,h,.221,m,(d+.62)/n*.551,.046,8,4,side*a)

def pitched(w,d,z,rise,m,wall,drifts=True,trim='walnut',tiles=True):
    gable(w,0,d,z,rise,wall)
    a=atan2(rise,w/2)
    for s in SIDES:
        length=math.hypot(rise,w/2)+.475
        box(s*w/4,d/2,z+rise/2,length,d+.795,.18,m,s*a)
        if tiles:tiles_on_slope(w,d,z,rise,m,s)
        for y in [-.428,d+.428]:
            box(s*w/4,y,z+rise/2-.097,length,.19,.209,trim,s*a)
            box(s*w/4,y,z+rise/2+.037,length,.204,.063,m,s*a)
        box(s*(w*.5+.119),d/2,z-.179,.202,d+.783,.16,trim)
        for j in range(max(2,int(d*3))):
            y=j/3
            ball(s*(w*.5+.128),y,z+.048,.221,'snow',.344,.103+.061*sin(j),8,4)
            if j%3==0:cyl(s*(w*.5+.2),y,z-.275,.01,.39,'frost',6,.075)
        if drifts:
            for f,span in [(.226,.187),(.75,.135)]:
                for j in range(10):
                    u=.038+j*.103
                    X=s*(u*w*.5+.14*sin(a))
                    Z=z+rise*(1-u)+.14*cos(a)
                    ball(X,d*f+.13*sin(5*u+s),Z,length*.122,'snow',d*span*(1.13-.48*u+.117*cos(j)),.126,10,5,s*a)
    tube((0,-.38,z+rise+.086),(0,d+.38,z+rise+.086),.123,m,10)

def ridge_roof(w,d,z,h,c,wall,drifts=True):
    with at(-w/2,d/2,0,-pi/2):pitched(d,w,z,h,c,wall,drifts)

def little_pine(x,y,height):
    cyl(x,y,.23,height*.123,.46,'wood')
    for j in range(4):
        z=height*(.148+j*.178);r=height*(.247-j*.046)
        cyl(x,y,z+height*.165,r,height*.33,'leaf',11,.018)
        cyl(x,y,z+height*.223,r*.81,height*.308,'snow',11,.01)
        for i in range(5):
            a=(i+j*.5)*tau/5
            ball(x+r*.647*cos(a),y+r*.647*sin(a),z+.069*height,r*.345,'snow',h=.052*height,n=7,l=4)
    solid(x,y,height*.35,height*.35)

def school(w,d,e):
    # Two wings project forward at the sides of the recessed entrance.
    ridge_roof(w,d,e,1.71,'terracotta','plaster',False)
    for s in SIDES:
        for j in range(11):
            y=.186+j*.296
            ball(s*1.479,y,e+.171+y*.49,.557+.131*sin(j*.461),'snow',.39,.216)
        reach=w*.5-1.408
        run=1.854
        L=math.hypot(reach,run)
        a=-s*atan2(run,reach)
        x=s*(1.408+reach/2)
        push([(X,Y,Z) for Z in [0,e] for X,Y in [(s*1.408,.05),(s*w/2,-run),(s*w/2,.05)]],
             [(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)] if s==1 else [(0,1,2),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],'plaster')
        with at(x,-run/2,0,a):
            solid(0,.057,L+.12,.395)
            for t in SIDES:brick_post(t*(L/2-.132),-.076,.08,e-.12,.287)
            for z,h,m in [(.308,.592,'rock'),(3.39,.145,'wood'),(3.521,.065,'honey'),(6.054,.176,'cider')]:
                box(0,-.127,z,L+.07,.201,h,m)
            for z in [1.88,4.72]:
                sash(0,-.051,z,1.117,1.491,3,4,'chestnut')
                box(0,-.231,z+.914,1.602,.34,.125,'beam')
                if z>3:
                    for t in SIDES:box(t*.75,-.197,z+.668,.127,.21,.489,'wood')
                glow(0,-1.025,z,1.61,4.65,'window')
            for j in range(3):swag_red((j-1)*.94,-.347,5.953,.923,.154)
            # Pitched roof following the wing's angle
            with at(-L*.5,1.391,0,-pi/2):
                pitched(2.835,L,e,1.244,'terracotta','plaster',False,'copper')
            box(0,-.185,e-.121,L+.31,.365,.212,'cream')
            lights(0,-.397,e-.25,L,11)
        with at(s*w/2,-run*.5,0,s*pi/2):
            solid(0,.065,run,.33)
            for z in (1.89,4.72):sash(0,0,z,.874,1.33)
        sash(s*.59,-.092,4.43,.555,.953,2,2,'leaf',True,'juniper')
        little_pine(s*1.295,-.61,1.929)
        little_pine(s*3.563,-2.178,2.135)
        # Brass tubular rails, returned into the ground at either end
        X=s*1.016
        chain([(X,-.971,.094),(X,-.971,.826),(X,-1.082,.931),(X,-3.11,.85),(X,-3.243,.715),(X,-3.243,.056)],.042,'gold',9)
        for Y in [-.971,-3.243]:cyl(X,Y,.106,.112,.125,'brass')
        solid(X,-2.11,.108,2.33)
        # Arched vents with green caps behind each roof slope
        with at(s*3.203,.673,0):
            brick_post(0,0,6.63,2.136,.86)
            box(0,-.477,8.041,.879,.169,1.247,'cream')
            tube((0,-.663,8.57),(0,.591,8.57),.579,'leaf',18)
            disc(0,-.682,8.57,.416,'biscuit')
            box(0,-.698,8.389,.865,.053,.476,'biscuit')
            sash(0,-.722,8.236,.329,.467,1,1,'oak',True,'brass','amber')
            ball(0,0,9.141,.411,'snow',.69,.106)
    for j in range(9):
        for i in range(5):
            box((i-2)*.382,-.25-j*.368,.1,.36,.348,.09,('stone','rock','mortar')[(j*2+i)%3])
    for x in [-1.091,1.091]:box(x,-1.611,.066,.19,3.49,.108,'rock')
    box(0,.573,7.696,2.335,2.506,3.062,'plaster')
    for s in SIDES:
        box(s*1.066,-.722,7.809,.187,.217,2.735,'oak')
        for z in [6.664,8.996]:box(s*1.066,-.72,z,.269,.279,.224,'brass')
    clock(0,-.766,7.979,.846)
    for j,number in enumerate(['XII','I','II','III','IV','V','VI','VII','VIII','IX','X','XI']):
        label(.483*sin(j*pi/6),-1.034,7.979+.483*cos(j*pi/6),number,.21,.124,'walnut')
    spire(0,.573,9.169,2.52,2.846,'slate')
    for j in range(8):
        u=j/10
        box(0,.573,9.495+u*2.846,2.52*(1.128-1.01*u),2.52*(1.128-1.01*u),.069,'ink')
    for j in range(10):box((j-4.5)*.235,-.805,9.081,.156,.24,.211,'cider')
    plaque(0,-.917,6.277,['CAROLTON','ELEMENTARY'],2.722,.791,'ink')
    for s in SIDES:
        chain([(0,-1.022,6.787),(.254*s,-1.022,6.921),(.647*s,-1.022,6.822),(1.38*s,-1.022,6.637)],.079,'ink')
        ball(s*1.357,-1.019,6.283,.234,'ink',.107,.408)
        ball(s*1.357,-1.147,6.283,.071,'gold')
    glow(0,-1.871,6.81,1.8,4.98)

def stained(x,y,z,r,h):
    with at(x,y,z):
        box(0,-.093,0,2*r+.233,.227,h+.241,'leaf')
        disc(0,-.118,h/2,r+.13,'leaf',.196)
        box(0,-.234,0,2*r,.077,h+.026,'ink')
        disc(0,-.228,h/2,r,'ink',.069)
        arch(0,-.254,h/2,r+.127,'ivory',.071)
        for s in SIDES:
            box(s*(r+.123),-.238,0,.136,.114,h,'ivory')
        for j in range(5):
            Y=-.282
            Z=(j-2)*.416*h/2
            for i in [-1,0,1]:
                X=i*r*.609; size=min(.34*r,.127*h)
                box(X,Y,Z,size,.045,size,('amber','garnet','pane','cobalt','green_glass')[(j*3+i)%5],pi/4)
        star(0,-.291,h/2+.343*r,.439*r,'lamp')
        box(0,-.246,-h/2-.15,2*r+.396,.39,.192,'leaf')
        ball(0,-.251,-h/2-.252,r+.152,'spruce',.294,.238)
        ball(0,-.298,-h/2-.039,r+.184,'snow',.223,.07)

def chapel(w,d,e):
    # Frontispiece with stepped belfry, gilded capitals and two projecting chapels
    gable(w,0,d,e,2.128,'ivory')
    roof(w,d,e,2.129,'roof')
    with at(0,-.312):
        stained(0,-.115,5.114,.663,1.883)
        arch(0,-.432,6.087,.948,'wood',.131)
        for s in SIDES:box(.948*s,-.432,5.056,.161,.183,2.021,'wood')
        box(0,.139,7.879,2.52,.947,2.004,'ivory')
        disc(0,-.384,7.528,.338,'gold')
        disc(0,-.432,7.528,.273,'wine')
        for a in [0,pi/2]:box(0,-.487,7.531,.062,.082,.555,'gilt',a)
        for j in range(-5,6):box(j*.224,-.4,8.146,.08,.154,.433,'wood')
        for z,W in [(7.938,2.509),(8.393,2.918),(9.958,1.936),(11.198,1.286)]:
            box(0,.079,z,W,1.176,.172,'wood')
            box(0,.077,z+.106,W+.05,1.213,.046,'gold')
            ball(0,.024,z+.196,W*.536,'snow',.697,.132)
        for z,W,H in [(9.107,1.692,1.511),(10.577,.92,1.216)]:
            box(0,.189,z,W,1.193,H,'ivory')
            for s in SIDES:
                X=s*(W*.5-.082)
                box(X,-.436,z,.143,.16,H,'wood')
                chain([(X,-.397,z+.426),(X+s*.152,-.397,z-.312),(X+s*.485,-.397,z-.653)],.072,'wood')
        sash(0,-.417,9.064,.526,.713,1,2,'leaf',True,'leaf','apricot')
        spire(0,.176,11.237,1.062,.815,'gold')
    for s in SIDES:
        x=s*3.701
        with at(x,-.249):
            box(0,0,5.52,2.186,2.365,11.04,'ivory')
            solid(0,-.297,2.235,1.964)
            for a in [0,s*pi/2,-s*pi/2,pi]:
                with at(a=a):
                    Y=-1.187 if a in [0,pi] else -1.095
                    for t in SIDES:
                        for Z,H in [(9.832,2.431),(6.979,2.47)]:
                            X=t*.934
                            cyl(X,Y,Z,.107,H,'chestnut')
                            for u in SIDES:cyl(X,Y,Z+u*(H*.5-.163),.157,.301,'wood')
                    sash(0,Y,9.814,.582,1.021,1,2,'leaf',True,'leaf','window')
                    sash(0,Y,7.144,.788,1.348,2,3,'leaf',False,'leaf','apricot')
            for Z,W,c in [(5.492,2.47,'wood'),(5.719,2.341,'cream'),(8.343,2.529,'wood'),(8.675,2.39,'wood'),(11.065,2.5,'walnut')]:
                box(0,0,Z,W,W,.245,c)
                box(0,0,Z+.137,W+.036,W+.036,.057,'brass')
                if Z in [5.719,8.675]:box(0,0,Z+.227,W+.086,W+.086,.115,'snow')
            spire(0,0,11.224,2.37,2.595,'gilt')
            for a in [0,pi/2,pi,3*pi/2]:
                with at(a=a):
                    for i in range(-4,5):
                        tube((i*.277,-1.308,11.572),(i*.024,-.113,14.105),.043,'gold',7)
            glow(0,-2.062,11.6,2.122,5.2,'tower')
            glow(0,-2.076,7.65,1.31,4.551,'tower')
        with at(s*1.795,-.451):
            box(0,0,3.928,1.454,1.117,7.856,'porcelain')
            solid(0,-.069,1.467,1.093)
            for Z,H in [(1.68,2.127),(4.261,1.733),(6.621,1.32)]:
                for t in SIDES:
                    X=.592*t
                    cyl(X,-.622,Z,.104,H,'wood')
                    for u in SIDES:cyl(X,-.62,Z+u*(H/2-.076),.139,.162,'brass')
                if Z<5:sash(0,-.558,Z,.573,H*.696,2,3,'chestnut',True)
                else:ring(0,-.6,Z,.269,.052,'gilt')
            for Z in [.432,2.961,5.396,5.847]:
                box(0,-.05,Z,1.702,1.377,.22,'wood')
                box(0,-.066,Z+.149,1.751,1.419,.082,'cream')
            frond(0,-.819,2.957,.416)
            frond(0,-.836,5.184,.613)
            spire(0,0,7.503,1.468,1.281,'gold')
        with at(4.096*s,-1.579,0,s*.49):
            box(0,0,2.084,2.125,2.432,4.168,'ivory')
            solid(0,0,2.218,2.49)
            box(0,0,.444,2.305,2.645,.885,'rock')
            for i in range(4):box((i-1.5)*.548,-1.333,.468,.529,.106,.637,'stone' if i%2 else 'rock')
            with at(0,-1.217):pitched(2.147,2.435,4.176,1.268,'roof','ivory',True,'cream')
            for t in SIDES:
                box(t*.974,-1.245,2.463,.155,.193,3.163,'wood')
                frond(t*.97,-1.386,3.803,.327)
            stained(0,-1.231,2.315,.593,1.876)
            for direction in SIDES:
                with at(a=direction*pi/2):
                    sash(0,-1.09,2.231,.952,1.803,2,4,'leaf',True,'leaf')
                    arch(0,-1.282,3.139,.593,'leaf',.066)
                    for t in SIDES:
                        box(t*.783,-1.114,2.42,.102,.154,3.009,'wood')
                        box(t*.783,-1.114,3.928,.177,.211,.116,'gilt')
            glow(0,-2.031,2.344,1.523,4.65,'window')
        for Y in [1,3.5,6,8.5]:
            box(s*(w/2+.086),Y,3.24,.43,.39,6.48,'stone')
            box(s*(w/2+.086),Y,6.48,.53,.5,.13,'snow')
    box(0,-.881,.064,4.906,1.284,.131,'stone')
    box(0,-1.446,.046,5.271,.329,.095,'mortar')
    for s in SIDES:ball(s*2.118,-1.497,.149,.587,'snow',.189,.089)
    frond(0,-.407,2.796,.567)
    glow(0,-1.41,5.13,1.377,5.64,'window')
    # Retain the original rose on the chancel end.
    with at(0,d+.22,5.85,pi):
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

def barrel(x,y,z,r,h):
    for j in range(6):
        t=j/6
        cyl(x,y,z+(j+.5)*h/6,r*(.833+.167*sin(t*pi)),h/6,'oak',14,r*(.833+.167*sin((t+1/6)*pi)))
    for u in [.09,.29,.71,.91]:
        cyl(x,y,z+u*h,r*(.866+.167*sin(pi*u)),.074*h,'iron',14)
    cyl(x,y,z+h,.787*r,.036,'cider',14)
    for i in [-1,0,1]:box(x+i*r*.394,y,z+h+.019,.018,r*1.317,.012,'wood')

def rounded_bay(x,z,r,h,m):
    # A half-cylinder with a flat back against the building shell.
    rim=[(x+r*sin(i*pi/18),-.173-r*cos(i*pi/18)) for i in range(-9,10)]
    rim += [(x+r,.005),(x-r,.005)]
    n=len(rim)
    push([(X,Y,z+dz) for dz in [-h*.5,h*.5] for X,Y in rim],
         [tuple(reversed(range(n))),tuple(range(n,2*n))]+
         [(j,(j+1)%n,(j+1)%n+n,j+n) for j in range(n)],m)

def brewhouse(w,d,e):
    # Pair of round malt kilns with courses of overlapping red clay shingles
    ridge_roof(w-.1,d,e,1.129,'slate','chestnut')
    box(0,-.694,4.65,4.689,1.396,2.367,'chestnut')
    box(0,-.765,5.743,4.77,1.535,1.016,'butter')
    box(0,-.91,6.362,4.526,2.029,.185,'chestnut')
    box(0,-.97,6.501,4.767,2.292,.188,'snow')
    for s in SIDES:
        x=s*2.25
        rounded_bay(x,3.11,1.715,6.219,'chestnut')
        for j in range(7):
            with at(x,-.173,0,(j-3)*pi/7):solid(0,-1.483,.791,.622)
        for z,h,r,m in [(.247,.46,1.761,'rock'),(.688,.394,1.737,'brick'),(.969,.146,1.851,'cream'),(1.079,.078,1.852,'snow'),(3.795,.1,1.759,'walnut'),(4.883,.147,1.784,'leaf'),(5.4,.883,1.745,'butter'),(5.884,.118,1.813,'cider'),(6.192,.541,1.707,'cream'),(6.47,.176,1.978,'oak')]:
            rounded_bay(x,z,r,h,m)
        for j in range(-4,5):
            with at(x,-.173,0,j*tau/16):
                arch(0,-1.696,5.944,.329,'oak',.065)
                if j%2==0:
                    box(0,-1.75,5.414,.713,.047,.477,'apricot')
                    for a in [-.673,.673]:box(0,-1.792,5.41,.036,.047,.637,'cider',a)
        for a in [0,s*1.126]:
            with at(x,-.173,0,a):
                sash(0,-1.719,2.62,.718,2.136,2,4,'leaf',True)
                glow(0,-2.429,2.73,1.68,4.637,'window')
        for j in range(11):
            r=2.033-j*.167
            z=6.666+.203*j
            cyl(x,-.173,z,r,.251,'terracotta',32,r-.205)
            for k in range(max(7,round(r*18))):
                a=tau*(k+.5*(j%2))/max(7,round(r*18))
                box(x+r*.961*sin(a),-.173-r*.961*cos(a),z-.038,.299,.152,.217,('brick','terracotta','clay','russet')[(j+k*7)%4],rx=-.663,rz=a)
            ball(x-s*r*.79,-.173-r*.534,z+.04,.377,'snow',.537,.21)
        ball(x,-.173,8.886,.246,'terracotta',h=.326)
        for a in [0,s*.766]:
            with at(x,-.173,0,a):lights(0,-1.852,6.42,.858,4)
        beam((0,-1.501,3.684),(s*1.602,-1.501,4.884),.129,'beam')
        box(s*1.018,-.793,2.077,.171,1.472,3.263,'chestnut')
        solid(s*1.093,-.782,.271,1.519)
    archway(0,-1.551,2.575,.985,'walnut')
    box(0,-.848,3.521,2.113,1.69,.125,'walnut')
    plaque(0,-2.021,5.287,["ALLSOP'S","BREW HOUSE"],3.552,1.064,'chestnut')
    for s in SIDES:frond(s*1.569,-2.263,5.437,.165)
    for j in range(23):
        x=(j-11)*.193
        length=1.762+.933*sqrt(1-(x/2.327)**2)
        box(x,-length*.5,.068,.187,length,.125,'oak' if j%2 else 'cider')
    glow(0,-2.945,5.933,2.75,4.941,'window')
    for s in SIDES:
        glow(s*2.268,-1.815,7.207,1.592,4.694,'window')
        for t in SIDES:
            beam((s*.839,-1.739,4.388),(s*(.839+.373*t),-1.739,4.829),.094,'walnut')
    barrel(1.485,-2.051,.135,.336,.586)
    solid(1.485,-2.051,.686,.61)
    ball(1.485,-2.051,.759,.332,'snow',h=.083)
    for i in range(2):
        x=.539+i*1.203
        cyl(x,3.355,8.61,.944,3.748,'iron',20)
        cyl(x,3.355,10.845,1.064,.825,'coal',20,.15)
        for z in [8.747,10.423]:cyl(x,3.355,z,1.011,.157,'coal',20)
    cyl(1.477,1.913,9.384,.144,4.574,'pewter')
    for z in [8.617,10.017,11.495]:cyl(1.477,1.913,z,.192,.145,'pewter')
    meta['smoke'].append(pos(1.477,1.913,11.751))

def stage_figure(x,y,z,s):
    # Painted Punch and Judy marionettes with ruffs, bonnets and hinged arms.
    with at(x,y,z,s*.33):
        coat='scarlet' if s==1 else 'ink'
        cyl(0,0,.357,.313,.601,coat,12,.185)
        cyl(0,0,.378,.272,.066,'gold')
        for j in range(3):ball(0,-.221,.303+j*.111,.038,'gilt')
        for t in SIDES:
            tube((t*.172,0,.582),(t*.333,-.193,.313),.096,coat)
            ball(t*.333,-.193,.311,.083,'cream')
        for j in range(11):
            ball(.205*sin(j*tau/11),.195*cos(j*tau/11),.672,.077,'ivory')
        ball(0,0,.958,.241,'cream',.226,.284)
        for t in SIDES:
            ball(t*.091,-.214,.998,.026,'coal')
            ball(t*.129,-.186,.894,.043,'blush')
            for j in range(3):ball(t*.21,-.016,1.114-j*.081,.084,'walnut')
        ball(0,-.236,.922,.051,'blush',.106,.061)
        chain([(-.057,-.217,.854),(0,-.224,.836),(.057,-.217,.854)],.013,'wine')
        cyl(0,0,1.182,.279,.087,'gold')
        cyl(0,0,1.321,.245,.284,coat,12,.076)
        ball(0,0,1.491,.091,'gilt')
        for t in SIDES:tube((t*.31,-.18,.37),(t*.17,0,1.783),.007,'brass',5)

def theater_stage(x,y,z):
    with at(x,y,z):
        box(0,0,1.102,2.47,.145,2.24,'walnut')
        box(0,-.098,1.025,2.184,.062,1.885,'juniper')
        for i in range(7):
            star((i-3)*.292,-.148,1.399+.263*sin(i*3.53),.048,'gold')
        box(0,-.488,.066,2.804,1.118,.196,'oak')
        box(0,-.488,2.159,2.835,1.089,.194,'cream')
        for s in SIDES:
            stage_figure(-s*.431,-.525,.179,s)
            box(s*1.228,-.452,1.13,.261,1.028,2.175,'chestnut')
            for j in range(4):
                ball(s*(.99+j*.073),-.773,1.058,.1,'wine' if j%2 else 'scarlet',.122,1.1,ry=s*.079)
            box(s*1.23,-.975,1.071,.236,.256,2.233,'biscuit')
            for h in [.046,2.143]:disc(s*1.231,-1.128,h,.081,'walnut')
            swag_red(s*.513,-.863,2.159,1.033,.173)
        box(0,-1.004,.038,2.634,.184,.196,'biscuit')
        plaque(0,-1.065,2.403,['PUPPET THEATER'],2.461,.393,'oak')
        lights(0,-.861,2.029,1.683,8)
        glow(0,-1.264,1.509,1.052,2.81,'window')

def playhouse(w,d,e):
    ridge_roof(w,d,e,1.996,'terracotta','butter')
    chimney(-2.324,2.576,8.224)
    chimney(.611,2.536,7.412)
    with at(-1.712,-.888):
        box(0,.41,4.886,3.192,1.135,2.779,'butter')
        with at(0,-.151):pitched(3.282,4.358,e,2.281,'terracotta','butter',True)
        sash(0,-.185,5.241,.897,1.463,2,4,'leaf',True)
        for s in SIDES:
            box(s*.699,-.354,5.365,.088,.169,1.928,'beam')
            box(s*1.423,-.26,5.31,.145,.163,1.982,'walnut')
            swag_red(s*1.051,-.439,6.233,.701,.209)
            for i in range(4):
                f=.465+i*.273
                frond(s*f,-.232,7.937-f*1.077,.31)
        arch(0,-.339,6.323,.695,'walnut',.081)
        for z in [3.514,4.268]:box(0,-.21,z,3.271,.287,.148,'walnut')
        chain([((i-2)*.774,-.245,4.201-(i%2)*.62) for i in range(5)],.075,'walnut')
        star(0,-.313,7.621,.246,'gold')
        glow(0,-1.126,5.654,1.176,4.75,'window')
        glow(0,-1.016,7.264,1.122,3.51,'window')
    theater_stage(-2.17,-.144,.515)
    solid(-2.17,-.553,2.614,1.102)
    with at(-3.686,-.418):
        sash(0,-.186,1.759,.474,1.697,1,3)
        swag_red(0,-.419,2.724,.751,.162)
        box(0,0,3.259,1.115,1.804,.174,'slate',rx=.332)
        ball(0,0,3.344,.671,'snow',.888,.228)
        sash(0,.404,5.416,.36,.792,1,2)
    with at(2.478,-1.213):
        box(0,.644,2.779,2.929,1.435,5.534,'butter')
        solid(0,.554,2.966,1.456)
        box(0,.591,.957,3.034,1.385,1.848,'rock')
        for i in range(5):
            for j in range(7):
                X=(j-3)*.418+.083*(i%2)
                ball(X,-.129,.237+i*.338,.212,('stone','mortar','rock')[(j+i*2)%3],.096,.175,7,4)
        for i in range(21):box(0,-.102,1.954+i*.171,2.79,.104,.051,'honey')
        with at(0,-.102):pitched(2.96,4.01,5.527,1.961,'ink','butter')
        for Z in [1.889,5.493]:box(0,-.183,Z,3.049,.302,.193,'walnut')
        for s in SIDES:
            box(s*1.355,-.176,3.69,.151,.209,3.669,'walnut')
            frond(s*1.355,-.34,5.149,.289)
        sash(0,-.167,3.491,1.299,1.936,2,3,'leaf',True)
        sash(0,-.166,6.274,.415,.636,1,3,'leaf')
        sash(0,-.211,1.016,1.069,.536,3,2,'leaf')
        # Ribbed half-dome over the projecting bay.
        for i in range(13):
            a=i*pi/12
            chain([(1.025*cos(a)*cos(b),-.183-.87*sin(a)*cos(b),4.666+.853*sin(b))
                   for b in [j*pi/16 for j in range(9)]],.052,'scarlet')
        for j in range(7):
            a=j*pi/14; b=(j+1)*pi/14
            cyl(0,-.163,4.659+.873*(sin(a)+sin(b))*.5,.997*cos(a),.873*(sin(b)-sin(a)),'scarlet',28,max(.008,.997*cos(b)))
        for i in range(21):
            a=i*pi/20
            cyl(1.019*cos(a),-.179-.874*sin(a),4.537,.097,.217,'gilt',8)
        glow(0,-1.1,3.288,1.314,4.826,'window')
    # Projecting playbill clear of the entrance.
    with at(1.721,-1.997,0,-.21):
        for s in SIDES:box(s*.324,0,.639,.066,.124,1.278,'cider',rx=-.14)
        plaque(0,-.109,.877,['Punch','& Judy'],.749,.586,'cider')
        solid(0,0,.771,.402)

def tudor(w,d,e):
    # Jettied central gable and lower cross wing over the brick arcade.
    ridge_roof(w,d,e,1.936,'ink','biscuit')
    chimney(2.354,2.611,7.847)
    with at(0,-1.207):
        box(0,.684,5.019,3.262,1.449,3.325,'cream')
        with at(0,-.061):pitched(3.283,4.675,6.629,2.026,'ink','cream')
        for Z in [3.526,5.084,6.581,7.811]:
            box(0,-.143,Z,3.36 if Z<7 else 1.384,.225,.168,'walnut')
        for s in SIDES:
            box(s*1.517,-.159,5.03,.206,.229,3.097,'walnut')
            box(s*.763,-.165,5.056,.124,.223,3.151,'walnut')
            beam((s*.801,-.164,5.14),(s*1.507,-.164,6.378),.136,'walnut')
            box(s*.502,-.163,7.174,.137,.203,1.105,'walnut')
            box(s*1.135,.529,1.733,.334,1.36,3.442,'biscuit')
            box(s*1.135,-.14,1.733,.187,.199,3.442,'walnut')
            box(s*1.135,-.167,.243,.414,.433,.461,'rock')
            solid(s*1.135,.499,.39,1.451)
            swag_red(s*.621,-.339,3.434,1.226,.266)
            box(s*1.134,-.258,1.983,.268,.293,.473,'lamp')
            for h in [1.74,2.239]:box(s*1.134,-.268,h,.339,.365,.098,'iron')
            glow(s*1.134,-.672,2.084,1.339,3.77)
        archway(0,-.096,2.324,1.028,'chestnut')
        for z in [4.295,5.851]:sash(0,-.193,z,1.083,1.156,3,3,'walnut')
        sash(0,-.131,7.204,.429,.718,1,2,'walnut')
        garland(0,-.543,3.957,1.499,.131)
        bow(0,-.418,3.412,.267)
        glow(0,-1.225,5.221,1.397,4.556,'window')
    with at(-2.641,-.831):
        box(0,.473,4.26,2.579,1.139,1.931,'cream')
        with at(0,-.11):pitched(2.552,3.076,5.197,1.561,'ink','cream')
        for z in [3.318,5.237]:box(0,-.227,z,2.691,.221,.17,'walnut')
        for s in SIDES:
            for u in [.654,1.174]:box(s*u,-.217,4.291,.12,.159,1.975,'walnut')
            beam((s*1.124,-.214,5.218),(0,-.214,6.556),.117,'walnut')
            brick_post(s*.961,-.112,.11,3.122,.361)
            solid(s*.961,-.13,.412,.486)
        archway(0,-.168,2.211,.938,'brick')
        sash(0,-.229,4.341,.848,1.167,2,3,'walnut')
        garland(0,-.542,3.679,1.05,.079)
        sash(0,.833,1.872,1.198,1.54,2,3,'leaf')
        glow(0,-.233,1.681,1.289,4.478,'window')
    plaque(-1.624,-1.428,1.741,list('WICKETS'),.489,1.987,'leaf')
    with at(2.704,-.418):
        box(0,.276,1.821,2.465,1.027,3.521,'biscuit')
        solid(0,.212,2.492,1.19)
        sash(0,-.248,1.868,1.89,1.74,3,3,'walnut')
        box(0,-.684,1.153,2.118,.444,.095,'walnut')
        for i in range(3):
            X=(i-1)*.562
            cyl(X,-.715,1.309,.183,.197,'porcelain',16)
            ball(X,-.715,1.435,.172,('pink','ivory','cocoa')[i],h=.098)
            ball(X,-.715,1.547,.055,'ruby')
        box(0,-.427,3.457,2.669,1.315,.16,'chestnut',rx=.327)
        ball(0,-.408,3.591,1.226,'snow',.645,.162)
        swag_red(0,-.716,2.991,2.216,.211)
        plaque(.088,.053,4.721,['Fine Food','& Lodging'],1.758,1.116)
        glow(0,-1.011,2.085,1.41,4.721,'window')
    little_pine(1.553,-1.422,1.595)

# The station has a pedestrian entrance and a separate two-leaf engine bay.
station_entry=-1.98
bay_center=1.30
bay_half=1.66
mat('engine_red','ed1233',.54,.12,.27)
mat('clapboard','edbc85')
mat('shingle','55232a')

def station_front(w,e):
    # Build masonry only between and above the openings.
    for lo,hi in [(-w/2,station_entry-.85),(station_entry+.85,bay_center-bay_half),
                  (bay_center+bay_half,w/2)]:
        x=(lo+hi)/2
        box(x,.12,e/2,hi-lo,.24,e,'cream')
        solid(x,-.04,hi-lo,.72)
    for x,width,lintel in [(station_entry,1.7,2.52),(bay_center,2*bay_half,3.33)]:
        box(x,.12,(e+lintel)/2,width,.24,e-lintel,'cream')
    for j in range(17):
        box((j-8)*.463,-.39,.054,.457,.95,.113,('rock','stone','rock')[j%3])
    for s in SIDES:
        x=s*(w/2-.29)
        box(x,-.093,2.36,.73,.716,4.58,'cream')
        for z,h in [(1.56,2.52),(3.99,.866)]:
            box(x,-.469,z,.512,.063,h,'clapboard')
            box(x,-.509,z,.43,.055,h-.107,'ivory')
            box(x+.383*s,-.112,z,.055,.471,h,'biscuit')
        for z,h,m in [(.214,.264,'biscuit'),(2.99,.1,'walnut'),(3.22,.36,'plaster'),
                      (3.426,.124,'walnut'),(4.516,.152,'wood')]:
            box(x,-.099,z,.84,.831,h,m)
        box(x,-.129,5.494,.243,.43,1.883,'walnut')
    box(-.745,-.145,1.784,.617,.506,3.366,'plaster')
    box(-.745,-.41,1.76,.364,.078,3.206,'ivory')
    box(0,-.168,3.439,w+.14,.638,.181,'beam')
    flush('Firehouse • stone gateposts',.018)
    with at(station_entry,0):
        door('Firehouse','cider')
    for s in SIDES:
        # Pivots at the jambs. Each leaf swings into the clear floor area.
        with at(bay_center+s*bay_half/2,.12):
            box(0,0,1.696,bay_half-.012,.163,3.237,'cherry')
            for j in range(6):
                box((j-2.5)*.268,-.092,1.102,.259,.061,1.95,'engine_red')
            for t in SIDES:
                box(.737*t,-.134,1.71,.154,.124,3.185,'ruby')
                box(.737*t,.104,1.71,.136,.068,3.185,'wood')
            for z in [.203,2.002,3.198]:
                box(0,-.127,z,1.614,.113,.162,'scarlet')
                box(0,.116,z,1.614,.104,.144,'oak')
            for face in SIDES:
                box(0,face*.109,2.588,1.347,.079,1.039,'walnut')
                for i in range(3):
                    for j in range(2):
                        box((i-1)*.417,face*.155,2.362+j*.449,.366,.038,.404,
                            'pane' if (i+j)%2 else 'window')
                tube((-.734*s,face*.208,1.835),(.643*s,face*.208,.526),.064,'iron',8)
                for x,z in [(-.695,1.798),(.603,.571)]:
                    disc(x*s,face*.209,z,.12,'iron',.085)
                    disc(x*s,face*.262,z,.047,'brass')
                tube((-.539*s,.23*face,1.169),(-.539*s,.23*face,1.538),.044,'iron')
                for z in [1.169,1.538]:ball(-.539*s,.212*face,z,.063,'gold')
            flush('Engine_L' if s<0 else 'Engine_R',0,pos(s*bay_half/2,0,0))
    meta['engine_bay']=['Engine_L',*pos(bay_center,.12,0)[:2],angle(),'Engine_R',bay_half]

def fire_station(w,d,e):
    # The upper story is painted siding with black cornices and twin enamel signs.
    rise=3.38
    pitched(w,d,e,rise,'shingle','biscuit',False,'walnut')
    for j in range(31):
        z=3.512+j*.195
        width=7.093 if z<e else 7.6*(1-(z-e)/rise)
        box(0,-.128,z,width,.19,.187,'clapboard' if j%3 else 'biscuit',rx=.088)
    for z,width,depth,h,m in [(4.643,7.99,.94,.183,'walnut'),(4.76,7.78,.835,.086,'oak'),
                               (6.218,7.566,.524,.159,'beam')]:
        box(0,-.205,z,width,depth,h,m)
    for s in SIDES:
        ball(3.176*s,-.43,4.792,.782,'snow',.358,.142)
        X=s*2.465
        disc(X,-.365,5.363,.231,'walnut')
        ring(X,-.422,5.363,.184,.03,'brass')
        for j in range(8):
            a=j*pi/4
            tube((X,-.447,5.363),(X+.184*cos(a),-.447,5.363+.184*sin(a)),.018,'brass')
        disc(X,-.46,5.363,.049,'gold')
        disc(X+s*.382,-.293,5.363,.073,'gold')
    for z,words,width in [(5.372,'FIRE STATION',4.226),(4.038,'CAROLTON VILLAGE',4.886)]:
        box(0,-.296,z,width+.233,.26,.846,'iron')
        box(0,-.443,z,width,.064,.655,'porcelain')
        label(0,-.49,z,words,width-.339,.408,'walnut')
    for x in [-3.47,-1.48,.67,3.45]:bow(x,-.54,3.468,.231)
    # High arched light framed by two forked braces and snowy verge boards.
    sash(0,-.227,7.282,1.082,1.396,2,3,'leaf',True,'ivory')
    arch(0,-.509,7.98,.687,'cream',.126)
    for j in range(13):
        a=(j+.5)*pi/13
        box(.703*cos(a),-.57,7.98+.703*sin(a),.257,.211,.134,'plaster',-a)
    for s in SIDES:
        x=s*1.38
        box(x,-.319,7.328,.141,.159,2.203,'beam')
        for t in SIDES:beam((x,-.304,6.951),(x+t*.654,-.304,7.789),.116,'beam')
        a=atan2(rise,w/2)
        box(s*w/4,-.516,e+rise/2+.098,5.621,.424,.224,'mortar',s*a)
        box(s*w/4,-.549,e+rise/2+.22,5.652,.469,.118,'snow',s*a)
        for j in range(10):
            u=j*.103
            ball(s*(u*w/2+.113),.342+.067*sin(j),e+rise*(1-u)+.139,
                 .66,'snow',.904-.517*u,.178,12,6,s*a)
    # Small dark-roofed tower offset to the left, behind the front gable.
    with at(-1.87,1.636):
        box(0,0,9.015,1.65,1.825,3.68,'clapboard')
        for j in range(12):
            box(0,0,8.492+j*.194,1.698,1.881,.176,'biscuit' if j%3==0 else 'clapboard')
        for s,t in corners:
            box(s*.788,t*.899,9.338,.168,.155,3.098,'walnut')
        for a,depth in [(0,.94),(pi,.94),(pi/2,.85),(-pi/2,.85)]:
            with at(a=a):sash(0,-depth,9.898,.445,.784,1,2,'walnut',True,'leaf','apricot')
        box(0,0,10.776,1.946,2.18,.168,'wood')
        with at(0,-.968):pitched(1.951,1.936,10.876,.856,'walnut','clapboard',False)
        ball(.197,.192,11.757,.411,'snow',.911,.115)
    # Smoke comes from a short flue at the rear of the station.
    chimney(-1.62,d-.865,8.448)
    glow(station_entry,-1.177,2.558,1.359,4.49,'window')
    glow(bay_center,-1.228,2.557,1.68,4.61,'window')
    glow(0,-1.201,6.268,1.291,4.706,'window')
    # The long face of the station, with two shuttered dormers and raised annex.
    for s in SIDES:
        with at(s*w/2,d/2,0,s*pi/2):
            for t in SIDES:
                X=t*1.471
                box(X,.961,7.391,1.641,1.989,1.272,'biscuit')
                sash(X,-.103,7.461,.59,.806,2,2,'leaf')
                for u in SIDES:box(X+u*.556,-.181,7.479,.323,.169,1.087,'leaf')
                box(X,.706,8.165,1.892,2.239,.189,'walnut',rx=.236)
                for j in range(7):
                    box(X,-.277+.334*j,8.077+.079*j,1.94,.352,.111,'beam',rx=.304)
                ball(X,.775,8.506,.873,'snow',.598,.126)
            if s<0:continue
            for j in range(10):
                for i in range(7):
                    box(-3.01+i*.554+.136*(j%2),-.051,.179+j*.313,.532,.136,.287,
                        ('rock','stone','rock','mortar')[(j+3*i)%4])
            box(1.963,-.638,2.329,2.596,1.68,4.489,'chestnut')
            solid(1.963,-.742,2.713,1.719)
            for i in range(12):
                box(1.382,-1.496,1.831+i*.209,1.051,.107,.191,'cider')
            for i in range(5):
                for j in range(5):
                    box(.936+j*.521,-1.498,i*.307+.168,.493,.123,.282,'rock' if (j+i)%2 else 'stone')
            sash(2.523,-1.471,3.02,.881,1.625,2,3,'walnut')
            box(1.96,-.722,4.742,3.124,2.16,.232,'ink',rx=.358)
            for j in range(12):box(.536+j*.258,-.738,4.851,.063,2.188,.083,'slate',rx=.358)
            ball(1.72,-.481,5.047,1.321,'snow',.54,.259)
            for j in range(8):
                h=1.6*min(j+1,6)/6
                box(-1.499+.291*j,-.681,h/2,.295,1.217,h,'stone')
                box(-1.499+.291*j,-.681,h,.316,1.237,.061,'snow')
            solid(-.466,-.678,2.344,1.221)
            with at(.674,-.687,0,-pi/2):
                box(0,-.067,2.584,.966,.094,2.054,'cream')
                sash(0,-.139,2.932,.473,.975,2,3)
            glow(.187,-2.095,3.176,1.697,4.396)
    little_pine(4.341,-.096,2.067)
    for j in range(12):
        a=j*2.4
        r=.477-j*.027
        ball(4.341+r*cos(a),-.096+r*sin(a),.446+.117*j,.061,'gold' if j%2 else 'ruby')

def stage_room(d):
    with at(0,d-.311):
        theater_stage(0,0,.729)
        box(0,-.521,.436,3.86,1.363,.716,'oak')
        solid(0,-.521,3.86,1.363)
        for s in SIDES:
            for j in range(8):
                ball(s*(1.579+.298*j),-.324,1.762,.281,'cranberry' if j%2 else 'wine',.288,1.792)
            swag_red(s*1.798,-.688,3.461,3.542,.309)
            for j in range(3):bench(s*2.349,-2.35-j*1.349,pi,'chestnut')
    glow(0,d-2.098,2.797,2.245,4.327,'inside')

def brewing(X):
    barrel(X,2.274,.11,.795,1.394)
    solid(X,2.274,1.653,1.66)
    cyl(X,4.297,1.031,.873,1.676,'copper',24)
    ball(X,4.297,1.861,.87,'copper',.872,.577,24,9)
    for Z in [.314,1.692]:cyl(X,4.297,Z,.911,.149,'gold',24)
    chain([(X,4.297,2.253),(X,4.297,2.886),(X,2.274,2.886),(X,2.274,2.246)],.109,'brass',12)
    solid(X,4.297,1.774,1.774)
    disc(X,3.398,1.241,.219,'gold')
    disc(X,3.351,1.241,.169,'porcelain')
    box(X,3.294,1.289,.021,.025,.164,'walnut',.625)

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
            if key=='Florist':
                for X in [-.55,0,.55]:plant(X,0,z+.055,.187)
            elif key=='Firehouse':
                for X in [-.53,0,.53]:
                    cyl(X,0,z+.098,.23,.076,'iron')
                    ball(X,0,z+.213,.208,'ruby',.219,.178)
                    star(X,-.21,z+.21,.089,'gold')
            elif key=='Inn' or key=='BrewHouse':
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
        if key=='Florist' and s==-1:continue
        box(s*(w/2-.264),d/2,.56,.095,d-.37,.91,'wood')
        box(s*(w/2-.315),d/2,1.018,.16,d-.37,.105,'cider')
    for u,c,z in [(0,'wine',.125),(.12,'gold',.134),(.186,'cranberry',.14),(.291,'wine',.147)]:
        box(0,d*.432,z,2.34-u,d*.615-u,.012,c)
    for s in [-1,1]:
        for i in range(15):box(s*.886,d*(.174+.037*i),.163,.091,.091,.009,'cream',rz=.785)
    for y in ([d*.32] if key=='Theater' else [d*.32,d*.683]):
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
    elif key=='Theater':stage_room(d)
    else:
        hearth(d)
        for s in [-1,1]:
            shelf(s*(w/2-1.367),d-.708,key)
            X=s*(w/2-1.416)
            if key=='BrewHouse':
                brewing(X)
            elif key=='Firehouse':
                if s==-1:
                    cyl(X,4.211,1.87,.095,3.67,'gold')
                    solid(X,4.211,.26,.26)
                    for i in range(5):cyl(X,4.211,.236+i*.162,.64,.152,'wine',18)
                else:
                    for u in [-.38,.38]:box(X+u,3.4,1.733,.098,.125,3.41,'oak',rx=-.213)
                    for i in range(9):box(X,3.08+.079*i,.284+i*.354,.89,.12,.084,'brass')
                    solid(X,3.4,1,.89)
            else:
                if key=='Florist' and s==-1:continue
                table(X,3.87,key)
                if key=='School':table(X,1.855,key)
                elif key=='Inn':bench(X,2.58,pi)
                elif key=='Florist':plant(X,1.75,.119,.474);solid(X,1.75,.96,.96)

        if key=='School':
            with at(-w/2+.27,3.457,2.29,-pi/2):
                box(0,0,0,2.956,.129,1.638,'oak')
                box(0,-.075,0,2.797,.058,1.49,'fir')
                label(0,-.116,.18,'Merry Christmas',2.444,.393,'ivory')
                for i in [-1,0,1]:star(i*.48,-.143,-.297,.148,'ivory')
    flush(key+' • interior')

# Netties Nursery. The front door is the origin. The glasshouse shares the
# left wall of the shop and has a clear aisle through to the potting benches.
mat('rose','e82956',.24)
mat('bract','ba0c32',.22)
mat('canopy','145640')
mat('bottle','124334')
mat('nursery glass','a5dfef',0,0,.51)
glass=M['nursery glass']
glass_bs=next(n for n in glass.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
glass_bs.inputs['Alpha'].default_value=.09
glass_bs.inputs['Specular IOR Level'].default_value=.18
glass.surface_render_method='BLENDED'
glass.use_backface_culling=False

def poinsettia(x,y,z,r,shade='rose'):
    # A folded midrib gives each bract two differently lit facets.
    for layer,(length,width,drop,n) in enumerate([(1.29,.331,-.47,8),(1,.261,-.19,8),(.647,.19,.16,6)]):
        for j in range(n):
            a=tau*j/n+layer*.46+x*3.5
            c=shade if layer else ('pine','leaf','spruce')[j%3]
            if layer==1 and j%3==1:c='bract'
            pts=[]
            for u,v,h in [(0,0,0),(.46,-width,.063),(1,0,drop+.11*sin(4*a)),(.46,width,.063),(.49,0,.204)]:
                pts.append((x+r*(length*u*cos(a)-v*sin(a)),y+r*(length*u*sin(a)+v*cos(a)),z+r*(h+.101*layer)))
            push(pts,[(k,(k+1)%4,4) for k in range(4)],c)
    for j in range(3):
        ball(x+r*.126*cos(j*tau/3),y+r*.126*sin(j*tau/3),z+r*.331,r*.094,'gold',n=6,l=4)

def flowerpot(x,y,z,r,shade='rose'):
    cyl(x,y,z+.645*r,r*.681,r*1.29,'clay',10,.961*r)
    cyl(x,y,z+1.19*r,1.025*r,r*.273,'terracotta')
    cyl(x,y,z+1.33*r,.93*r,.062*r,'walnut')
    for j in range(6):
        a=j*tau/6+x
        X,Y=x+r*.932*cos(a),y+r*.932*sin(a)
        H=z+r*(2.017+.25*cos(a*3))
        tube((x,y,z+1.21*r),(X,Y,H),.055*r,'leaf',5)
        ball(x+.61*(X-x),y+.61*(Y-y),z+1.63*r,.673*r,'canopy',.59*r,.496*r,n=7,l=4)
        poinsettia(X,Y,H,r*.714,shade)
    poinsettia(x,y,z+2.415*r,r*.96,shade)

def glasshouse():
    # A half hip closes the clipped end of the greenhouse. Each glazing bar
    # follows one join between panels, including the two corner diagonals.
    X=-1.39
    meta['greenhouse']=[*pos(-3.91,0,0)[:2],angle(),5.04,4.62]
    west=-6.43
    corners=[(X,0),(-5.32,0),(west,1.11),(west,3.51),(-5.32,4.62),(X,4.62)]
    ridge=[(X,2.31),(-4.97,2.31),(-4.97,2.31),(-4.97,2.31),(-4.97,2.31),(X,2.31)]
    pane_faces=[]
    def bar(p,q,size=.035):
        tube(p,q,size,'iron',8)
    for i,n in enumerate([3,1,2,1,3]):
        p,q=corners[i:i+2]
        dx,dy=p[0]-q[0],p[1]-q[1]
        length=math.hypot(dx,dy)
        with at((p[0]+q[0])/2,(p[1]+q[1])/2,0,atan2(dy,dx)):
            box(0,0,.584,length,.241,1.17,'rock')
            solid(0,0,length+.076,.32)
            for j in range(3):
                count=round(length/.493)
                for k in range(count):
                    box(length*((k+.5)/count-.5),-.11,.226+j*.323,length/count-.018,.097,.296,
                        ('mortar','stone','rock')[(j+2*k)%3])
            for z,h,c in [(.093,.161,'rock'),(1.053,.131,'wood'),(1.196,.147,'chestnut'),(1.28,.044,'gold')]:
                box(0,0,z,length+.087,.346,h,c)
            if i in (0,1,4):garland(0,-.209,.996,length-.152,.157)
        for z in [1.326,2.544,3.796]:
            bar((*p,z),(*q,z),.06 if z!=2.544 else .033)
        for j in range(n+1):
            t=j/n
            P=tuple(p[k]*(1-t)+q[k]*t for k in (0,1))
            R=tuple(ridge[i][k]*(1-t)+ridge[i+1][k]*t for k in (0,1))
            bar((*P,1.29),(*P,3.796),.058 if j in (0,n) else .029)
            bar((*P,3.796),(*R,5.325),.053 if j in (0,n) else .03)
        pane_faces.append([(*q,1.286),(*p,1.286),(*p,3.796),(*q,3.796)])
        panel=[(*q,3.796),(*p,3.796),(*ridge[i],5.325)]
        if ridge[i]!=ridge[i+1]:panel.append((*ridge[i+1],5.325))
        pane_faces.append(panel)
    bar((-5,2.31,5.325),(X,2.31,5.325),.079)
    for s in SIDES:
        bar((X,2.31,5.325),(X,2.31+s*2.31,3.796),.081)
    for j in range(13):
        y=.185+j*.354
        left=west+max(0,1.11-y,y-3.51)
        box((left+X)/2,y,.072,X-left,.351,.09,'oak' if j%2 else 'cider')
    flush('Florist • iron conservatory')
    for panel in pane_faces:push(panel,[tuple(range(len(panel)))],'nursery glass')
    flush('Florist • clear panes')
    # Stepped benches, leaving the middle free for walking.
    for y in [.579,4.043]:
        solid(-3.504,y,3.824,.912)
        for x in [-5.176,-1.847]:
            for t in SIDES:box(x,y+t*.306,.878,.121,.114,1.617,'wood')
        for z in [.476,1.659]:
            box(-3.51,y,z,3.85,.933,.128,'cider')
            box(-3.51,y-.465,z,3.869,.063,.094,'brass')
        for j in range(4):
            x=-4.923+j*.93
            flowerpot(x,y,1.73,.329,'rose' if j%2 else 'scarlet')
            flowerpot(x,y,.547,.259,'ivory')
    solid(-5.904,2.31,.826,2.357)
    box(-5.904,2.31,.83,.806,2.29,1.469,'wood')
    for i in range(3):
        y=1.551+i*.756
        flowerpot(-5.907,y,1.565,.281,'rose')
        box(-5.474,y,.833,.094,.694,1.278,'cider')
        box(-5.42,y,.833,.043,.568,1.151,'chestnut')
        ball(-5.363,y,1.274,.064,'gold')
    for z,w,c in [(.131,1.188,'leaf'),(.139,1.073,'gold'),(.147,.987,'canopy')]:
        box(-3.556,2.296,z,3.503,w,.013,c)
    for i in range(11):
        box(-5.061+i*.301,2.296,.161,.104,.104,.01,'ivory',rz=pi/4)
    for x in [-4.792,-2.645]:
        cyl(x,2.31,4.845,.026,.96,'iron')
        cyl(x,2.31,4.28,.253,.235,'canopy',12,.068)
        ball(x,2.31,4.098,.126,'lamp',h=.175)
        glow(x,2.31,3.647,3.778,5.047,'inside')
    glow(-4.326,2.21,1.364,1.497,3.661,'lantern')
    glow(-3.832,-.411,2.96,2.179,4.269,'window')
    flush('Florist • poinsettia benches')

def nursery_canopy():
    for j in range(11):
        c='canopy' if j%2==0 else 'ivory'
        verts=[];faces=[]
        for row in range(8):
            b=.044+row*.201
            for k in range(5):
                a=pi*(j+k/4)/11
                f=sin(b)*(1+.053*sin(k*pi/4))
                verts.append((1.276*f*cos(a),-.316-1.309*f*sin(a),2.786+.848*cos(b)))
                if k*row:
                    v=row*5+k
                    faces.append((v-6,v-1,v,v-5))
        for k in range(5):
            x,y,z=verts[35+k]
            verts.append((x,y,z-.124-.139*sin(pi*k/4)))
            if k:faces.append((34+k,39+k,40+k,35+k))
        push(verts,[f[::-1] for f in faces],c,True)
        chain(verts[40:],.021,'gold')
    for s in SIDES:
        x=s*1.057
        box(x,-.378,2.131,.168,.534,.086,'iron')
        cyl(x,-.673,1.956,.129,.311,'lamp',6,.174)
        cyl(x,-.673,2.151,.226,.163,'iron',6,.068)
        cyl(x,-.673,1.769,.163,.096,'iron',6)
        for j in range(4):
            a=j*pi/2
            tube((x+.132*cos(a),-.673+.132*sin(a),1.798),(x+.176*cos(a),-.673+.176*sin(a),2.105),.016,'walnut',6)

def florist_bay():
    with at(2.081,0):
        outline=[(-.957,.03),(-.957,-.51),(-.527,-1.03),(.527,-1.03),(.957,-.51),(.957,.03)]
        solid(0,-.488,1.798,1.025)
        for z,h,m in [(.058,.711,'wood'),(.711,.118,'brass'),(2.913,.154,'beam')]:
            push([(x,y,z+t) for t in (0,h) for x,y in outline],
                 [tuple(range(5,-1,-1)),tuple(range(6,12))]+[(i,(i+1)%6,6+(i+1)%6,i+6) for i in range(6)],m)
        for i in range(5):
            p,q=outline[i:i+2]
            dx,dy=q[0]-p[0],q[1]-p[1]
            with at((p[0]+q[0])/2,(p[1]+q[1])/2,0,atan2(dy,dx)):
                w=math.hypot(dx,dy)
                box(0,0,1.858,w,.132,2.223,'bottle')
                box(0,-.077,.409,w-.099,.049,.477,'cider')
                for j in range(4):
                    for k in range(2 if i==2 else 1):
                        pane=(w-.145)/(2 if i==2 else 1)
                        box((k-.5)*pane if i==2 else 0,-.079,1.144+j*.476,pane-.038,.043,.44,
                            'pane' if (j+k)%2 else 'apricot')
                box(-w/2,-.073,1.853,.098,.076,2.114,'walnut')
            def hood(t,P):
                return (P[0]*(1.14-.54*t),P[1]*(1.127-.887*t),3.047+t*.509)
            push([hood(0,p),hood(0,q),hood(1,q),hood(1,p)],[(0,1,2,3)],'russet' if i%2 else 'brick')
            tube(hood(0,p),hood(1,p),.047,'copper')
            tube(hood(0,p),hood(0,q),.064,'walnut')
        ball(.235,-.376,3.511,.55,'snow',.307,.094)
        glow(0,-1.301,1.88,1.71,3.528,'window')

def nursery_sign():
    with at(.831,-.381,5.227):
        for j,(c,pad) in enumerate([('walnut',.198),('brass',.095),('porcelain',0)]):
            y=-.068*j
            box(0,y,0,2.866+pad,.151,1.636+pad,c)
            disc(0,y,.646,.572+pad/2,c,.151)
        for i in [-1,0,1]:
            ball(i*.211,-.229,.961-.072*abs(i),.059,'bottle',.025,.136,ry=i*.611)
        label(0,-.232,.459,'NETTIES',2.421,.344,'walnut')
        label(0,-.232,.033,'NURSERY',2.45,.346,'walnut')
        label(0,-.232,-.462,'Fresh Cut Flowers',2.468,.226,'walnut')
        for s,t in corners:disc(1.321*s,-.227,.711*t,.038,'gold')
        swag_red(0,-.286,1.433,3.055,.153)
        for s in SIDES:
            bow(s*1.534,-.344,1.31,.27)
            ball(s*1.61,-.29,1.029,.127,'scarlet',.124,.316,ry=s*.277)

def flower_cart():
    with at(2.615,-3.272,0,-.211):
        solid(.141,0,2.445,1.357)
        tube((-.102,-.706,.566),(-.102,.706,.566),.078,'iron')
        for s in SIDES:
            y=.631*s
            ring(-.102,y,.577,.547,.043,'iron')
            ring(-.102,y,.577,.502,.024,'brass')
            disc(-.102,y,.577,.098,'brass',.169)
            for j in range(16):
                a=j*pi/8
                tube((-.102,y,.577),(-.102+.519*cos(a),y,.577+.519*sin(a)),.014,'oak',5)
            tube((.661,s*.476,.711),(.769,s*.476,.058),.052,'wood')
            beam((.61,.391*s,.748),(1.493,.391*s,1.742),.084,'oak')
            ball(1.481,.391*s,1.733,.081,'brass')
            for j in range(12):
                box((j-5.5)*.154,.516*s,.933,.146,.083,.474,'cider' if j%3 else 'oak')
            for z in [.722,1.157]:box(0,.53*s,z,1.947,.093,.068,'wood')
            box(s*.91,0,.944,.12,1.065,.486,'chestnut')
        box(0,0,.744,1.817,.987,.164,'wood')
        for i in range(3):
            for j in range(2):
                x=(i-1)*.567; y=(j-.5)*.488
                ball(x,y,1.216,.396,'leaf',.316,.213)
                poinsettia(x,y,1.439+.037*cos(3*i+j),.336,'scarlet' if (i+j)%2 else 'rose')
                poinsettia(x+.181,y-.187,1.327,.252)
        with at(.927,-.621,1.269,-.236,tilt=.249):
            box(0,0,0,.816,.073,.415,'wood')
            box(0,-.051,0,.756,.054,.354,'ivory')
            label(0,-.089,0,'$2.50',.694,.264,'walnut')
        cyl(-1.225,0,.261,.218,.467,'brass',12,.281)
        cyl(-1.225,0,.499,.289,.037,'gold')
        cyl(-1.225,0,.519,.25,.023,'ice')
        arch(-1.225,0,.511,.263,'iron',.021)
        glow(-.41,-.781,2.08,.791,3.079,'lantern')

def nursery(d):
    # Tall principal gable, lower east wing, and a connecting arch to the glasshouse.
    left,right=-1.39,5.05
    mid=.83
    w=right-left
    for lo,hi in [(left,-.85),(.85,right)]:
        box((lo+hi)/2,.12,3.081,hi-lo,.24,6.162,'plaster')
        solid((lo+hi)/2,.08,hi-lo,.53)
    box(0,.12,4.355,1.703,.24,3.666,'plaster')
    box(mid,.12,6.989,4.44,.24,1.959,'biscuit')
    box((left+right)/2,d-.12,3.067,w,.24,6.134,'plaster')
    solid((left+right)/2,d-.12,w,.401)
    box(mid,d-.12,6.99,4.44,.24,1.966,'biscuit')
    box(right-.12,d/2,3.067,.24,d,6.134,'plaster')
    solid(right-.12,d/2,.438,d)
    box(2.93,d/2,6.986,.24,d,1.963,'biscuit')
    # A full-height opening below the connecting arch, without a hidden wall.
    with at(left+.12,0,0,-pi/2):
        for lo,hi in [(0,1.972),(3.953,d)]:
            box(-(lo+hi)/2,0,1.431,hi-lo,.24,2.862,'cream')
            solid(-(lo+hi)/2,0,hi-lo,.313)
        box(-d/2,0,5.391,d,.24,5.136,'cream')
        for s in SIDES:
            with at(-2.962,.127*s,0,0 if s==1 else pi):
                archway(0,0,1.959,.961,'wood')
                box(0,0,2.973,2.314,.229,.147,'oak')
            sash(-3.126 if s==1 else -5.63,-.121,6.387,.931,1.13,2,2,'leaf',True)
    with at(right,d/2,0,pi/2):
        for t in SIDES:
            for z in [1.966,4.458]:sash(t*1.48,0,z,1.095,1.411,2,3,'leaf',z>3)
    with at(1.83,d,0,pi):
        for x in [-2.038,0,2.038]:sash(x,0,4.733,1.033,1.266)
    flush('Florist • connecting arch and walls',.012)
    door('Florist','walnut')
    nursery_canopy()
    florist_bay()
    with at(mid,0):
        pitched(4.44,d,7.895,2.062,'ink','biscuit',True,'walnut')
        for i in range(21):
            z=3.668+i*.21
            box(0,-.082,z,4.359,.134,.203,'biscuit' if i%3 else 'clapboard')
        for z,h,m in [(3.672,.208,'oak'),(3.833,.082,'brass'),(6.551,.186,'walnut'),(6.691,.072,'brass')]:
            box(0,-.188,z,4.573,.339,h,m)
        for s in SIDES:
            brick_post(s*2.107,-.137,.045,3.574,.22)
            for x in [1.72,2.076]:
                box(x*s,-.225,5.184,.168,.23,2.823,'wood')
                for z in [3.898,6.355]:
                    box(x*s,-.249,z,.271,.316,.161,'brass')
                    box(x*s,-.249,z+.134,.239,.276,.089,'walnut')
            for j in range(8):disc(s*1.898,-.228,4.257+.247*j,.082,'gold')
            box(2.06*s,-.219,7.167,.199,.298,1.186,'walnut')
            box(s*1.171,-.165,7.536,.612,.128,1.722,'oak')
            for i in range(5):box(s*(.927+i*.119),-.246,7.528,.053,.081,1.626,'cider')
            swag_red(s*1.372,-.368,8.366,1.293,.429)
            beam((0,-.55,9.864),(s*2.33,-.55,7.698),.286,'cider')
            for j in range(7):
                x=.299+j*.296
                ring(s*x,-.742,9.784-.928*x,.112,.026,'chestnut')
                disc(s*x,-.747,9.784-.928*x,.057,'gold')
            box(.733*s,-.211,7.595,.143,.228,1.889,'walnut')
        sash(0,-.21,7.587,1.156,1.601,2,3,'leaf',True,'ivory')
        for s in SIDES:
            chain([(0,-.51,9.376),(.403*s,-.51,8.945),(.84*s,-.51,8.806),(1.521*s,-.51,8.277)],.099,'cherry')
        bow(0,-.561,9.289,.195)
        glow(0,-1.081,7.671,1.269,4.628,'window')
        glow(0,-1.21,5.018,1.371,4.266,'window')
    nursery_sign()
    # Four dark chimney pots at the high ridge and a smaller stack on the wing.
    with at(.8,4.936):
        brick_post(0,0,8.511,2.472,.971)
        box(0,0,10.924,1.261,1.222,.236,'walnut')
        for s,t in corners:
            cyl(s*.246,t*.246,11.502,.208,1.107,'ink')
            cyl(s*.246,t*.246,12.026,.246,.188,'iron')
            cyl(s*.246,t*.246,11.871,.219,.069,'gold')
        meta['smoke'].append(pos(0,0,12.102))
    with at(4.039,0):
        # Hipped terracotta roof with dark fascia around the lower wing.
        for j in range(11):
            t=j/11; u=(j+1)/11
            push([(x,y,6.175+f*1.279) for f in (t,u) for x,y in
                [(-1.458+f*.927,-.411+f*1.398),(1.314-f*1.199,-.411+f*1.398),
                 (1.314-f*1.199,d+.291-f*1.198),(-1.458+f*.927,d+.291-f*1.198)]],
                 cube_faces,'terracotta' if j%3 else 'russet')
        # Long drifts follow the roof pitch and taper towards the ridge.
        for x,t,span,width in [(-.263,.546,1.106,.427),(.194,.307,.709,.311),
                                (.511,.139,.364,.233),(-.637,.223,.49,.316)]:
            with at(x,-.41+1.399*t,6.221+1.278*t,pi/2):
                ball(0,0,0,span,'snow',width,.118,16,7,-.741)
        box(.131,4.329,7.72,.567,.631,2.187,'stone')
        box(.131,4.329,8.779,.828,.887,.238,'brass')
        for z in [3.118,3.35,6.131]:box(-.014,d/2,z,2.51,d+.771,.173,'walnut')
        for i in range(5):
            for j in range(5):box(-.81+.392*i,-.099,.229+.277*j,.378,.221,.264,
                                   ('stone','mortar','rock')[(i+2*j)%3])
        box(.934,-.122,3.011,.186,.314,6.02,'wood')
        sash(0,-.116,2.072,1.023,1.144,2,2,'walnut')
        sash(0,-.135,4.514,1.014,1.204,2,2,'leaf',True)
        box(0,-.392,3.865,1.297,.529,.247,'leaf')
        for j in range(4):poinsettia(-.478+j*.316,-.406,4.01,.193,'ivory')
        swag_red(0,-.471,3.037,1.873,.171)
        glow(0,-1.069,2.049,1.239,3.809,'window')
    glow(0,-1.771,2.342,2.181,4.647)
    glow(-2.855,-3.452,2.873,1.226,4.311,'lantern')
    flush('Florist • gable, bay and striped silk')
    glasshouse()
    flower_cart()
    flush('Florist • flower cart')
    with at((left+right)/2,0):
        room('Florist',w,d,6.125,False)

def house(key,title,x,y,a,w,d,wall,paint,tiles):
    collection(key)
    church=key=='Chapel'
    e=7.46 if church else 6.25
    if key=='Florist':
        with at(x,y,0,a):
            meta['houses'].append([*pos(1.83,0,0)[:2],a,6.44,d])
            nursery(d)
        return
    meta['houses'].append([x,y,a,w,d])
    with at(x,y,0,a):
        for s in [-1,1]:
            box(s*(w/2-.12),d/2,e/2,.24,d,e,wall)
            solid(s*(w/2-.12),d/2,.44,d)
            if key=='Firehouse':continue
            X=s*(w/4+.425)
            box(X,.12,e/2,w/2-.85,.24,e,wall)
            solid(X,.08,w/2-.85,.56)
            box(X,-.083,.337,w/2-.85,.32,.659,'rock')
            for j in range(4):
                Z=.77+j*1.68
                box(s*(w/2-.128),-.056,Z,.39,.41,1.616,'wood' if key in ['Inn','Theater'] else 'brick')
                for i in range(4):box(s*(w/2-.128),-.076,Z-.6+i*.42,.42,.45,.058,'cream')
        if key!='Firehouse':box(0,.12,(e+2.52)/2,1.7,.24,e-2.52,wall)
        box(0,d-.12,e/2,w,.24,e,wall);solid(0,d-.12,w,.41)
        for z,h,m in [(.295,.59,'rock'),(3.573,.246,'wood'),(3.774,.087,'cream'),(e-.054,.218,'beam')]:
            box(0,d+.025,z,w+.31,.22,h,m)
            for s in [-1,1]:box(s*w/2,d/2,z,.27,d,h,m)
        flush(key+' • masonry',.021)
        if key=='Firehouse':station_front(w,e)
        else:door(key,paint)
        for s in [-1,1]:
            with at(s*w/2,d/2,0,s*pi/2):
                for t in [-1,1]:
                    if key=='Firehouse' and s==1 and t==1:continue
                    window(t*d*.22,0,2.591 if church else 2.03,1.309,3.329 if church else 1.609,church,'pane' if church else 'window')
                    if not church:window(t*d*.22,0,4.975,1.097,1.463,shutters=key=='Firehouse')
                glow(0,-1.1,1.68,1.23,4)
        with at(0,d,0,pi):
            for i in [-1,0,1]:window(i*2.226,0,4.988,1.119,1.449,church)
        flush(key+' • side windows')
        if church:chapel(w,d,e)
        elif key=='School':school(w,d,e)
        elif key=='Theater':playhouse(w,d,e)
        elif key=='Inn':tudor(w,d,e)
        elif key=='Firehouse':fire_station(w,d,e)
        elif key=='BrewHouse':brewhouse(w,d,e)
        if key!='Firehouse':
            glow(0,-1.488,2.637,2.638,5.6)
            for s in [-1,1]:
                for i in range(4):
                    X=s*(1.425+i*.549)
                    ball(X,-.405,.058,.434,'snow',.347,.142+.048*sin(i),9,5)
        flush(key+' • eaves and lights')
        room(key,w,d,e,church)
house('Chapel','',-3.6,15.4,.15,9.2,9,'cream','teal','roof')
house('Theater','',-17.8,10.4,.88,8,7,'butter','leaf','brick')
house('BrewHouse','',-23,-.7,1.54,7.8,7,'chestnut','oak','copper')
house('Firehouse','',-16.8,-14.75,2.31,7.6,7,'ivory','cherry','slate')
house('School','',11.85,14.1,-.582,8.18,7,'plaster','leaf','brick')
house('Florist','NETTIES NURSERY',22.78,.415,-1.454,6.44,7,'plaster','leaf','ink')
house('Inn','',12.64,-15.27,-2.466,8,7,'cream','cherry','slate')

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
# Reuse the original square and woodland random sequence, independent of facade edits.
random.seed(1225)
random.getrandbits(5594*32)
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
        glow(0,-.11,3.351,6.74,7.05)
lamps=[(-5.14,-8.52),(3.32,-8.09),(-6.85,7.61),(3.36,7.33),
       (-14.75,2.17),(-14.88,-5.9),(14.54,6.95),(15.5,-6.36),
       (-7.928,-17.983),(3.49,-17.78),(-9.57,13.06),(3.53,14.34),
       (20.041,7.912),(-20.92,-6.74),(16.92,-12.27),(-22.79,4.64),
       (-11.98,-15.73),(18.98,-5.34),(-2.58,-25.2),(2.61,-25.18),
       (-8.53,-3.18),(8.16,3.54),(9.11,-5.49)]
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
for i,j in [(8,0),(9,1),(0,20),(20,5),(5,4),(4,2),(2,10),(3,11),(3,6),
            (6,21),(21,22),(22,7),(7,1),(4,15),(5,13),(6,12),(7,17)]:swag(lamps[i],lamps[j])
flush('Festoon lights')

collection('Mill pond')
# A walkable arched bridge, with stone balusters and gilt finials
with at(*bridge):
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
flush('Mill pond bridge')
collection('The village lanes')
for x,y,a in [(-20.05,3.75,1.206),(5.71,13.82,-.351),(21.49,-5.56,-1.587),(-7.39,-15.71,2.667)]:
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
snowman(-4.28,-10.17,.376)
snowman(5.78,10.88,-.543)
flush('Snow folk')
# Parked delivery wagon. The collision box spans the outer wheel rims.
with at(-10.98,-4.43,0,1.23):
    solid(1.389,0,2.21,1.75)
    for t in [-1,1]:
        for x in [.791,1.986]:
            ring(x,t*.821,.493,.452,.053,'iron')
            disc(x,t*.821,.493,.093,'gold',.237)
            for i in range(12):
                a=i*pi/6
                tube((x,t*.821,.493),(x+.445*cos(a),t*.821,.493+.445*sin(a)),.023,'oak',6)
        box(1.393,t*.693,1.137,2.05,.1,.596,'wine')
        box(1.393,t*.693,1.445,2.081,.131,.067,'gold')
    box(1.395,0,.81,2.11,1.424,.198,'oak')
    for x in [.431,2.354]:box(x,0,1.136,.122,1.419,.573,'wine')
    for i in range(6):gift(.831+.55*(i//2),(-1)**i*.308,.931,rand(.46,.645))
    gift(1.453,.066,1.542,.485)
flush('Christmas deliveries')

collection('Snow and granite')
box(0,0,-.214,2*rx+10,2*ry+10,.417,'snow')
flush('Snowfield')
def cobbles(x,y,a,width=5):
    with at(x,y,0,a):
        for j in range(width):
            if abs(j-width//2)==width//2 and random.random()<.367:continue
            box((j-width//2)*.366+rand(-.034,.034),rand(-.034,.034),rand(-.047,-.022),rand(.309,.356),rand(.216,.267),.116,pick(['pale','pale','path','paver']),rz=rand(-.081,.081))
square_radius=6.42
for i in range(140):
    a=i*tau/140
    cobbles(square_radius*sin(a),-square_radius*cos(a),a-pi/2,7)

flush('Frosted cobblestones • square',.027)
# Ease each approach from its doorway to the circular walk. The florist's
# path meets the far end of the bridge so the deck stays clear of paving.
def lane(x,y,a,ex,ey,width=7):
    length=math.hypot(ex-x,ey-y)
    rows=round(length/.295)
    cx=x+sin(a)*length*.46
    cy=y-cos(a)*length*.46
    for j in range(rows):
        t=j/rows; u=1-t
        X=u*u*x+2*t*u*cx+t*t*ex
        Y=u*u*y+2*t*u*cy+t*t*ey
        heading=atan2(u*(cx-x)+t*(ex-cx),u*(y-cy)+t*(cy-ey))
        cobbles(X,Y,heading,width)

for door,(x,y,a,w,d) in zip(meta['doors'],meta['houses']):
    if door[0]=='Door_Firehouse':
        x+=station_entry*cos(a)
        y+=station_entry*sin(a)
    if door[0]=='Door_Florist':
        lane(door[1]+sin(a)*.12,door[2]-cos(a)*.12,a,bridge[0]+4,bridge[1],5)
        flush('Frosted cobblestones • bridge',.027)
        continue
    scale=(square_radius+1.03)/math.hypot(x,y)
    lane(x,y,a,x*scale,y*scale)
    flush('Frosted cobblestones • '+door[0][5:],.027)
lane(*path_end,pi,0,-square_radius-1.03)
flush('Frosted cobblestones',.027)
def in_house(x,y,pad=0):
    for X,Y,a,w,d in meta['houses']+[meta['greenhouse']]:
        u=(x-X)*cos(a)+(y-Y)*sin(a);v=(y-Y)*cos(a)-(x-X)*sin(a)
        if abs(u)<w*.5+pad and -pad<v<d+pad:return True
    return False
for x,y,h in [(-11.5,13.59,6.58),(-12.91,12.64,3.96),(3.45,17.18,5.6),
              (17.92,9.56,5.3),(19.91,9.08,3.58),(-21.87,-9.05,5.63),
              (18.56,-10.92,5.77),(-9.95,-18.3,6.2),(6.52,-17.81,4.9)]:
    fir(x,y,h)
flush('Pines along the road')
# Batch distant woodland by sector so light and view frusta cull whole stands.
woodland=[[] for _ in range(10)]
for i in range(560):
    a=rand(0,tau);r=rand(.37,1.113)
    x=rx*r*cos(a); y=ry*r*sin(a)
    if r<.68 or abs(x)<3.94 and y<0 or in_house(x,y,2.05):continue
    if r>.84 or random.random()<.34:
        h=rand(3.27,8.745)
        if min(math.hypot(x-X,y-Y) for X,Y in lamps)<1.28: continue
        if r<1.06:solid(x,y,1.47*(h*.237),1.47*(h*.237))
        woodland[int(a/tau*10)].append((x,y,h))
    elif r>.66:
        ball(x,y,0,rand(.532,2.222),'snow',rand(.424,1.947),rand(.178,.657))
flush('Forest snowdrifts')
for sector,trees in enumerate(woodland):
    for x,y,h in trees:
        fir(x,y,h,block=False)
        ball(x,y,.039,h*.237,'snow',h*.262,h*.083,9,5)
    flush('The pine woods '+str(sector))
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
            z=-.137+u**1.32*(peak*(18+layer*18)+rand(-1.136,1.136)+1.057*sin(a*37))
            v.append((r*rx*cos(b),r*ry*sin(b),z))
            if j>0:
                q=(j-1)*n+i;t=(j-1)*n+(i+1)%n
                for face in [(q,q+n,t),(t,q+n,t+n)]:
                    f.append(face)
    V.extend(Vector(p) for p in v)
    for face in f:
        A,B,D=[V[k] for k in face]; normal=(B-A).cross(D-A).normalized()
        c=['snow','frost','haze'][layer] if normal.z>.56 or A.z>13+layer*8 else pick([['glacier','cliff','blueice'],['ridge','cliff','glacier'],['cliff','haze']][layer])
        F.append(face);C.append(c);S.append(False)
    flush('Carolton Pass '+str(layer+1))

# The pass gazebo. The local -Y face opens onto the path. All six roof
# panels, the plinth and the drum share the same corner directions.
def pavilion_roof(base,tip,z,rise,rows):
    # Dimensions are distances from the centre to the flat faces.
    k=1/cos(pi/6)
    cyl(0,0,z-.128,base*k,.164,'walnut',6)
    cyl(0,0,z-.203,(base-.049)*k,.066,'brass',6)
    cyl(0,0,z-.061,base*k,.081,'plaster',6)
    cyl(0,0,z+rise/2,base*k,rise,'chestnut',6,tip*k)
    slope=atan2(rise,base-tip)
    for face in range(6):
        with at(a=face*pi/3):
            # Each course stops at the hips, with half tiles on alternate rows.
            for j in range(rows):
                v=j/rows
                span=(base+(tip-base)*v)*k
                count=max(2,round(span/(.329 if rows>6 else .197)))
                seams=[0]+[(i+.5*(j%2))/count for i in range(1-j%2,count)]+[1]
                for i,(u0,u1) in enumerate(zip(seams,seams[1:])):
                    tile=[]
                    for thickness in [0,.059]:
                        for u,t in [(u0,.014),(u1,.014),(u1,.99),(u0,.99)]:
                            f=(j+t)/rows
                            a=base+(tip-base)*f
                            x=(u-.5)*a*k+(.009 if u==u0 else -.009)
                            tile.append((x,-a,z+rise*f+thickness*(1.38-.54*t)))
                    colour=('russet','terracotta','clay','terracotta','brick','terracotta')[(j*7+i*5+i*j+face)%6]
                    push(tile,cube_faces,colour)
            tube((base*k/2,-base,z+.049),(tip*k/2,-tip,z+rise+.071),
                 .093 if rows>6 else .065,'iron',10)
            if rows>6:
                # Separate banks of snow settle across the tile courses.
                patches=[(-.59,.218,.477,.312),(.57,.806,.536,.328)] if face%2==0 else [(.05,.55,.681,.367)]
                if face in (1,4,5):patches.append((.72,.103,.331,.244))
                for x,t,long,wide in patches:
                    with at(x,-base+(base-tip)*t,z+rise*t+.091,pi/2,tilt=-slope):
                        ball(0,0,0,wide,'snow',long,.091,14,6)
                        ball(.101,.13,0,wide*.853,'snow',long*.77,.112,12,6)
                        ball(-.096,-.148,-.013,wide*.69,'snow',long*.72,.109,12,6)
            elif face%2==0:
                with at(.048,-(base+tip)*.5,z+rise*.5+.075,pi/2,tilt=-slope):
                    ball(0,0,0,.243,'snow',.207,.065)
    flush('Gazebo • tiled roof' if rows>6 else 'Gazebo • cupola cap',.012)

def pavilion_screen():
    # Fine diagonal strips clipped to the inside of the iron frame.
    half=.976
    for z in (1.39,3.541):box(0,0,z,2*half,.097,.078,'iron')
    for s in SIDES:
        box(s*half,0,2.461,.084,.109,2.168,'iron')
        for j in range(-8,9):
            b=.241*j
            x1=max(-half,-1.064-b)
            x2=min(half,1.064-b)
            tube((s*x1,.014*s,2.463+b+x1),(s*x2,.014*s,2.463+b+x2),.016,'walnut',5)

def pavilion_scrolls():
    # A shallow arch with gold curls beneath the cornice.
    pts=[(j*.069,-.011,3.466-.379*(j/15)**2) for j in range(-15,16)]
    chain(pts,.068,'iron',8)
    chain([(x,y-.061,z+.022) for x,y,z in pts],.019,'gold')
    for s in SIDES:
        box(s*.99,0,3.438,.081,.107,.611,'iron')
        for x,z,r in [(.197,3.629,.109),(.494,3.585,.137),(.812,3.476,.184)]:
            curve=[]
            for j in range(23):
                a=j*.345-.89
                radius=r*(1-j/27)
                curve.append((s*(x+radius*cos(a)),-.059,z+radius*sin(a)))
            chain(curve,.026,'brass')
            ball(*curve[-1],.039,'gilt')
    disc(0,-.043,3.654,.084,'gold')
    for j in range(7):ball((j-3)*.299,-.163,3.791,.037,'wick',n=7,l=4)

def pass_gazebo(x,y,a):
    collection('Gazebo')
    radius=2.46
    edge=radius*cos(pi/6)
    deck=.54
    run=1.071
    meta['gazebo']=dict(center=[x,y],angle=a,edge=edge,deck=deck,run=run)
    with at(x,y,0,a):
        for z,r,h,m in [(.098,2.739,.211,'rock'),(.281,2.602,.251,'stone'),
                        (.411,2.613,.061,'brass'),(.465,2.661,.099,'rock')]:
            cyl(0,0,z,r,h,m,6)
        for j in range(18):
            Y=(j-8.5)*edge/9
            box(0,Y,deck-.023,2*(radius-(abs(Y)+edge/18)/sqrt(3)),edge/9-.005,.046,
                ('cider','oak','chestnut','oak')[j%4])
        # Compass rose set flush into the wooden floor.
        cyl(0,0,deck+.003,.952,.006,'brass',48)
        cyl(0,0,deck+.007,.901,.006,'walnut',48)
        for j in range(12):
            with at(a=j*pi/6):
                for s in SIDES:
                    push([(0,0,deck+.013),(s*.117,.222,deck+.013),(0,.852 if j%2==0 else .569,deck+.013)],
                         [(0,1,2) if s==1 else (0,2,1)],'gold' if s==1 else 'biscuit')
        cyl(0,0,deck+.017,.171,.012,'brass',20)
        for j in range(3):
            h=deck*(j+1)/3
            Y=-edge-run+(j+.5)*run/3
            W=2.212-j*.144
            box(0,Y,h/2,W,run/3+.024,h,'stone')
            box(0,Y-.02,h-.028,W+.042,run/3+.062,.067,'mortar')
            box(0,Y-.226,h-.051,W,.025,.029,'brass')
            for s in SIDES:ball(s*(W/2-.083),Y,h+.013,.166,'snow',.194,.055)
        for i in range(6):
            with at(a=i*pi/3):
                if i:
                    for j in range(7):
                        box((j-3)*.366,-edge-.158,.265,.349,.157,.254,'stone' if j%2 else 'rock')
                    box(0,-edge,.873,2.417,.301,.765,'stone')
                    box(0,-edge,1.247,2.412,.395,.124,'rock')
                    box(0,-edge,1.338,2.351,.418,.075,'mortar')
                    box(0,-edge+.159,.973,2.202,.04,.439,'oak')
                    ball(0,-edge-.16,.907,.744,'cream',.071,.261,20,7)
                    chain([(.744*cos(j*pi/21),-edge-.205,.907+.257*sin(j*pi/21)) for j in range(43)],.033,'brass')
                    for j in [-1,0,1]:disc(j*.354,-edge-.233,.907,.118 if j==0 else .083,'gold')
                    solid(0,-edge,2.474,.358)
                # Lathed ivory shafts with gilt collars and square stone feet.
                X=radius/2
                solid(X,-edge,.56,.56)
                for z,w,h,m in [(.504,.584,.71,'rock'),(.913,.491,.515,'stone'),
                                (1.214,.575,.126,'rock'),(1.313,.551,.102,'brass')]:
                    box(X,-edge,z,w,w,h,m)
                for z,r,h,m in [(1.407,.281,.126,'cream'),(1.495,.27,.058,'gold'),
                                (2.468,.234,1.924,'ivory'),(3.454,.256,.064,'gold'),
                                (3.553,.281,.137,'cream'),(3.661,.32,.081,'brass')]:
                    cyl(X,-edge,z,r,h,m,20)
                box(X,-edge,3.75,.665,.641,.131,'plaster')
                box(0,-edge,3.818,2.526,.36,.158,'walnut')
                with at(0,-edge):
                    if i in (2,5):pavilion_screen()
                    pavilion_scrolls()
                beam((0,0,3.914),(X,-edge,3.914),.128,'wood')
        flush('Gazebo • columns, goldwork and lattice')
        # A small rear seat leaves the path from the steps clear.
        with at(0,1.557):
            for i in range(4):box(0,i*.143-.215,1.033,1.958,.133,.104,'oak')
            for s in SIDES:
                for t in SIDES:box(s*.814,t*.189,.771,.102,.1,.47,'iron')
            solid(0,0,1.979,.588)
        flush('Gazebo • oak seat',.016)
        # The hanging lantern is above head height, even on the deck.
        cyl(0,0,3.821,.041,.459,'iron')
        cyl(0,0,3.553,.377,.208,'iron',8,.112)
        cyl(0,0,3.222,.193,.493,'pane',8,.286)
        for i in range(8):
            b=i*pi/4
            tube((.201*cos(b),.201*sin(b),2.974),(.298*cos(b),.298*sin(b),3.47),.022,'brass',6)
        cyl(0,0,2.948,.134,.121,'iron',8,.261)
        ball(0,0,2.858,.082,'gold')
        glow(0,0,2.993,4.673,6.148)
        glow(0,-2.862,3.371,1.475,4.681,'window')
        flush('Gazebo • hanging lantern')
        pavilion_roof(2.607,.904,4.105,1.459,10)
        cyl(0,0,5.961,1.029,.918,'cream',6)
        for z,r,h,c in [(5.623,1.123,.149,'walnut'),(5.721,1.06,.061,'gold'),(6.362,1.113,.107,'brass')]:
            cyl(0,0,z,r,h,c,6)
        for i in range(6):
            with at(a=i*pi/3):
                box(.49,-.851,6.019,.103,.104,.647,'walnut')
                disc(0,-.905,6.024,.332,'iron')
                box(0,-.907,5.871,.664,.067,.307,'iron')
                disc(0,-.936,6.024,.256,'apricot')
                box(0,-.943,5.906,.513,.053,.25,'apricot')
                for j in range(4):
                    box(0,-.979,5.858+j*.099,.514-.009*j*j,.044,.032,'chestnut',rx=.295)
        flush('Gazebo • six arched lights')
        glow(0,-1.423,6.149,.972,3.548,'window')
        pavilion_roof(1.157,.278,6.602,.672,5)
        cyl(0,0,7.353,.352,.161,'iron',18)
        cyl(0,0,7.467,.245,.127,'gold',18)
        ball(0,0,7.883,.455,'gold',n=32,l=18)
        flush('Gazebo • gilt finial')
        fir(-3.018,-1.865,3.589)
        ball(-3.018,-1.865,.064,.912,'snow',.837,.203)
        flush('Gazebo • little fir')
        start=pos(0,-edge-run,0)
    # This spur is generated after the woodland so existing snow and trees
    # retain their original random sequence.
    lane(start[0],start[1],a,-1.044,y+x*cos(a)/sin(a),5)
    flush('Gazebo • garden walk',.022)

pass_gazebo(-6.65,-22.25,1.89)

bpy.context.view_layer.update()
finish.apply(scene,M)
finish.ground_occlusion(scene)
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
sky=nodes.new('ShaderNodeTexEnvironment')
sky.image=finish.panorama()
sky.location=(-640,0)
links.new(sky.outputs[0],bg.inputs[0])
bg.inputs[1].default_value=.62
scene.view_settings.view_transform='AgX'
def light(name,p,energy,c,size):
    l=bpy.data.lights.new(name,'POINT');l.energy=energy;l.color=c;l.shadow_soft_size=size
    o=bpy.data.objects.new(name,l);o.location=p;group.objects.link(o);return o
for x,y,z,E,r,k in meta['lights']:
    o=light(k,(x,y,z),E*71,(1,.422,.104),.79)
    o.data.use_shadow=k=='inside'
sun=light('Moon',(-11,-8,22),.998,(.365,.513,1),1)
sun.data.type='SUN';sun.data.angle=.237
sun.rotation_euler=(.693,-.39,-.528)
cam=bpy.data.cameras.new('Postcard')
cam.lens=19.5
o=bpy.data.objects.new('Postcard',cam);group.objects.link(o)
o.location=(-5.3,-20.2,7.55)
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
bpy.ops.wm.save_as_mainfile(filepath=str(root/'Carolton.blend'),compress=True)
