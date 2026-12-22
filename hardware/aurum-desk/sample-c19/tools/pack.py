"""Package one bare PCB only. Coordinates are mm. No changes to fabrication primitives."""
from pathlib import Path
import math,hashlib,json,re,zipfile,csv,shutil,collections
root=Path(__file__).resolve().parents[1]
hw=root.parent
build=hw/'electronics/build/c19-preflight'
src=hw/'electronics/assembly-c14'
check=root/'checks'
check.mkdir(exist_ok=True)
log=[]
def note(*args):
    print(*args)
    log.append(' '.join(map(str,args)))
def clean(s):
    codes={}
    for l in s.splitlines():
        if not l or l.startswith(('G04',';')):continue
        match=re.match(r'%ADD(\d+)(.*)',l)
        if match:codes[match[1]]=match[2];continue
        if l.startswith('G54D'):l='use '+codes[l[4:-1]]
        yield l
def drills(s):
    assert 'METRIC,LZ' in s and s.strip().endswith('M30')
    tools=dict(re.findall(r'(T\d+)C([\d.]+)',s))
    for l in s.splitlines():
        if l in tools:tool=float(tools[l])
        if l.startswith('X'):
            xy=tuple(map(float,re.findall(r'[XY](-?[\d.]+)',l)))
            assert len(xy)==(4 if 'G85' in l else 2)
            yield tool,xy
def flashes(s):
    return {(int(x)/1e5,int(y)/1e5) for x,y in re.findall(r'X(-?\d+)Y(-?\d+)D03\*',s)}
packages={}
for k in ('Rear','Side'):
    data=json.loads((build/(k+'.json')).read_text())
    board=data['board']
    assert data['schematic']==dict(pages=7,errors=[]) and board['errors']==[]
    assert dict(board['pads']['U2'])['9']=='GND' and dict(board['pads']['JP1'])=={'1':'IN5','2':'CE_PULL'}
    shutil.copyfile(build/(k+'.json'),check/(k+'-drc.json'))
    with zipfile.ZipFile(build/(k+'.zip')) as z:
        assert z.testzip() is None
        pack={n:z.read(n) for n in z.namelist()}
    packages[k]=pack
    pins=json.loads(pack['FlyingProbeTesting.json'])['pins']['rows']
    nets={r[1]+'_'+r[2]:r[-1] for r in list(csv.reader((src/k/'Desk-C1.4-ETA/pins.csv').open(encoding='utf-8-sig')))[1:]}
    assert len(nets)==334
    fly={r[1]:r[6] for r in pins}
    assert all(fly[r[1]]==r[6] for r in pins)
    # Compare equivalence classes, allowing re-named nets and unconnected singletons.
    assert set(nets)<=set(fly)
    for p,net in nets.items():
        expected={p} if net=='-' else {q for q in nets if nets[q]==net}
        assert expected=={q for q in nets if fly[q]==fly[p]},p
    assert fly['U2_9']==fly['U2_3']=='GND'
    note(k,'pins matched by connectivity',len(nets),'BAT_SENSE_EN alias',fly['Q4_2'],'U2 EP to GND')
    note('DRC',board['errors'],'pages',data['schematic']['pages'],'lines/vias/pours',board['traces'],board['vias'],board['pours'])
pack=packages['Rear']
def layer(ext):
    n,=[k for k in pack if k.endswith('.'+ext)]
    return pack[n].decode()
for n in pack:
    if n.endswith(('.json','.txt')):continue
    assert list(clean(pack[n].decode()))==list(clean(packages['Side'][n].decode())),n
    note('equal active data',n)
