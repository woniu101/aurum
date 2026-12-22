"""GDEY0213B74, mm. Analytical fit screen only. No strain or manufacturing approval."""
import csv
import math
from itertools import product
from pathlib import Path

board = Path(__file__).resolve().parents[2] / 'electronics' / 'Desk-C1-ETA'
with (board / 'envelopes.csv').open(encoding='utf-8-sig') as f:
    front = {r['Ref']: tuple(float(r[k]) for k in ('xMin','zMin','xMax','zMax'))
             for r in csv.DictReader(f) if r['Side']=='F'}
with (board / 'placement-review.csv').open(encoding='utf-8-sig') as f:
    j = next(r for r in csv.DictReader(f) if r['Ref']=='J1')
assert (float(j['FusionX_mm']),float(j['FusionZ_mm']),float(j['SideCCW_deg'])) == (-21.1,19.4,-90)
angle = math.radians(12)
c, s = math.cos(angle), math.sin(angle)
half = 12.50/2
y_slot, x_tip = 12.65, front['J1'][0]+2.05  # provisional insertion from fit.py
wall = -32.875

def origin(v, depth=4.5, offset=8.15, height=29.2):
    local = 20/c + height/2-offset-half+v
    return depth*c+local*s, local*c-depth*s

def old(v, length, width=59.2, depth=4.5, offset=8.15, height=29.2):
    # Two quarter circles per strip. This does not ensure a developable surface.
    y,_ = origin(v,depth,offset,height)
    radius=1.10
    dx=x_tip+width/2
    root=(length-dx-(y_slot-y)-(math.pi-2)*radius)/2
    return root, root+dx-6.5, -width/2-root-radius-.06-wall

def alternative(v):
    # One cylindrical bend about the tilted glass edge, another about vertical Z.
    # Distances below follow a longitudinal fibre on the neutral surface.
    r, root = 1.0, 1.25
    y,z=origin(v,4.75)
    bridge=(y_slot-y-r*c-r)/c
    arc=math.pi*r/2
    back=14.30-root-arc-bridge-arc/c
    x_end=-29.6-root+r+c*back
    z_end=z-s*(r+bridge+arc/c+back)
    return x_end,z_end,bridge,back-6.50

def conflicts(x,z):
    # Separating axes for the rotated connector body and axis-aligned components.
    # Connector origin is .69 ahead of the body's centre. Pads and PCB edge omitted.
    x,z=x-.69*c,z+.69*s
    for ref,(a,b,A,B) in front.items():
        if ref=='J1': continue
        dx,dz=(A+a)/2-x,(B+b)/2-z
        if all(abs(dx*u+dz*v) < abs(u)*(A-a)/2+abs(v)*(B-b)/2+
               abs(u*c-v*s)*2.66+abs(u*s+v*c)*7.725
               for u,v in [(1,0),(0,1),(c,-s),(s,c)]):
            yield ref

print('C1: root straight, margin over 6.50 stiffener, wall clearance (mm)')
for v in (-half,0,half):
    for length in (14.0,14.3,14.6):
        print(f'v={v:+.2f} L={length:.1f}',*(f'{q:.3f}' for q in old(v,length)))
corners = [old(*args) for args in product((-half,half),(14,14.6),(59,59.4),
           (4.4,4.6),(7.85,8.45),(29,29.4))]
print('C1 independent corner minima',*(round(min(v),3) for v in zip(*corners)))
print('C1 minimum root at longest tail, nominal glass',round(old(-half,14.6)[0],3))
print('Window nominal margins', round((49.7-48.55)/2,4),round((24.9-23.7046)/2,4))
x,z,_,_=alternative(0)
for v in (-half,half):
    X,Z,bridge,reserve=alternative(v)
    assert math.isclose(X,x+s*v) and math.isclose(Z,z+c*v)
    print('Study edge, bridge, stiffener reserve', v, round(bridge,3), round(reserve,3))
X,Z=x+1.3*c,z-1.3*s
print('Study J1 origin X, Z, rotation',round(X,3),round(Z,3),-102)
print('Study body conflicts with current components',sorted(conflicts(X,Z)))
