"""Check the C1.2 EDA export against the supplied YX H10 drawing, then refresh review tables."""
import csv
from math import pi
import json
from pathlib import Path
import shutil
import sys

root=Path(__file__).resolve().parent
src=(Path(sys.argv[1]) if len(sys.argv)>1 else root)/'Desk-C1.2-ETA'
pcb=next((src/'pcb').glob('*.epcb2')).read_text(encoding='utf8')
fp=pcb.split('"title":"YX-16P-H10-FORK"',1)[1].split('"type":"DOCHEAD"',1)[0]
pads={}
for row in fp.splitlines():
    if row.startswith('{"type":"PAD"'):
        p=json.loads(row.split('||')[1].rstrip('|'))
        assert p['num'] not in pads
        pads[p['num']]=p
assert len(pads)==20, len(pads)
def check(n,x,y,w,h):
    p=pads[n]
    hole=p['hole']
    assert p['layerId']==12 and p['plated'] and p['relativeAngle']==0
    assert hole['holeType']==('ROUND' if w==h else 'SLOT')
    for mil,mm in zip([p['centerX'],p['centerY'],hole['width'],hole['height']],[x,y,w,h]):
        assert abs(mil*.0254-mm)<.001,(n,mil,mm)

def read(name):
    with (src/name).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

nets={r['Pin']:r['Net'] for r in read('pins.csv') if r['Ref']=='J4'}
for row,z,signals in [('A1 A4 A5 A6 A7 A8 A9 A12',.7,'GND VBUS CC1 REAR_P REAR_M - VBUS GND'),
                      ('B12 B9 B8 B7 B6 B5 B4 B1',-.7,'GND VBUS - REAR_M REAR_P CC2 VBUS GND')]:
    for n,net,x in zip(row.split(),signals.split(),[-3.25,-2.3,-1.35,-.45,.45,1.35,2.3,3.25]):
        check(n,x,z,.50,.50)
        assert nets[n]==net,n
for i,(x,z) in enumerate([(-2,1.93),(2,1.93),(2,-1.93),(-2,-1.93)],17):
    check(str(i),x,z,1.60,.50)
a={r['Ref']:r for r in read('assembly.csv')}
assert a['J4']['Package']=='YX-16P-H10-FORK'
assert all(a[r]['Rear']=='DNP' for r in ['J3','R38','R39','JP1'])
assert all(a[r]['Rear']=='FIT' for r in ['J4','R40','R41'])
print('J4 drawing: 16 plated holes, 4 plated slots, 16 pin functions and rear BOM OK')
# DRC and manufacturing limits are separate. Check the minimum radial copper at the hole.
ring={n:round(.0254*min(p['defaultPad'][k]-p['hole'][k] for k in ('width','height'))/2,4)
      for n,p in pads.items()}
thin=[n for n,w in ring.items() if w<.18]
if thin:
    print('HOLD PCB / JLC 2-layer 1oz: minimum J4 ring',min(ring.values()),'mm < 0.18 mm:',*thin)
# Pad length adds solderable copper, but cannot fix the narrow sides.
def mm(v):
    return round(v*.0254,4)

def signal(p):
    assert p['defaultPad']['padType']=='OVAL'
    w,h=[mm(p['defaultPad'][k]) for k in ('width','height')]
    assert h>=w
    return mm(p['centerX']),w,h

line=sorted(signal(p) for n,p in pads.items() if n.startswith('A'))
other=sorted(signal(p) for n,p in pads.items() if n.startswith('B'))
routed='"type":"LINE"' in pcb
for n,p in pads.items():
    if n[0] not in 'AB':continue
    x,w,h=signal(p)
    assert w==(.78 if abs(x)>=2.3 else .73)
    assert h==((.78 if n=='B12' else .86) if routed else 1.0)
assert [v[:2] for v in line]==[v[:2] for v in other]
gap=min(b-a-(w1+w2)/2 for (a,w1,_),(b,w2,_) in zip(line,line[1:]))
assert round(gap,4)>=.17 and max(h for _,_,h in line)<=1.0
area=sum(pi*(w*w-.5**2)/4+w*(h-w) for _,w,h in line+other)
print('J4 same-row gap',round(gap,4),'mm. Annular area vs old round pads',
      round(area/(16*pi*(.73**2-.5**2)/4),3),'x')
side=src.parent/'Desk-C1.2-Side-ETA'
if side.is_dir():
    text=next((side/'pcb').glob('*.epcb2')).read_text(encoding='utf8')
    assert 'YX-16P-H10-FORK' not in text
    with (side/'assembly.csv').open(encoding='utf-8-sig') as f:
        bom={r['Ref']:r['Side'] for r in csv.DictReader(f)}
    assert not set(bom).intersection(('J4','R38','R39','R40','R41'))
    assert bom['J3']=='FIT' and bom['JP1']=='DNP'
    widths=[]
    for row in text.splitlines():
        if not row.startswith('{"type":"PAD"'):continue
        pad=json.loads(row.split('||')[1].rstrip('|'))
        hole=pad['hole']
        if not hole or not pad['plated']:continue
        assert pad['relativeAngle']==90 and hole['holeType']=='SLOT'
        widths.append(min(mm(pad['defaultPad'][k]-hole[m])/2
                          for k,m in [('width','height'),('height','width')]))
    assert len(widths)==4 and min(widths)>=.25,widths
    print('Dedicated side board: J3 plated slot rings (mm)',widths)
if routed:sys.exit(0)
out=src.parent/'Desk-C1.2-review'
out.mkdir(exist_ok=True)
for name in ('assembly.csv','placement-review.csv','envelopes.csv'):
    shutil.copyfile(src/name,out/name)
with (out/'usb-purchase.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f)
    w.writerow(['位号','店铺','淘宝规格','单机用量','标称高度毫米','链接','单价','状态'])
    w.writerow(['J4','优信电子',a['J4']['Part'],1,10,'https://item.taobao.com/item.htm?id=573090887123','待核','按 PDF 建封装，待核焊环与实插'])

