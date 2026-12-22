"""Inspect local sections, shaft reach, keeper and two assembled variants, mm."""
from motion import *
from shapely.geometry import LineString,Point,box,Polygon
from shapely.ops import polygonize,unary_union,nearest_points
def get(k,n):
 p,t=next(json.loads(l)[1:] for l in (temp/'mesh19'/(k+'.jsonl')).read_text().splitlines() if json.loads(l)[0].startswith(n))
 return trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)))
def section(g,y,x,span=5):
 a=g.section([0,1,0],[0,y,0])
 poly=Polygon()
 for pg in polygonize([LineString(a.vertices[j.points][:,[0,2]]) for j in a.entities]):
  poly=poly.symmetric_difference(Polygon(pg.exterior).buffer(0))
 return poly.intersection(box(x-span,0,x+span,9)).simplify(.005)

from zipfile import ZipFile,ZIP_DEFLATED
def check(k):
    print(k)
    g=get(k,'01')
    back=get(k,'02')
    for i,(x,sign) in enumerate([(-33.50,1),(36.10,-1)]):
        nut=get(k,str(41+i))
        screw=get(k,str(43+i))
        print('axis',x,'nut Y',nut.bounds[:,1],'screw Y',screw.bounds[:,1])
        pts=[[x-sign*4.24/math.sqrt(3),3.85],[x-sign*2.12/math.sqrt(3),1.73],[x-sign*2.12/math.sqrt(3),5.97]]
        walls=[]
        for y in np.linspace(7.94,9.85,11):
            w=section(g,y,x,6)
            arc=w.boundary.difference(Point(x,3.85).buffer(3.2))
            assert all(w.boundary.distance(Point(p))<.01 for p in pts)
            walls.append([arc.distance(Point(p)) for p in pts])
        print('outside walls at pocket vertices (outer, low, high)',np.min(walls,axis=0).round(3))
        assert np.min(walls)>1.2
        shoulder=section(g,10.12,x)
        # Idealized sharp nut; real bearing face and chamfers depend on supplier.
        n=section(nut,8.95,x)
        seat=shoulder.intersection(n).area
        assert seat>8.5
        print('ideal shoulder contact mm2',round(seat,3))
        # Material distance from the clearance hole to the side window.
        print('shoulder ligament',round(2.38-1.28,2))
        rear=section(back,9.01,x)
        stop=rear.distance(n)
        assert .40<stop<.42
        print('inward free travel',round(stop,3))
        # Probe at both axial limits and both transverse limits; test nut translation only.
        for dy in (-.35,-.175,0):
            for dz in (-.12,0,.12):
                block=CollisionManager()
                block.add_object('keeper',back)
                for dx,expected in [(.38,False),(.53,True)]:
                    assert block.in_collision_single(nut,transform=translation_matrix([dx*sign,dy,dz]))==expected
        # Width check on real screw-head recess at the revised seat.
        for y in [15.99,16.91,17.4]:
            w=section(back,y,x)
            assert abs(w.boundary.distance(Point(x,3.85))-2.3)<.02
        assert abs(screw.bounds[0,1]-7.95)<.001
        assert abs(nut.bounds[0,1]-screw.bounds[0,1]-.32)<.001
    mesh={}
    for line in (temp/'mesh19'/(k+'.jsonl')).read_text().splitlines():
        n,p,t=json.loads(line)
        mesh[n]=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)),process=False)
    moving=CollisionManager()
    rest=CollisionManager()
    changed=('01','02','41','42','43','44')
    for n,b in mesh.items():
        (moving if n[:2] in changed else rest).add_object(n,b)
    hit,pairs=moving.in_collision_other(rest,return_names=True)
    print('assembled changed parts vs module and caps',pairs)
    # Nominal seating faces can touch. Verify allowed pairs by exact BRep as well.
    for a,b in pairs:assert a.startswith('02 ') and b[:2] in ('23','24','28')
    exact=(here/k/'YX/contacts.txt').read_text().splitlines()
    assert len(exact)==12 and all(float(row.split()[-2])<1e-6 for row in exact)
    hit,pairs=moving.in_collision_internal(return_names=True)
    print('intended split and seat contacts',pairs)
    for a,b in pairs:assert tuple(sorted([a[:2],b[:2]])) in [('01','02'),('01','41'),('01','42'),('02','43'),('02','44')]
    folder=here/k/'YX'
    files=sorted((folder/'review-stl').glob('*.stl'))
    assert len(files)==5
    with ZipFile(folder/f'C19-{k}-review.zip','w',ZIP_DEFLATED) as out:
        for file in files:
            mesh=trimesh.load_mesh(file)
            assert mesh.is_volume and mesh.body_count==1
            out.write(file,'C19-'+k+'-'+file.name)
    print('5 closed single-body STL')
    for f in files[:2]:
        a=trimesh.load_mesh(f)
        b=trimesh.load_mesh(here.parent/'c18'/f.relative_to(here))
        assert a.identifier_hash==b.identifier_hash and np.allclose(a.bounds,b.bounds)
        for s,t in ((a,b),(b,a)):
            assert trimesh.proximity.closest_point(s,t.vertices)[1].max()<1e-5
        print(f.name,'C1.8 surface match')
    if k=='Side':
        with ZipFile(here/'C19-caps-only.zip','w',ZIP_DEFLATED) as out:
            for f in files[2:]:
                rear=here/'Rear/YX/review-stl'/f.name
                a,b=trimesh.load_mesh(f),trimesh.load_mesh(rear)
                assert a.identifier_hash==b.identifier_hash
                for s,t in ((a,b),(b,a)):
                    assert trimesh.proximity.closest_point(s,t.vertices)[1].max()<1e-5
                out.write(rear,'C19-'+f.name)
for k in ('Rear','Side'):check(k)
for length in [7,8,9,10]:
    reach=length-(15.95-11.37)
    print('M2x%d' % length,'reach',round(reach,2),'nut overlap',round(min(1.60,max(reach-1.50,0)),2),'tip margin',round(15.95-length-7.15,2))
print('Assume seat-to-split, split-to-pocket, blind depth and screw length each ±0.20 mm')
print('Min geometrical overlap',round(min(1.35,3.42-.2-.2-1.50-.2),2),'min bottoming clearance',round(.80-.2-.2-.2,2))
print('Slot AF 4.24 ±0.20 vs s_max=4.00 e_min=4.32. Check actual corner span > printed gap.')
