"""Read-only C1.4 Rear Gerber geometry check. Requires Shapely 2, LCEDA full export and sample-c19.
Usage: python rear-release-check.py [path/to/full/Rear.zip]
Specific to this LCEDA Pro output. This is a nominal geometry screen, not factory CAM or an electrical test.
"""
import csv, hashlib, json, math, re, sys, zipfile
from pathlib import Path
from itertools import combinations
from collections import defaultdict
root = Path(__file__).resolve().parents[1]
sys.path.append(str(root / 'build/dfm15'))
sys.path.append(str(root / 'build/j1lib'))
import shapely as sg
from shapely.affinity import rotate
from shapely.geometry import Point, Polygon, LineString, box
from shapely.ops import nearest_points

sample = root.parent / 'sample-c19'
pcb = root / 'assembly-c14/Rear/Desk-C1.4-ETA'
upload = sample / '01-PCB/Aurum-Desk-C14-2L-Gerber.zip'
full = Path(sys.argv[1]) if len(sys.argv)>1 else root / 'build/c19-preflight/Rear.zip'

def active(raw):
    tools = {}
    for line in raw.splitlines():
        if not line or line.startswith(('G04',';')):
            continue
        m = re.fullmatch(r'%ADD(\d+)(.*)', line)
        if m:
            tools[m[1]] = m[2]
        else:
            yield 'use ' + tools[line[4:-1]] if line.startswith('G54D') else line

def rounded(shape, radius):
    return shape.buffer(radius, quad_segs=32)

def flash(x,y,kind,d):
    if kind=='RoundRect':
        w,a,b,c,f = d
        return rounded(Polygon([(x+a,y+b),(x+c,y+f),(x-a,y-b),(x-c,y-f)]), w/2)
    if kind=='C':
        return rounded(Point(x,y), d[0]/2)
    w,h = d[:2]
    if kind=='O':
        dx,dy = max(0,w-h)/2, max(0,h-w)/2
        return rounded(LineString([(x-dx,y-dy),(x+dx,y+dy)]), min(w,h)/2)
    assert kind in ('R','Rect')
    rect = box(x-w/2, y-h/2, x+w/2, y+h/2)
    return rotate(rect,d[2], origin=(x,y)) if kind=='Rect' else rect

def features(raw):
    assert '%FSLAX45Y45*%' in raw and '%MOMM*%' in raw and '%LP' not in raw
    tools = {i:(kind,list(map(float,v.split('X')))) for i,kind,v in
             re.findall(r'%ADD(\d+)(\w+),([.\dX-]+)\*%',raw)}
    region = None
    for line in raw.splitlines():
        if not line or line.startswith(('G04','G75','M02','%FS','%MO','%AM','%ADD')):
            continue
        if line=='G36*':
            assert region is None
            region = []
            continue
        if line=='G37*':
            assert region[0]==region[-1]
            # LCEDA represents voids via retraced segments within one contour.
            yield Polygon(region).buffer(0)
            region = None
            continue
        if line.startswith('G54D'):
            kind,d = tools[line[4:-1]]
            continue
        m = re.fullmatch(r'G0([123])X(-?\d+)Y(-?\d+)(?:I(-?\d+)J(-?\d+))?D0([123])\*',line)
        assert m,line
        now = (int(m[2])/1e5,int(m[3])/1e5)
        if m[6]=='3':
            assert region is None
            yield flash(*now,kind,d)
        elif m[6]=='2':
            if region is not None:
                assert not region
                region.append(now)
        else:
            path = [last]
            if m[1]!='1':
                cx,cy = last[0]+int(m[4])/1e5, last[1]+int(m[5])/1e5
                r = math.dist(last,(cx,cy))
                assert abs(r-math.dist(now,(cx,cy))) < .0001
                a = math.atan2(last[1]-cy,last[0]-cx)
                end = math.atan2(now[1]-cy,now[0]-cx)
                sign = 1 if m[1]=='3' else -1
                turn = sign*((sign*(end-a))%(2*math.pi) or 2*math.pi)
                count = max(2, math.ceil(abs(turn)*max(32,math.sqrt(r/.0004))))
                for i in range(1,count):
                    angle = a+turn*i/count
                    path.append((cx+r*math.cos(angle),cy+r*math.sin(angle)))
            path.append(now)
            if region is None:
                assert kind=='C'
                yield rounded(LineString(path),d[0]/2)
            else:
                region.extend(path[1:])
        last = now
    assert region is None

def holes(raw):
    assert 'METRIC,LZ' in raw
    tools = dict(re.findall(r'(T\d+)C([\d.]+)',raw))
    for line in raw.splitlines():
        if line in tools:
            w = float(tools[line])
        if line.startswith('X'):
            xy = tuple(map(float,re.findall(r'[XY](-?[\d.]+)',line)))
            assert len(xy)==(4 if 'G85' in line else 2)
            yield w,Point(xy) if len(xy)==2 else LineString([xy[:2],xy[2:]])

with zipfile.ZipFile(upload) as z, zipfile.ZipFile(full) as ref:
    assert z.testzip() is None and ref.testzip() is None and len(z.namelist())==9
    layers = {}
    for name in z.namelist():
        raw = z.read(name).decode()
        assert list(active(raw)) == list(active(ref.read(name).decode())),name
        layers[name.split('.')[-1] if not name.endswith('DRL') else name.split('_')[1]] = raw
    pins = json.loads(ref.read("FlyingProbeTesting.json"))['pins']['rows']
