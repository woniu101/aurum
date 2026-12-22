"""Insertion-depth sensitivity, not a connector specification. Units mm."""
from pathlib import Path
import runpy,itertools
def solve(name,ins=None):
    f=runpy.run_path(str(Path(__file__).resolve().parents[2]/'enclosure/c11/flex.py'))
    mouth,depth,span,height=(3.35,2.05,15.45,2.05) if name=='SH' else (3.425,2.10,16.05,2.0)
    if ins is not None:depth=ins
    stop=depth-mouth+3.35
    def case(l,w,d,o,s,i):
        return f['solve'](l,w,d,o,s,i)
    a,bridge,extra,wall,err=case(14.3,59.2,4.87,0,12.65,stop)
    path=f['path']
    tip=path(0,a)
    f.update(ROOT=a,X=tip[0],Z=tip[1],path=lambda v=0:path(v,a),mouth=mouth,span=span,height=height,ins=depth,name=name)
    cases=[case(*p) for p in itertools.product([14,14.6],[59,59.4],[4.77,4.97],[-.4,.4],[12.55,12.75],[stop-.1,stop+.1])]
    print(name,depth,'root bridge reserve wall offset',*[round(x,4) for x in [a,bridge,extra,wall,err]])
    print('64 corners',[(round(min(t),4),round(max(t),4)) for t in zip(*cases)])
    return f
if __name__=='__main__':
    solve('SH');solve('YX');solve('YX',3.4)
