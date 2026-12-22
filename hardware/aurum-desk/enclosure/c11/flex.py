"""C1.1 neutral surface. mm in Fusion X,Y,Z. No adsk dependency."""
import math
from itertools import product
ANGLE=12
C,S=math.cos(math.radians(ANGLE)),math.sin(math.radians(ANGLE))
DEPTH=4.87
HALF=6.25
SLOT=12.65
LENGTH=14.30
R=.95
ROOT=1.25
INSERT=2.05
ARC=math.pi*R/2
H=20/C+.20

def path(v=0, a=ROOT, length=LENGTH, width=59.2, depth=DEPTH, offset=0, slot=SLOT):
    # First bend around the glass edge, second around vertical Z.
    y,z=depth*C+(H+v+offset)*S,(H+v+offset)*C-depth*S
    bridge=(slot-y-R*C-R)/C
    back=length-a-ARC-bridge-ARC/C
    x_end=-width/2-a+C*back
    z_end=z-S*(R+bridge+ARC/C+back)
    return x_end,z_end,bridge,back

X,Z=path()[:2]
JX,JZ=X+C*(3.35-INSERT),Z-S*(3.35-INSERT)
J1=('F',round(JX,4),round(JZ,4),-90-ANGLE)
def solve(length,width,depth,offset,slot,insertion):
    # Permit root straight to vary to meet the insertion stop along its normal.
    # Residual lateral error is retained, never absorbed into a wider slot.
    def point(a):return path(0,a,length,width,depth,offset,slot)
    x,z=point(ROOT)[:2]
    a=ROOT+((x-X)*C-(z-Z)*S-(insertion-INSERT))/(1+C)
    x,z,span,back=point(a)
    assert abs((x-X)*C-(z-Z)*S-(insertion-INSERT))<1e-8
    return (a,span-HALF*S/C,back-HALF*S/C-6.5,32.875-width/2-a-R-.06,
            (x-X)*S+(z-Z)*C)
if __name__=='__main__':
    for i in range(101):
        v=HALF*(i/50-1)
        x,z,span,back=path(v)
        assert abs(x-X-v*S)<1e-8 and abs(z-Z-v*C)<1e-8
        assert span>0 and back>6.5
        assert abs(ROOT+ARC+span+ARC/C+back-LENGTH)<1e-9
    print('J1',J1,'tip',X,Z)
    print('root, min bridge, reserve after 6.50, wall, lateral mismatch')
    for l in (14,14.3,14.6):
        print(l,*[round(n,4) for n in solve(l,59.2,DEPTH,0,SLOT,INSERT)])
    for label,slot,ins in [('panel',[SLOT],[INSERT]),('sensitivity',[SLOT-.1,SLOT+.1],[INSERT-.1,INSERT+.1])]:
        cases=[solve(*p) for p in product([14,14.6],[59,59.4],[DEPTH-.1,DEPTH+.1],[-.4,.4],slot,ins)]
        print(label,len(cases),[(round(min(k),4),round(max(k),4)) for k in zip(*cases)])