# Compare actual drawing commands with the reviewed back view, ignoring unused tools.
silk=hashlib.sha256('\n'.join(clean(layer('GBO'))).encode()).hexdigest()
assert silk=='39f62fb6d402cb6ab292c93cf760f9989d5cdb06a25e58c73de951053aaa50e7', 'Recheck GBO from physical bottom before updating the C1.4 reference'
note('GBO matches legible C1.4 bottom view',silk)
outline=layer('GKO')
xy=[(int(x)/1e5,int(y)/1e5) for x,y in re.findall(r'G01X(-?\d+)Y(-?\d+)D0[12]',outline)]
assert xy[0]==xy[-1] and outline.count('D02*')==1 and len(xy)==13
assert all((x1==x2) != (y1==y2) for (x1,y1),(x2,y2) in zip(xy,xy[1:]))
x,y=zip(*xy)
assert (max(x)-min(x),max(y)-min(y))==(65.9,31.)
note('one closed outline mm',xy)
P,N,V=[list(drills(pack['Drill_'+n+'.DRL'].decode())) for n in ('PTH_Through','NPTH_Through','PTH_Through_Via')]
assert len(P)==148 and len(set(P))==148 and len(V)==len(set(V))==124 and set(V)<set(P)
assert len(set(N))==len(N)==8 and not set(N)&set(P)
assert sum(len(q)==4 for d,q in P)==8
for desc,t in [('Plated',P),('Nonplated',N)]:
    note(desc,'(tool mm, type)',dict(collections.Counter((d,'slot' if len(q)==4 else 'round') for d,q in t)))
via={q for d,q in V}
for k in ('GTL','GBL'):
    s=layer(k)
    assert 'G04 Copper Start' in s and 'G04 Copper End' in s
    assert flashes(s.split('G04 Via Start')[1].split('G04 Via End')[0])==via
    circ=dict(re.findall(r'%ADD(\d+)C,([\d.]+)\*%',s))
    widths={float(circ[i]) for i in re.findall(r'G54D(\d+)',s.split('G04 Track Start')[1])}
    note(k,'track widths mm',sorted(widths))
for k in ('GTS','GBS'):
    s=layer(k)
    assert not via&flashes(s)
    note(k,'mask flashes',s.count('D03*'),'no via-centred opening')
assert '%ADD31Rect,0.32X1.35X78.0*%' in layer('GTL')
assert layer('GTL').split('G54D31*')[1].split('G54D')[0].count('D03*')==24
s=layer('GTS')
code,diam=re.search(r'%ADD(\d+)RoundRect,([\d.]+)X-0.69352X-0.01616X-0.62698X0.29684',s).groups()
assert s.split('G54D'+code+'*')[1].split('G54D')[0].count('D03*')==24
note('J1 24 pads. nominal mask web mm',round(.5-.32-float(diam),4))
order=root/'01-PCB'
order.mkdir(exist_ok=True)
file=order/'Aurum-Desk-C14-2L-Gerber.zip'
with zipfile.ZipFile(file,'w',zipfile.ZIP_DEFLATED) as z:
    for n,b in pack.items():
        if n.split('.')[-1] in ('GTL','GBL','GTO','GBO','GTS','GBS','GKO') or n in ('Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL'):
            z.writestr(n,b)
with zipfile.ZipFile(file) as z:
    assert len(z.namelist())==9 and z.testzip() is None
    for n in z.namelist():assert z.read(n)==pack[n]
note('upload',file.name,hashlib.sha256(file.read_bytes()).hexdigest())
for kind,target in [('Rear','02-SLA-Rear'),('Side','03-Alternative-Side')]:
    folder=root/target
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(hw/f'enclosure/c19/{kind}/YX/C19-{kind}-review.zip') as z:
        assert len(z.namelist())==5 and z.testzip() is None
        for n in z.namelist():
            assert Path(n).name==n and n.endswith('.stl')
            b=z.read(n)
            assert b==(hw/f'enclosure/c19/{kind}/YX/review-stl'/n.split('-',2)[-1]).read_bytes()
            (folder/n).write_bytes(b)
            note(target,n,len(b))
(check/'gerber.txt').write_text('\n'.join(log)+'\n',encoding='utf8')
