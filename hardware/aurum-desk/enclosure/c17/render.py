"""Render the exported Fusion parts in Blender, using C1 camera and the firmware demo."""
import json
from pathlib import Path
here=Path(__file__).resolve().parent
source=here.parents[1]/'enclosure/c1/render.py'
exec(source.read_text(encoding='utf8').split('def add_case')[0])
shift=.37
sc.cycles.samples=14
sc.render.resolution_percentage=75
ceramic=mat('Ceramic',(.37,.22,.10))
for kind in ('Rear','Side'):
    for o in list(sc.objects):
        if o.type=='MESH':b.data.objects.remove(o,do_unlink=True)
    for line in (here.parents[1]/'electronics/build/mesh17'/(kind+'.jsonl')).read_text().splitlines():
        name,p,t=json.loads(line)
        if name.startswith('04'):continue
        color={'03':ink,'09':pouch,'10':ink,'12':amber,'19':amber,'J1':plastic,'SW':ink,'St':ink,'Sl':ink}.get(name[:2],graphite)
        if name.startswith('J1 ') or name.startswith('SW') and ('tab' in name or 'terminal' in name or 'signal' in name):color=steel
        if name.startswith('EDA '):
            ref=name.split()[1]
            color=green if ref=='Board' else steel if ref in ('J3','J4','U1') else ceramic if ref.startswith('C') else plastic if ref=='J2' else ink
        o=obj(name,list(zip(*[iter(p)]*3)),list(zip(*[iter(t)]*3)),color)
        o.location.x=-2.625
        if name[:2] in ('01','02','23','24','28'):bevel(o,.045).modifiers['Edge'].use_clamp_overlap=True
    screen=obj('DEMO',[front(u,v,3.46+shift) for u,v in [(-24.275,-11.8523),(24.275,-11.8523),(24.275,11.8523),(-24.275,11.8523)]],[(0,1,2,3)],paper)
    uv=screen.data.uv_layers.new()
    for k,xy in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[k].uv=xy
    block('Table',0,0,-1.04,3000,3000,1,2,'z',deck)
    for title,eye in [('front',(112,-198,95)),('back',(103,198,100)),('top',(54,-89,212)),('inside',(60,201,106))]:
        if 'back-only' in args and title!='back':continue
        if 'inside-only' in args and title!='inside':continue
        if title=='inside':
            for o in sc.objects:
                if o.name[:2] in ['02','09','10','12']:o.hide_render=True
        view(*eye,(0,12,19))
        sc.render.filepath=str(here/kind/'YX'/(title+'.png'))
        b.ops.render.render(write_still=True)

