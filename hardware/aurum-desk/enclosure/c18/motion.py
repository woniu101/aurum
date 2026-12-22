"""Check exported C1.8 meshes. Contact at the split and seating surfaces is intentional."""
import sys,math,json
from pathlib import Path
here=Path(__file__).resolve().parent
temp=here.parents[1]/'electronics/build'
sys.path.insert(0,str(temp/'dfm15'))
sys.path.append(str(temp/'j1lib'))
import numpy as np,trimesh
from trimesh.collision import CollisionManager
from trimesh.transformations import rotation_matrix,translation_matrix
def run(kind):
    mesh={}
    for l in (temp/'mesh18-hex'/(kind+'.jsonl')).read_text().splitlines():
        name,p,t=json.loads(l)
        mesh[name]=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)),process=False)
    def manager(names):
        m=CollisionManager()
        for n in names:m.add_object(n,mesh[n])
        return m
    def group(keys):return [n for n in mesh if n[:2] in keys]
    front=group(['01'])[0]
    fixed=sorted(group(['02','23','24','28']))
    inserts=group(['41','42'])
    screws=group(['43','44'])
    assert len(inserts)==len(screws)==2
    module=[n for n in mesh if n not in fixed+[front]+inserts+screws]
    def sweep(label,static,moving,poses):
        obstacles=manager(static)
        parts=manager(moving)
        found={}
        for value,mat in poses:
            for n in moving:parts.set_transform(n,mat)
            hit,pairs,contacts=parts.in_collision_other(obstacles,return_names=True,return_data=True)
            for pair in pairs:
                ns=tuple(sorted(pair))
                if ns not in found:found[ns]=[value,value]
                found[ns][1]=value
        print(label,len(poses),found)
        return found
    print(kind)
    linear=[(d,translation_matrix([0,-d,0])) for d in np.arange(28,0,-.1).round(4)]
    # Load each cap from the open front below the roof, then lift into its aperture.
    feed=[((d,5.5),translation_matrix([0,-d,-5.5])) for d in np.arange(21,0,-.1).round(4)]
    feed += [((0,d),translation_matrix([0,0,-d])) for d in np.arange(5.5,.001,-.05).round(4)]
    stops=[]
    for i in [3,1,2]:
        stops.append(sweep(f'cap {fixed[i]}',[fixed[0]]+[fixed[n] for n in [3,1,2][:len(stops)]],[fixed[i]],feed))
    a=sweep('module',fixed,module,linear)
    def turn(deg,gap=0):return translation_matrix([0,-gap,0])@rotation_matrix(-math.radians(deg),[1,0,0],[0,10.45,40])
    poses=[(round(i,3),turn(6.5,i)) for i in np.arange(22,0,-.1)]+[(-round(i,3),turn(i)) for i in np.arange(6.5,0,-.05)]
    b=sweep('bezel',fixed+module,[front]+inserts,poses)
    # Linear motion inside the case excluding intentional contact with the stem.
    for cap in group(['23','24']):
        stops.append(sweep('press '+cap,[fixed[0]]+[k for k in module if not k.startswith('Stem')],[cap],[(v,translation_matrix([0,0,-v])) for v in np.arange(.01,.56,.01)]))
    stops.append(sweep('slider',[fixed[0]]+[k for k in module if not k.startswith('Slider')],group(['28']),[(v,translation_matrix([v-.85,0,-.01])) for v in np.linspace(-1.4,1.4,113)]))
    stops.append(sweep('fasteners',fixed+module+[front]+inserts,screws,[(d,translation_matrix([0,d,0])) for d in np.arange(19,0,-.05)]))
    # Follow the two inside feed paths before installing the display.
    for nut,xsign in zip(sorted(inserts),[1,-1]):
        feed=[(round(i,3),translation_matrix([6.35*xsign,i,3.25])) for i in np.arange(6,-.16,-.05)]
        feed += [(round(i,3),translation_matrix([6.35*xsign,-.15,i])) for i in np.arange(3.20,-.01,-.05)]
        feed += [(round(i,3),translation_matrix([i*xsign,-.15,0])) for i in np.arange(6.30,-.01,-.05)]
        stops.append(sweep('feed '+nut,[front],[nut],feed))
    assert not any([a,b,*stops])
    return a,b
if __name__=='__main__':
    for k in sys.argv[1:] or ['Rear','Side']:run(k)

