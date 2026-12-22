"""Check released C1.2 material choices, variant flags and nominal TEMP corners."""
import csv
import json
from itertools import product
from math import log
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from c12_parts import PARTS

for variant in ('Rear', 'Side'):
    board = here / variant / 'Desk-C1.2-ETA'
    with (board/'assembly.csv').open(encoding='utf-8-sig') as f:
        fit = {row['Ref']: row['Part'] for row in csv.DictReader(f) if row[variant]=='FIT'}
    sch = {}
    for page in board.rglob('*.esch2'):
        for line in page.read_text(encoding='utf8').splitlines():
            if '"Add into BOM"' not in line:
                continue
            data = json.loads(line.split('||')[1][:-1])
            attr = data['attributes']
            if attr['Add into BOM']=='yes':
                sch[data['title'].split()[0]] = attr['Manufacturer Part']
    assert fit == sch and len(fit)==86
    assert not {'JP1','R37','C25'}.intersection(fit)
    assert fit['Q1']=='SI1308EDL-T1-GE3' and fit['U3']=='TI TLV7041DBVR'
    pcb = next((board/'pcb').glob('*.epcb2')).read_text(encoding='utf8')
    base = here.parent/'routed-c12-r3'/board.name
    assert (board/'pins.csv').read_bytes()==(base/'pins.csv').read_bytes()
    attrs = {}
    for line in pcb.splitlines():
        if '"type":"ATTR"' in line:
            a = json.loads(line.split('||')[1][:-1])
            attrs.setdefault(a['parentId'], {})[a['key']] = a['value']
    items = {a.get('Designator'):a for a in attrs.values()}
    for ref,(value,part) in PARTS.items():
        assert fit[ref]==items[ref]['Manufacturer Part']==part
        assert items[ref]['Name']==value
    print(variant,len(fit),'fitted parts, SCH/PCB and pins OK')

for name, limits in [('cold',(.80,.82)),('hot',(.42,.45))]:
    temps = []
    for v,a,b,c,d in product(limits,*[(.99,1.01)]*4):
        rt = 6980*a*v/(1-v)-220*b
        temps.append(1/(1/298.15+log(rt/(10000*c))/(3950*d))-273.15)
    print(name, round(min(temps),2),round(max(temps),2),'degC, model only')
