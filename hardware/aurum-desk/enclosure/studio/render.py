"""Aurum Desk. Blender 5 background render, mm. Exterior studies, not printable parts."""
import bpy as b
from mathutils import Vector
from math import sin, cos, pi, tan, radians
from pathlib import Path
import sys
out=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=28
sc.cycles.use_denoising=True
sc.cycles.max_bounces=5
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=.001
try:
    p=b.context.preferences.addons['cycles'].preferences
    p.compute_device_type='OPTIX'
    p.get_devices()
    for d in p.devices:d.use=d.type=='OPTIX'
    if any(d.use for d in p.devices):sc.cycles.device='GPU'
except Exception:pass
sc.render.resolution_x,sc.render.resolution_y=1440,1000
sc.render.resolution_percentage=50 if 'test' in args else 100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.world=b.data.worlds.new('Gallery')
sc.world.color=(.41,.41,.42)

def mat(name,color,r=.52,metal=0,noise=False):
    m=b.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    t=m.node_tree
    shader=t.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=r
    shader.inputs['Metallic'].default_value=metal
    if noise:
        grain=t.nodes.new('ShaderNodeTexNoise')
        grain.inputs['Scale'].default_value=8
        coord=t.nodes.new('ShaderNodeTexCoord')
        t.links.new(coord.outputs['Object'],grain.inputs['Vector'])
        bump=t.nodes.new('ShaderNodeBump')
        bump.inputs['Strength'].default_value=.21
        bump.inputs['Distance'].default_value=.028
        t.links.new(grain.outputs['Fac'],bump.inputs['Height'])
        t.links.new(bump.outputs['Normal'],shader.inputs['Normal'])
    return m
graphite=mat('Carbon',(.044,.046,.049),.49,0,True)
shadow=mat('Joint',(.006,.0065,.007),.72)
steel=mat('Nickel',(.47,.48,.48),.28,.88)
ink=mat('Socket',(.009,.01,.011))
deck=mat('Chalk',(.48,.427,.38),.84,0,True)
paper=mat('Paper',(.73,.71,.64),.83)
# Map one real 250 x 122 demonstration frame, nearest-neighbor.
raw=(out/'../../firmware/build/mini.raw').read_bytes()
im=b.data.images.new('DEMO',width=250,height=122)
pix=[]
for y in reversed(range(122)):
    for x in range(250):
        pix.extend((.10,.10,.10,1) if raw[y*32+x//8] & (128>>(x%8)) else (.855,.846,.817,1))
im.pixels[:]=pix
tree=paper.node_tree
tex=tree.nodes.new('ShaderNodeTexImage')
tex.image=im
tex.interpolation='Closest'
tree.links.new(tex.outputs[0],tree.nodes['Principled BSDF'].inputs['Base Color'])
def obj(name,verts,faces,m=graphite):
    mesh=b.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    o=b.data.objects.new(name,mesh)
    sc.collection.objects.link(o)
    o.data.materials.append(m)
    return o
def bevel(o,r):
    if r:
        mod=o.modifiers.new('Edge','BEVEL')
        mod.width=r
        mod.segments=5
        mod.limit_method='ANGLE'
        mod.angle_limit=.33
        mod.harden_normals=True
        mod.use_clamp_overlap=False
        o.modifiers.new('Highlights','WEIGHTED_NORMAL')
    return o
def span(name,rings,m=graphite,edge=0):
    n=len(rings[0])
    l=n*(len(rings)-1)
    f=[list(reversed(range(n))),list(range(l,l+n))]
    for j in range(0,l,n):
        for i in range(n):
            a=j+i
            d=j+(i+1)%n
            f.append((a,d,d+n,a+n))
    return bevel(obj(name,sum(rings,[]),f,m),edge)
def rect(w,h,r):
    return [(i*(w/2-r)+r*cos(a),j*(h/2-r)+r*sin(a))
            for k,(i,j) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)])
            for a in [(k+step/14)*pi/2 for step in range(15)]]
