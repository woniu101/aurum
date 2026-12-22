"""Bias-aware cold plug-in charge budget. Run with Python 3.9+, no hardware.
Use files from the Samsung web library as inputs, not rated C times V.
"""
import argparse
import csv
import json
from pathlib import Path
from urllib.request import urlopen

here = Path(__file__).resolve().parent
url = "https://weblib.samsungsem.com/mlcc/mlcc-ec-data-sheet.do?partNumber="


def curve(part, uf, path):
    raw = path.read_text(encoding='utf8') if path else urlopen(url+part,timeout=40).read().decode()
    raw=raw.replace('\r\n','\n')
    start = raw.index('{\n  "graphType" : "DCBias"')
    graph = json.JSONDecoder().raw_decode(raw[start:])[0]
    data, = graph['selectPartsList']
    assert data['partsName']==part and (data['degC'], data['dsDcFre'], data['dsDcSign'])==(25,1000,1)
    line, = data['chartList']
    assert line['asixYOption']=='DeltaC'
    pts = [(float(p['x']),uf*(1+float(p['y'])/100)) for p in line['data']]
    pts.sort()  # The vendor table contains out-of-order voltages above 6 V.
    assert pts[0]==(0,uf) and pts[-1][0]>=5.5
    assert all(x1<x2 and c>0 for (x1,c),(x2,_) in zip(pts,pts[1:]))

    def cap_q(v):
        """Return local differential capacitance in uF and integral from zero in uC."""
        q = 0.
        for (x,a),(end,b) in zip(pts,pts[1:]):
            dv = min(end,v)-x
            c = a+(b-a)*dv/(end-x)
            q += dv*(a+c)/2
            if end>=v:
                return c,q
        raise ValueError(v)
    return cap_q


def check_projects():
    for k in ('Rear','Side'):
        folder=here/k/'Desk-C1.4-ETA'
        with (folder/'assembly.csv').open(encoding='utf-8-sig') as f:
            parts={r['Ref']:r['Part'] for r in csv.DictReader(f) if r[k]=='FIT'}
        with (folder/'pins.csv').open(encoding='utf-8-sig') as f:
            pins={(r['Ref'],r['Pin']):r['Net'] for r in csv.DictReader(f)}
        assert parts['C4']=='CL10A475KA8NQNC'
        assert 'JP1' not in parts and parts['D4'].endswith('SS14')
        assert pins['U2','9']==pins['U2','3']=='GND' and pins['U2','4']=='IN5'
        assert pins['D4','1']=='SYS' and pins['D4','2']=='IN5'
        for rail,bulk,small in [('IN5','C21','C14'),('SYS','C22','C15')]:
            assert parts[bulk]=='CL10A106MA8NRNC' and parts[small]=='CC0603KRX7R9BB104'
            assert {r for (r,p),n in pins.items() if r.startswith('C') and n==rail}=={bulk,small}
            assert pins[bulk,'2']==pins[small,'2']=='GND'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--new',type=Path)
    parser.add_argument('--old',type=Path)
    args=parser.parse_args()
    check_projects()
    new = curve('CL10A106MA8NRN',10,args.new)
    old = curve('CL10A475KA8NQN',4.7,args.old)
    print('25 C 1 kHz 1 Vrms; C in uF and Q in uC; not a USB compliance measurement')
    print('V_IN5  C21_old C21_new  Q21_new Q_IN5  Q_SYS  Q_total_old Q_total_new')
    for v in (4.75,5,5.25,5.5):
        c,q=new(v)
        prior,prev_q=old(v)
        # Cold startup, no battery. D4 forward drop 0.30 V scenario.
        qin=q+.1*v
        sys=v-.30
        qsys=new(sys)[1]+.1*sys
        print(' '.join(f'{x:.3f}' for x in (v,prior,c,q,qin,qsys,qin+qsys-q+prev_q,qin+qsys)))
    assert 4.71 < new(5)[0] < 4.72
    print('V_IN5=5; precharge SYS, V_f, delta Q_IN5+SYS, mean capacitor current A at 100us / 1ms')
    for start,vf in [(0,.2),(0,.3),(0,.5),(3.7,.3),(4.2,.3)]:
        sys=5-vf
        q=new(5)[1]+.5+new(sys)[1]-new(start)[1]+.1*(sys-start)
        print(start,vf,round(q,3),round(q/100,4),round(q/1000,4))
