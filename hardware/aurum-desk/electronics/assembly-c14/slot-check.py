"""Check all imported J3 triangles within the PCB slab against its four slots and two holes."""
from pathlib import Path
import json,math
root=Path(__file__).resolve().parent
p=root.parent/'build/mesh14/Side.jsonl'
# The profile of an oval slot is a line with a circular sweep.
tools=[(x,z,(length-.60)/2,.30) for x,length in ((33.345,1.7),(37.525,1.2)) for z in (8.4,17.04)]+[(33.845,z,0,.375) for z in (9.845,15.595)]
mins=[1]*6
counts=[0]*6
surfaces=0
def clip(t):
    for a,b in zip(t,t[1:]+t[:1]):
        if a[1]>=13.501:yield a
        if (a[1]<13.501)!=(b[1]<13.501):
            u=(13.501-a[1])/(b[1]-a[1])
            yield tuple(i+u*(j-i) for i,j in zip(a,b))
def gap(pt,slot):
    x,y,z=pt
    a,b,d,r=slot
    return r-math.hypot(max(0,abs(x-a)-d),z-b)
for line in p.open():
    name,pts,idx=json.loads(line)
    if not name.startswith('EDA J3 '):continue
    surfaces+=int('surface' in name)
    vertices=list(zip(*[iter(pts)]*3))
    for tri in zip(*[iter(idx)]*3):
        t=list(clip([vertices[i] for i in tri]))
        if not t:continue
        assert max(v[1] for v in t)<15.10
        margins=[min(gap(v,q) for v in t) for q in tools]
        j=margins.index(max(margins))
        assert margins[j]>0,(name,t,margins)
        counts[j]+=1
        mins[j]=min(mins[j],margins[j])
assert surfaces==9 and min(counts)>0
for q,v,n in zip(tools,mins,counts):print(q[:2],round(v,4),'mm',n,'triangles')