print('9 active layers match export. SHA256',hashlib.sha256(upload.read_bytes()).hexdigest())
assert hashlib.sha256('\n'.join(active(layers['GBO'])).encode()).hexdigest()=='39f62fb6d402cb6ab292c93cf760f9989d5cdb06a25e58c73de951053aaa50e7'
outline = Polygon([(int(x)/1e5,int(y)/1e5) for x,y in re.findall(r'G01X(-?\d+)Y(-?\d+)D0[12]',layers['GKO'])])
assert outline.is_valid and outline.bounds==(-27.,4.,38.9,35.)
plated = list(holes(layers['PTH']))
npth = list(holes(layers['NPTH']))
assert len(plated)==148 and len(npth)==8
j4 = [axis for w,axis in plated if w==.5 and axis.geom_type=='Point']
assert len(j4)==16
pairs = [(round(v.distance(u)-.5,5),v.x,u.x,v.y) for u,v in combinations(j4,2) if v.y==u.y]
print('J4 Ø0.50 edge gaps <0.45 mm (gap,x1,x2,y)',[p for p in pairs if p[0]<.45])

# Join positive-area copper at plated barrels. Verify further below that no drill
# cuts a trace into multiple pieces. No annular ring sizing here.
cuts = sg.union_all([rounded(axis,w/2) for w,axis in plated+npth])
islands,trees,masks = {},{},{}
for side in 'TB':
    cu = sg.union_all(list(features(layers['G'+side+'L'])))
    assert outline.covers(cu)
    bits = [g for g in sg.get_parts(cu) if g.area>1e-9]
    for i,g in enumerate(bits):
        assert g.difference(cuts).geom_type=='Polygon' and not cuts.covers(g), (side,i,g.bounds)
        islands[side,i] = g
    trees[side] = sg.STRtree(bits)
    masks[side] = list(features(layers['G'+side+'S']))
    mask = sg.union_all(masks[side])
    silk = sg.union_all(list(features(layers['G'+side+'O'])))
    print(side,len(bits),'copper islands; edge gap',round(outline.boundary.distance(cu),5),
          'silk vs openings mm²',round(silk.intersection(mask).area,6),'silk outside board mm²',round(silk.difference(outline).area,6))
    assert not silk.intersects(mask)
    outside = silk.difference(outline)
    if not outside.is_empty:
        print('silk outside bounds', outside.bounds)
        assert side=='B' and box(16.94,30.99,30.26,31.06).covers(outside)
    for w,axis in npth:
        assert cu.distance(axis)>=w/2, (side,axis)
    via_overlaps = sum(mask.distance(axis)<w/2 for w,axis in plated if w==.30)
    print(side,'via drill/mask overlaps',via_overlaps)
    assert via_overlaps == 0 and outline.boundary.distance(cu) >= .20
    if side=='T':
        windows=[]
        for i in range(1,25):
            r, = [r for r in pins if r[1]=='J1_'+str(i)]
            pt = Point(r[2]*.0254,r[3]*.0254)
            window, = [g for g in masks[side] if g.contains(pt)]
            windows.append(window)
        print('J1 minimum mask web as exported',round(min(a.distance(b) for a,b in combinations(windows,2)),5))

def locate(side,p):
    indices = trees[side].query(p,predicate='intersects')
    assert len(indices)==1,(side,p,indices)
    return side,int(indices[0])
parent = {k:k for k in islands}
def find(k):
    while parent[k]!=k:
        k=parent[k]
    return k
for w,axis in plated:
    x,y = (locate(side,axis.centroid) for side in 'TB')
    assert all(islands[k].covers(axis) for k in (x,y))
    parent[find(x)] = find(y)
pin_to_net,net_to_cu,cu_to_net = {},defaultdict(set),defaultdict(set)
for row in pins:
    pin,net = row[1],row[6]
    pt = Point(row[2]*.0254,row[3]*.0254)
    loc = find(locate(row[4],pt))
    assert pin_to_net.setdefault(pin,net)==net
    net_to_cu[net].add(loc)
    cu_to_net[loc].add(net)
with (pcb/'pins.csv').open(encoding='utf-8-sig') as f:
    target = {r['Ref']+'_'+r['Pin']:r['Net'] for r in csv.DictReader(f)}
assert len(target)==334 and len(pins)==381
for p,n in target.items():
    assert {q for q in target if pin_to_net[p]==pin_to_net[q]} == ({p} if n=='-' else {q for q in target if target[q]==n}),p
assert pin_to_net['U2_3']==pin_to_net['U2_9']=='GND'
opens = {net:v for net,v in net_to_cu.items() if len(v)!=1}
shorts = {k:v for k,v in cu_to_net.items() if len(v)!=1}
print(len(pins),'test rows,',len(target),'schematic pins,',len(net_to_cu),'net groups. Opens:',opens,'shorts:',shorts)
print('components without test points:',len(set(map(find,parent))-set(cu_to_net)))
assert not opens and not shorts and set(map(find,parent))==set(cu_to_net)
for side in 'TB':
    keys = [k for k in islands if k[0]==side]
    pairs = [(islands[i].distance(islands[j]),i,j) for i,j in combinations(keys,2)
             if find(i)!=find(j) and islands[i].dwithin(islands[j],.25)]
    gap,i,j = min(pairs)
    print(side,'nearest separate copper mm',round(gap,5),cu_to_net[find(i)],cu_to_net[find(j)],
          [p.wkt for p in nearest_points(islands[i],islands[j])])
    print(side,'pairs below 0.0999 mm:',sum(gap<.0999 for gap,i,j in pairs))
    assert gap>=.0999
