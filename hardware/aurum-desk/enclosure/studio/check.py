"""Independent checks on A1 exported pad data and C1 proposals. Does not modify EDA."""
from pathlib import Path
import json
from math import pi, cos, sin
from itertools import combinations

root = Path(__file__).resolve().parents[2]
boards = json.JSONDecoder().raw_decode(
    (root / 'electronics/Desk-Layout.html').read_text(encoding='utf-8').split('const boards=')[1]
)[0]

def pads(board):
    for r, comp in board.items():
        for p, x, z, X, Z, net, slot in comp['pads']:
            yield r, str(p), comp['side'], net, (x, z, X, Z)

for variant, board in boards.items():
    nets = {r+'.'+p:net for r, p, _, net, _ in pads(board)}
    for signal, names in {
        'USB_M':'J3.A7 J3.B7 R28.1', 'USB_P':'J3.A6 J3.B6 R29.1',
        'USB_DM':'R28.2 U1.26', 'USB_DP':'R29.2 U1.27',
        'STRAP8':'R11.2 U1.22', 'BOOT_N':'R12.2 U1.23 TP10.1',
        'EN':'R9.2 U1.8 TP9.1', 'MCU_3V3':'R9.1 R11.1 R12.1',
        'RXD0':'U1.30 TP11.1', 'TXD0':'U1.31 TP12.1',
        'KEY_PAIR':'U1.6 SW3.1', 'GND':'TP1.1 R25.2 R26.2 SW3.2',
        'CC1':'J3.A5 R25.1', 'CC2':'J3.B5 R26.1', 'BUCK_EN':'SW4.2 U4.1'
    }.items():
        for ref in names.split():
            assert nets[ref] == signal, (variant, ref, signal)
    print(variant, 'A1 pad nets OK. SW3 is KEY_PAIR, not BOOT_N.')

def overlaps(a,b):
    return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]

shift = dict(J3=7.9, U5=7.9, R25=7.9, R26=7.9, SW4=-5)
seats = [(-26.75,4,-25.35,5.44),(12.35,4,15.25,5.12),
         (-25.8,33.55,-22.8,35),(-5.35,33.6,-3.5,35)]
rects=[]
for r,p,side,net,(x,z,X,Z) in pads(boards['ETA']):
    d = shift.get(r,0)
    if d>0:z,Z=z+.72,Z+.72
    rect=(x+d,z,X+d,Z)
    if r=='J3':
        assert rect[2]<=38.9-.45 and 7.20+.59<=z<Z<=18.25-.59
    assert not any(overlaps(rect,q) for q in seats), (r,p,'seat')
    rects.append((r,p,side,rect))
for (r,p,s,a),(u,q,t,b) in combinations(rects,2):
    if s==t and r!=u and (r in shift or u in shift):
        assert not overlaps(a,b), (r,p,u,q)
print('C1 ETA shifted pads and four seats: no rectangular pad overlap. No trace or tolerance check.')
offset=(59.2-48.55)/2-(.45+1.45+.4+.4)
assert abs(offset-2.625)<1e-6
a=pi/15
assert (75-49.7)/2>12 and (40/cos(a)-24.9)/2>7.9
assert min((10.2-8.94)/2,(5.5-4.26)/2)>.6
assert min((10-6)/2-.8-.53,(7.2-6)/2,(5-3.8)/2)>.59
for n in [-1,0,1]:
    y0=3.4*cos(a)+(20/cos(a)-.20+n*6.25)*sin(a)
    straight=6+(14.30-6-(12.65-y0)-(pi-2)*1.1)/2
    print('FPC', n, 'straight',round(straight,3),'shortest residual vs 6.50',round(straight-.15-6.5,3))
for name in ['idf-mini','idf-lv']:
    h=root/'firmware/build'/name/'config/sdkconfig.h'
    if h.exists():
        t=h.read_text()
        assert '#define CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG 1' in t
        assert '#define CONFIG_IDF_TARGET "esp32c3"' in t
        print(name, 'C3 USB console OK')
    else:
        print(name, 'config not built, skipped')
