"""Check actual five-part ZIPs against C1.9 assembly meshes in mm. No CAD writes."""
import io, zipfile, math, runpy
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"enclosure/c19"))
from motion import here,temp,trimesh,np,json,CollisionManager

def prism(axis, start, end, u, v, width, height, radius):
    # Rounded overmould / cylindrical service tool. Identical to sweeping from outside.
    points = []
    for i in range(4):
        for angle in np.linspace(i*math.pi/2,(i+1)*math.pi/2,17):
            x=u+(width/2-radius)*(1 if i in (0,3) else -1)+radius*math.cos(angle)
            z=v+(height/2-radius)*(1 if i<2 else -1)+radius*math.sin(angle)
            if not points or math.dist(points[-1],(x,z))>1e-8:
                points.append((x,z))
    if math.dist(points[0],points[-1])<1e-8:points.pop()
    n=len(points)
    verts=[(x,d,z) if axis=='y' else (d,x,z) for d in (start,end) for x,z in points]
    faces=[]
    for i in range(n):
        j=(i+1)%n
        faces.extend([(i,j,j+n),(i,j+n,i+n)])
    for j in range(1,n-1):
        faces.extend([(0,j+1,j),(n,n+j,n+j+1)])
    m=trimesh.Trimesh(verts,faces)
    if m.volume<0:m.invert()
    assert m.is_volume
    return m

def gap(a,b,delta=(0,0,0)):
    mgr=CollisionManager()
    mgr.add_object('static',a)
    t=trimesh.transformations.translation_matrix(delta)
    if mgr.in_collision_single(b,transform=t):return 0.
    return round(float(mgr.min_distance_single(b,transform=t)),5)

for kind in ('Rear','Side'):
    print(kind)
    objects={}
    for row in (temp/'mesh19'/(kind+'.jsonl')).read_text().splitlines():
        name,p,f=json.loads(row)
        if name.startswith(('01 ','02 ','23 ','24 ','28 ','Stem','SW4 MSK','Slider','EDA Board','EDA SW3','19 ','J1 YX')):
            objects[name.split()[0] if not name.startswith('EDA') else name.split()[1]]=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(f,(-1,3)))
    with zipfile.ZipFile(here/kind/'YX'/f'C19-{kind}-review.zip') as archive:
        assert len(archive.namelist())==5 and archive.testzip() is None
        for part in ('01','02','23','24','28'):
            fn,=[n for n in archive.namelist() if n.startswith(f'C19-{kind}-{part}-')]
            g=trimesh.load_mesh(io.BytesIO(archive.read(fn)),file_type='stl')
            ref=objects[part]
            g.apply_translation(ref.bounds[0])
            assert g.body_count==1 and g.is_volume and abs(g.volume-ref.volume)<0.1
            assert np.allclose(g.bounds,ref.bounds,atol=1e-5)
            print(fn, 'mm',g.extents.round(3),'cm3',round(g.volume/1000,4))
            objects[part]=g
    front,rear=objects['01'],objects['02']
    if kind=='Rear':
        cable=prism('y',25.325,42,28,12.10,13.5,8,2.75)
        delta=[0,-.35,0]
    else:
        cable=prism('x',40.35,56,11.37,12.72,8,13.5,2.75)
        delta=[-.35,0,0]
    print('overmould to case, nominal / inward 0.35',*[min(gap(m,cable,d) for m in (front,rear)) for d in ([0,0,0],delta)])
    tool=prism('y',17.1,32,-18.65,33.3,1.28,1.28,.64)
    print('BOOT tool to rear / SW3',gap(rear,tool),gap(objects['SW3'],tool))
    print('J1 / FPC',gap(objects['J1'],objects['19']))
    for i,part in enumerate(('23','24')):
        cap=objects[part]
        print(part,'rest / PCB nearest / remaining at 0.55',gap(objects[f'Stem{i}'],cap),gap(objects['Board'],cap),gap(objects['Board'],cap,[0,0,-.55]))
    print('slider lever / body',gap(objects['Slider'],objects['28']),gap(objects['SW4'],objects['28']))
    print('slider lever to fork at +/-0.35',*[gap(objects['Slider'],objects['28'],[d,0,0]) for d in (-.35,.35)])

# Independent depth sensitivity with nominal screen. No force or strain calculation.
solve=runpy.run_path(str(here.parent/'c11/flex.py'))['solve']
def metrics(insertion):
    return solve(14.3,59.2,4.87,0,12.65,insertion-3.425+3.35)
admissible=[x/1000 for x in range(1000,4001) if 1<=metrics(x/1000)[0]<=1.5
            and metrics(x/1000)[2]>=0 and abs(metrics(x/1000)[4])<=.01]
print('Nominal depth screen, 0.001 mm grid',min(admissible),max(admissible))
for d in [2.,2.1,2.2,3.4]:
    print('depth/root/stiffener reserve/lateral gap',d,*[round(x,5) for x in (metrics(d)[0],metrics(d)[2],.01-abs(metrics(d)[4]))])