def block(name,x,y,z,w,h,r,depth,axis,m=graphite,e=0):
    def pt(u,v,a):
        if axis=='x':return (x+a,y+u,z+v)
        if axis=='y':return (x+u,y-a,z+v)
        return (x+u,y+v,z+a)
    return span(name,[[pt(u,v,a) for u,v in rect(w,h,r)] for a in (-depth/2,depth/2)],m,e)
def diff(o,tool):
    mod=o.modifiers.new('Pocket','BOOLEAN')
    mod.object=tool
    mod.operation='DIFFERENCE'
    mod.solver='EXACT'
    b.context.view_layer.objects.active=o
    b.ops.object.modifier_apply(modifier=mod.name)
    b.data.objects.remove(tool,do_unlink=True)
angle=radians(12)
C,S=cos(angle),sin(angle)
def front(u,v,d):return (u,(v+20/C)*S+d*C,20+v*C-d*S)
def bezel(name,profiles,m=graphite):
    return span(name,[[front(u,v,d) for u,v in rect(w,h,r)] for d,w,h,r in profiles[::-1]],m)
def ring(depth,w,h,r,z=20):
    return [(u,(v+z)*S/C-depth if depth<=0 else depth,v+z) for u,v in rect(w,h,r)]
def shell(name,*profiles,m=graphite):
    return span(name,[ring(*p) for p in profiles[::-1]],m)
def mark(o,i):
    points=[(-3,-2),( -0.72,2.1),(.72,2.1),(3,-2),(1.45,-2),(0,.67),(-1.45,-2)]
    diff(o,span('Punch',[[front(u*.86,v*.86-(15.8 if i==1 else 16.51),d) for u,v in reversed(points)] for d in (.82,-1)]))
