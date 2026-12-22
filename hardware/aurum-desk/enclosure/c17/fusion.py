"""C1.7, mm. Assemble C1.4 electronics into a matched front and rear pair."""
from pathlib import Path
here=Path(__file__).resolve().parent
eda=here.parents[1]/'electronics/assembly-c14'
import runpy
base=runpy.run_path(str(here.parent/'c16/fusion.py'))['revise']
def revise(s):
    s=base(s)
    for old,new in [
        ('24.8 if yx else 25.3','25.0 if yx else 25.3'),
        ('23.30 if yx','23.50 if yx'),
        ('-26.75,-25.35','-27.05,-25.65'),
        ('11.11,13.25','11.11,13.10'),('12.1,13.25','12.1,13.10'),
        ('15.35,24.7','15.50,24.7'),('13.55,15.5,1.9','13.55,15.65,1.9'),
        ('13.55,15.5,35.3','13.55,15.65,35.3'),
        ('-27.30,11.55','-27.43,11.55'),('31.30,38.5','31.43,38.5'),
        ('15.45,6.90,18.55','15.65,6.75,18.72'),('37.9,39.125','37.9,39.30'),('40.0,44,6.77','40.15,44,6.77'),
        ('15.65,35.3,38.1','15.65,35.40,38.1'),('15.65,1.9,3.7','15.65,1.9,3.60'),
        ('35.70-drop','35.80-drop'),('press+.20 if press','press+.30 if press'),
        ('35.60-drop','35.75-drop')]:
        assert old in s,old
        s=s.replace(old,new)
    return s
def check(kind):
    src=eda/'fusion-fit.py'
    code=src.read_text(encoding='utf8').replace('out=here/kind/connector','out=directory/kind/connector').replace("out.parent/'board.step'","here/kind/'board.step'").replace("out.parent/'Desk-C1.4-ETA'","here/kind/'Desk-C1.4-ETA'").replace('parts=parts,sheets=sheets','here=here,kind=kind,parts=parts,sheets=sheets')
    code=code.replace('    exec(compile(s,','    s=revise(s)\n    exec(compile(s,').replace('(-.85,-.35,.25,True),(.85,.35,.25,True),(0,0,.15,True)','(-.85,-.55,.25,True)')
    env=dict(__file__=str(src),directory=here,revise=revise)
    exec(code,env)
    env['check'](kind,'YX')
def export(kind):
    src=eda/'preview.py'
    code=src.read_text(encoding='utf8').replace("folder.parents[2]/'build'/'mesh14'","eda.parent/'build'/'mesh17'")
    code=code.replace("'24','28'","'24','28','41','42','43','44'")
    env=dict(__file__=str(here/'preview.py'),eda=eda)
    exec(code,env)
    env['preview'](kind)

