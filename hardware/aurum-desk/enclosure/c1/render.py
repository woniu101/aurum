"""Aurum Desk. Blender 5 background render, mm. Render the separate Fusion meshes for the C1 assembly review."""
import bpy as b
from mathutils import Vector
from math import sin, cos, pi, tan, radians
from pathlib import Path
import sys
out=Path(__file__).resolve().parent
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
c12='c12' in args
c11=c12 or 'c11' in args
if c11:
    import runpy
    out=out.parent/'c11'
    shift=runpy.run_path(str(out/'flex.py'))['DEPTH']-4.5
    if c12:out=out.parent/'c12'
else:shift=0
b.ops.wm.read_factory_settings(use_empty=True)
sc=b.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=36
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
angle=radians(12)
C,S=cos(angle),sin(angle)
def front(u,v,d):return (u,(v+20/C)*S+d*C,20+v*C-d*S)
def bezel(name,profiles,m=graphite):
    return span(name,[[front(u,v,d) for u,v in rect(w,h,r)] for d,w,h,r in profiles[::-1]],m)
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

green=mat('PCB',(.021,.12,.085),.33)
pouch=mat('Insulated pack',(.36,.41,.44),.47,.35)
amber=mat('Flex',(.65,.22,.019))
plastic=mat('J2',(.65,.62,.51))
def add_case(style):
    for o in list(sc.objects):
        if o.type=='MESH':b.data.objects.remove(o,do_unlink=True)
    files=sorted((out/'../../electronics/build'/('c12mesh' if c12 else 'c11mesh' if c11 else 'c1mesh')).glob(style+'-*.stl'))
    assert len(files)>=20
    for f in files:
        name=f.stem.split('-',1)[1]
        b.ops.wm.stl_import(filepath=str(f))
        o=b.context.object
        o.name=name
        o.location.x=-2.625
        color={'03':ink,'05':green,'09':pouch,'10':ink,'12':amber,'13':plastic,'19':amber,
               'An':amber,'U1':steel,'J2':plastic,'J3':steel,'J4':steel,'SW':ink}.get(name[:2],graphite)
        if c11 and name=='J1':color=plastic
        if c11 and name.startswith('C'):color=mat('Ceramic',(.38,.24,.11))
        if c11 and name=='J1':bevel(o,.04).modifiers['Edge'].use_clamp_overlap=True
        o.data.materials.append(color)
        if name[:2]=='02':o.location.y=.09
        if name[:2] in ('01','02','23','24','28'):
            bevel(o,.042).modifiers['Edge'].use_clamp_overlap=True
        if name[:2]=='09':bevel(o,.85)
        if name[:2] in ('J3','J4','U1'):bevel(o,.035).modifiers['Edge'].use_clamp_overlap=True
    screen=obj('DEMO',[front(u,v,3.46+shift) for u,v in [(-24.275,-11.8523),(24.275,-11.8523),(24.275,11.8523),(-24.275,11.8523)]],[(0,1,2,3)],paper)
    uv=screen.data.uv_layers.new()
    for k,xy in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[k].uv=xy
    bezel('Margin',[(3.47+shift,52,27,1.1),(3.49+shift,52,27,1.1)],mat('Edge',(.68,.66,.62),.9))
    if style!='side':
        block('Tongue',25.375,24.1 if style=='youxin' else 24.6,12.1,6.55,.62,.22,1.0,'y',ink,.06)
    else:
        block('Tongue',36.65,11.37,12.72,.62,6.55,.22,1.0,'x',ink,.06)
    block('Table',0,0,-1.04,3000,3000,1,2,'z',deck)
def save(name,xyz,center):
    view(*xyz,center)
    sc.render.filepath=str(out/(name+'.png'))
    b.ops.render.render(write_still=True)
for style in (['youxin','rear','side'] if c12 else ['rear','side']):
    add_case(style)
    save(style+'-angle',(112,-198,95),(0,11,19))
    save(style+'-back',(97,204,90),(0,15,19))
    if style=='rear':
        b.data.objects['02 Wedge rear'].hide_render=True
        save('inside',(76,208,83),(0,15,19))

        if c11 and not c12:
            for o in sc.objects:
                if o.type=='MESH' and o.name.startswith(('01','03','DEMO','Margin','Table','Tongue')):o.hide_render=True
            save('routing',(-64,-64,48),(-24,11,17))
            sc.objects['03 GDEY0213B74 glass'].hide_render=False
            save('bend',(-105,-2,40),(-30,11,18))