def unit(i):
    label=['Arc','Ingot','Terrace'][i]
    r=[4.2,2.4,5][i]
    if i==0:
        face=shell(label,(0,73.2,38.2,3.4),(-.93,75,40,r),(11.24,75,40,r))
        rear=shell('Wrap',(11.5,75,40,r),(25.65,75,40,r),(26.5,73.3,38.3,3.35))
    if i==1:
        face=shell(label,(0,69.4,35.6,.9),(-2.28,75,40,r),(11.24,75,40,r))
        rear=shell('Facet',(11.5,75,40,r),(22,75,40,r),(26.5,71,36,1.2))
    if i==2:
        face=shell(label,(0,74,39,4.5),(-.55,75,40,r),(-2.65,75,40,r),(-3.15,73,38,4.4),(11.24,73,38,4.4))
        rear=shell('Inset',(11.5,73,38,4.4),(24.9,73,38,4.4),(26.5,70,35,3))
        block('Foot',0,14,.95,74,24,3,1.9,'z',graphite,.4)
        for sign in [-1,1]:
            for y in [18,20.55,23.1]:
                block('Flute',sign*36.48,y,20,1.42,24,.69,1.64,'x',graphite,.23)
    joint=shell('Split',(10.97,74 if i!=2 else 72,39 if i!=2 else 37,r),(11.7,74 if i!=2 else 72,39 if i!=2 else 37,r),m=shadow)
    opening=[(-2,51.5,26.7,2.0),(0,51.5,26.7,2.0),(1,49.7,24.9,1.1),(6,49.7,24.9,1.1)]
    if i==1:opening=[(-1,50,25.2,1.15),(6,50,25.2,1.15)]
    if i==2:opening=[(-1,53,27.5,2.45),(.76,53,27.5,2.45),(.77,50,25.2,1.2),(6,50,25.2,1.2)]
    diff(face,bezel('Glass seat',opening))
    mark(face,i)
    screen=obj('DEMO',[front(u,v,2.36) for u,v in [(-24.275,-11.8523),(24.275,-11.8523),(24.275,11.8523),(-24.275,11.8523)]],[(0,1,2,3)],paper)
    uv=screen.data.uv_layers.new()
    for k,xy in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[k].uv=xy
    bezel('Panel',[(2.37,52,27,1.1),(3,52,27,1.1)],mat('White border',(.66,.64,.595),.85))
    for o in (face,rear,joint):
        diff(o,block('Port tool',36,11.37,12.72,5.5,10.2,2.24,8,'x'))
    edge=36.5 if i==2 else 37.5
    block('Gasket',edge-1.25,11.37,12.72,5.45,10.16,2.23,.24,'x',shadow)
    jack=block('J3',edge-.55,11.37,12.72,4.26,8.94,1.65,1.1,'x',steel)
    diff(jack,block('USB tool',edge,11.37,12.72,3.3,8.12,1.48,4,'x'))
    bevel(jack,.07)
    block('USB-C',edge-.35,11.37,12.72,.64,6.55,.23,.56,'x',ink,.08)
    for k,x in enumerate([-13.625,-.625,8.375]):
        y=15.8 if not k else 16
        z=39 if i==2 else 40
        w=10 if not k else 7.2
        diff(rear,block('Slot',x,y,z-1,w,5,1.65,5,'z'))
        block('Slot base',x,y,z-1.3,w-.1,4.9,1.6,.15,'z',shadow)
        a=x if k else x+1.33
        cap=block('Key',a,y,z+(.06 if k else -.27),6,3.8,1.12,2.34 if k else 1.68,'z')
        if k==2:diff(cap,block('Dot',a,y,z+1.22,1.65,1.65,.82,1.64,'z'))
        if not k:
            for j in [-1,1]:block('Grip',a+j*1.24,y,z+.92,1.25,2.65,.54,1.0,'z',graphite,.13)
        bevel(cap,.115)
    bevel(face,.08 if i==1 else .105)
    bevel(rear,.12)
    if i==1:
        # Slender inset foot below a faceted shoulder
        block('Foot',0,14,-.7,67,21,1.6,1.65,'z',graphite,.32)
    if i==2: # rear key ledge
        block('Plinth',0,14.5,.45,69,20,2,.9,'z',shadow,.16)
    block('Surface',0,0,-2.56 if i==1 else -1.05,3000,3000,1,2,'z',deck)

def light(name,xyz,power,w,h,col):
    a=b.data.lights.new(name,'AREA')
    a.energy=power
    a.color=col
    a.shape='RECTANGLE'
    a.size=w
    a.size_y=h
    o=b.data.objects.new(name,a)
    sc.collection.objects.link(o)
    o.location=xyz
    o.rotation_euler=(Vector((0,10,20))-o.location).to_track_quat('-Z','Y').to_euler()
light('Window',(-69,-58,114),225000,108,84,(1,.955,.9))
light('Softbox',(76,-24,74),82500,29,126,(.9,.95,1))
light('Edge',(-20,80,84),245000,110,35,(1,.93,.82))
cam=b.data.cameras.new('Camera')
sc.camera=b.data.objects.new('Camera',cam)
sc.collection.objects.link(sc.camera)
cam.lens=85
def view(x,y,z,target):
    sc.camera.location=(x,y,z)
    sc.camera.rotation_euler=(Vector(target)-sc.camera.location).to_track_quat('-Z','Y').to_euler()
for i in range(3):
    if args and str(i) not in args:continue
    for o in list(sc.objects):
        if o.type=='MESH':b.data.objects.remove(o,do_unlink=True)
    unit(i)
    view(115,-196,94,(0,11,19))
    sc.render.filepath=str(out/f'C{i+1}.png')
    b.ops.render.render(write_still=True)
    if i==0 and 'test' not in args:
        view(95,-62,128,(5,14,25))
        sc.render.filepath=str(out/'detail.png')
        b.ops.render.render(write_still=True)
