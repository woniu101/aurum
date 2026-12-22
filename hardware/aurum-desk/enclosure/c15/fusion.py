"""C1.5, mm. Assemble C1.4 electronics into a matched front and rear pair."""
from pathlib import Path
here=Path(__file__).resolve().parent
eda=here.parents[1]/'electronics/assembly-c14'
def revise(s):
    def change(a,b):
        nonlocal s
        assert a in s,a
        s=s.replace(a,b)
    # Dedicated continuous sidewall for the rear outlet. No external mortises.
    change('if not rear or a<0:', 'if not rear:')
    s=s[:s.index('        # Side filler tongue')]+s[s.index('        # Y449 mouth'):]
    a=s.index('        for x in (left,right-2):')
    b=s.index('    bezel=add',a)
    s=s[:a]+"""        for k,x in ((1,left),(-1,right)):
            def rail(a,b,y,Y,z,Z):return box(*sorted((x+k*a,x+k*b)),y,Y,z,Z)
            join(shell,rail(1.3,3.92,11.5,13.4,31.20,33.20))
            join(shell,rail(2.38,3.92,10.05,12.2,31.20,33.20))
""" +s[b:]
    # Lower screw seats inside existing corner radii. No cut in the insert hoop.
    change('-31.76,3.15','-31.94,3.0')
    change('2.65 if x<0 else 3.35','2.90 if x<0 else 3.35')
    a=s.index('        if x<0:cut(boss')
    s=s[:a]+s[s.index('        join(frame,boss)',a):]
    change('rod(x,6.68,split','rod(x,6.60,split')
    change('rod(x,7.68,12','rod(x,7.78,12')
    change('2.04 if variant','2.05 if variant')
    change('        join(frame,boss)','''        join(frame,boss)
        join(frame,box(x-1.7,x+1.7,6.6,split,1.25,z))
        if x<0:join(frame,box(left+1.3,x,6.6,split,z-1,z+1.35))''')
    # Hard hook, insertion path controlled by pivot, not elastic deformation.
    change('(-31.45,-27.6),(32.5,36.4)','(-31.37,-27.45),(31.45,36.25)')
    change('9.4,split,35.6,38.5','9.45,split,34.95,38.5')
    change('10.6,22,35.6,36.7','10.45,22.65,34.95,36.55')
    change('20.65,22,36.5,37.75','20.60,22.65,36.30,37.72')
    change('18.6,20.15,37.0,38.6','18.15,20.15,36.85,38.65')
    # Make all three top openings a common pill, with recessed tactile marks.
    change('x-3.35,x+3.35,13.75,18.25,37,42,1.4','x-3.5,x+3.5,13.60,18.40,37,42,2.2')
    change('-15.7,-6.3,13.55,18.05,37,42,1.4','-15.98,-6.02,13.40,18.20,37,42,2.2')
    change('x-3,x+3,14.1,17.9,37.1-drop,41.23-drop,1.12','x-2.90,x+2.90,14.2,17.8,37.1-drop,41.1-drop,1.6')
    change('40.40-drop,42-drop,.82','40.20-drop,42-drop,.85')
    change('x-3,x+3,13.9,17.7,37.4,40.57,1.12','x-2.90,x+2.90,14.0,17.6,37.4,41.1,1.6')
    change('sign*1.0,x+sign*2.55','sign*1.20,x+sign*2.55')
    change('join(slider,softbox(x+sign*1.24-.625,x+sign*1.24+.625,14.5,17.1,40.46,41.42,.5))','cut(slider,softbox(x+sign*1.05-.5,x+sign*1.05+.5,14.77,16.83,40.20,42,.45))')
    change("part=softbox(left,right,a,b,0,40,4.2,'Y')","""part=softbox(left,right,a,b,0,40,4.2,'Y')
        join(part,softbox(left,right,a,b,0,12,2.85,'Y'))""")
    change("        join(frame,boss)","""        if x<0:cut(boss,box(-29.84,-27,6,12,4.02,8))
        join(frame,boss)""")
    change('23.5 if variant else D-2','23.30 if yx else 23.5 if variant else D-2')
    change('x+dx-.68,x+dx+.68,13.62,14.96','x+dx-.78,x+dx+.78,13.52,15.08')
    change('x+sign*2-.65,x+sign*2+.65,13.62,14.96','x+sign*2-.78,x+sign*2+.78,13.52,15.08')
    change('sign*1.20,x+sign*2.55','sign*1.20,x+sign*2.78')
    change('12.8,19.2,36.84-drop','12.8,19.2,36.42-drop')
    change('12.55,19.05,36.65','12.55,19.05,36.50')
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
    code=src.read_text(encoding='utf8').replace("folder.parents[2]/'build'/'mesh14'","eda.parent/'build'/'mesh15'")
    env=dict(__file__=str(here/'preview.py'),eda=eda)
    exec(code,env)
    env['preview'](kind)

