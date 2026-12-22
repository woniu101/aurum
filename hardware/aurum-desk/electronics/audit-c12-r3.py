"""C1.2 R2/R3 geometry only. Run from electronics. No impedance model."""
import csv, math
from pathlib import Path
from collections import defaultdict
import c1

m = c1.layout(True, True)
pads = []
for ref, (side,x,y,a) in m.POS.items():
    for num,u,v,w,h,*slot in m.LIB[m.pkg(ref)][1]:
        dx,dy = m.rotate(u,v,side,a)
        if ref=='J4' and h==1:
            h = .78 if num=='B12' else .86
        angle = math.radians(a if side=='F' else -a)
        pads.append((f'{ref}.{num}',x+dx,y+dy,w,h,math.cos(angle),math.sin(angle)))

def gap(via,pad):
    name,x,y,w,h,c,s = pad
    dx,dy = via[0]-x,via[1]-y
    return math.hypot(max(0,abs(dx*c+dy*s)-w/2),max(0,abs(dy*c-dx*s)-h/2))-.15

def read(folder,name):
    with (folder/name).open(encoding='utf-8-sig') as f:
        return {r['Ref']:r for r in csv.DictReader(f)}

for rev in ('r2','r3'):
    folder = Path('routed-c12-'+rev)/'Desk-C1.2-ETA'
    bom = read(folder,'assembly.csv')
    env = read(folder,'envelopes.csv')
    assert all(bom[r]['Rear']=='FIT' and bom[r]['Side']=='DNP' for r in ('J4','R40','R41'))
    assert all(bom[r]['Side']=='FIT' and bom[r]['Rear']=='DNP' for r in ('J3','R38','R39'))
    print(rev,'rear FIT verification flags:',*[r for r,b in bom.items() if b['Rear']=='FIT' and 'VERIFY' in b['Package']])
    print('U1 overhang, lateral SW2 gap:',float(env['U1']['zMax'])-31,17-float(env['SW2']['xMax']))
    vias, lengths = defaultdict(list), defaultdict(list)
    for line in Path(f'c12-traces-{rev}.txt').read_text().splitlines():
        n,w,l,x,y,k,u,v = line.split()
        p,q = (float(x),float(y)),(float(u),float(v))
        if l!=k:
            assert p==q
            vias[n].append(p)
        lengths[n].append(math.dist(p,q))
        # Conservative bounding box versus overhanging module above the notch.
        radius = .275 if l!=k else float(w)/2
        assert max(p[0],q[0])+radius<17 or max(p[1],q[1])+radius<31
    print('GND vias',len(vias['GND']),'min via drill to pad rectangle (mm, pad, via):',
          min((round(gap(v,p),4),p[0],v) for vs in vias.values() for v in vs for p in pads))
    for n in ('REAR_M','USB_DM','USB_DP'):
        print(n,'nearest GND via distances', [round(min(math.dist(v,g) for g in vias['GND']),3) for v in vias[n]])
    # Ordered segments specific to these two snapshots. Exclude R38/39 and
    # C23/24 stubs. The first 4 REAR segments join B to A. The R28 tap on
    # USB_DM intersects its diagonal 0.05 mm before the pad center in X/Y.
    assert [len(lengths[n]) for n in ('REAR_M','REAR_P','USB_M','USB_P','USB_DM','USB_DP')]==(
        [13,7,20,20,6,7] if rev=='r2' else [12,7,18,20,6,7])
    pair=[]
    for n,count in [('M',8 if rev=='r2' else 6),('P',14)]:
        rear,usb,mcu = [lengths[key+n] for key in ('REAR_','USB_','USB_D')]
        d=sum(rear[4:])+sum(usb[:count])+sum(mcu[2:])+(.05*math.sqrt(2) if n=='M' else 0)
        pair.append(d)
        print(n,'B/A projected copper mm',round(d,3),round(d+sum(rear[:4]),3),
              'selector stub mm',round(sum(usb[count:]),3))
    print('absolute projected difference',round(abs(pair[0]-pair[1]),3))

def corners(ref):
    side,x,y,a=m.POS[ref]
    w,h,_,off=m.LIB[m.pkg(ref)][0]
    return [(x+dx,y+dy) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))
            for dx,dy in [m.rotate(i*w/2,j*h/2+off,side,a)]]

def body_gap(a,b):
    # Test separating axes, then distances from vertices to opposite edges.
    separate=False
    dist=math.inf
    for poly,other in ((a,b),(b,a)):
        for (x,y),(u,v) in zip(poly,poly[1:]+poly[:1]):
            dx,dy=u-x,v-y
            length=math.hypot(dx,dy)
            def proj(p):
                return (p[0]-x)*dy-(p[1]-y)*dx
            if max(map(proj,poly))<min(map(proj,other)) or max(map(proj,other))<min(map(proj,poly)):
                separate=True
            for p in other:
                t=max(0,min(1,((p[0]-x)*dx+(p[1]-y)*dy)/length**2))
                dist=min(dist,math.dist(p,(x+t*dx,y+t*dy)))
    return dist if separate else 0

fit=[r for r in env if bom[r]['Rear']=='FIT']
gaps=sorted((round(body_gap(corners(r),corners(s)),4),r,s) for r in fit for s in fit if r<s and env[r]['Side']==env[s]['Side'])
print('Tight body gaps',gaps[:8])
for ref in ('J1','J4','U1','U2','U4','U5','R40'):
    print(ref,next(t for t in gaps if ref in t))
