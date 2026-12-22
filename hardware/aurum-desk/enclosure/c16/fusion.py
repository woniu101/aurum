"""C1.6, mm. Assemble C1.4 electronics into a matched front and rear pair."""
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
    # Extra corner stock while retaining PCB, display and both USB datums.
    change('mid-37.5,mid+37.5','mid-40,mid+40')
    change('66.6,.62','71.6,.62')
    change('left+2,right-2','left+4.5,right-4.5')
    change('((1,left),(-1,right))','((1,left+2.5),(-1,right-2.5))')
    change('0,12,2.85','0,12,3.8')
    change("37,42,8.62","37,44,8.62")
    change('        return part\n    frame=wedge', '''        if not rear:cut(part,softbox(40.0,44,6.77,15.97,5.37,20.07,3.35,'X'))
        return part
    frame=wedge''')
    change('-31.94,3.0','-33.5,3.85')
    change('35.45,3.50','36.10,3.85')
    change('2.90 if x<0 else 3.35','3.80')
    change('split,min(25,D-.1),z,3.80','split,min(25,D-.1),z,3.84')
    change('-29.84,-27,6,12,4.02,8','-30.12,-27,6,12,3.9,8')
    change('7.78,12,z,1.50','7.78,12,z,1.75')
    change('16.6,28,z,2.05','16.95,28,z,2.30')
    change('        if x<0:\n            # Tie','''        if x>0:cut(shell,box(32,40,11.2,15.65,6.8,7.9))
        if x<0:
            # Tie''')
    change('16.65,27,z,1.8','18.96,27,z,1.5')
    change('    if sweep:\n        stationary=', '''    for i,(x,z) in enumerate([(-33.5,3.85),(36.10,3.85)]):
        nut=rod(x,8.37,11.37,z,1.60)
        cut(nut,rod(x,8,12,z,1.01))
        add(str(41+i)+' M2 insert',nut,'C89B4F')
        screw=rod(x,8.95,17.1,z,1.0)
        join(screw,rod(x,16.95,18.95,z,1.90))
        add(str(43+i)+' M2x8 envelope',screw,'222222')
    if sweep:
        stationary=''')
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
    code=src.read_text(encoding='utf8').replace("folder.parents[2]/'build'/'mesh14'","eda.parent/'build'/'mesh16'")
    code=code.replace("'24','28'","'24','28','41','42','43','44'")
    env=dict(__file__=str(here/'preview.py'),eda=eda)
    exec(code,env)
    env['preview'](kind)

