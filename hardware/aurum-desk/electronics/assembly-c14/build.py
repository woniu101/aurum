"""Generate C1.4 from the frozen C1.3 projects. Run inside electronics."""
import json,sys,shutil,tempfile,runpy,csv
from pathlib import Path
root=Path(__file__).resolve().parent
apply_fit=runpy.run_path(str(root/'fit_models.py'))['update']
charge=runpy.run_path(str(root/'charger.py'))['charge']
base=root.parent
sys.path.insert(0,str(base))
prev=runpy.run_path(str(base/'assembly-c13/build.py'))
old='Desk-C1.3-ETA'
new='Desk-C1.4-ETA'
side='SIDE-VERIFY'
slide='MSK-SMD-VERIFY'
def mil(x):return round(x/.0254,5)
def switches(m):
    m.LIB[m.pkg('U2')][1][-1]=(9,0,0,3.30,2.41)
    for r in ('SW1','SW2','SW4'):
        f,x,y,a=m.POS[r]
        m.POS[r]=(f,x,32.95 if r=='SW4' else 33.4,a)
    m.PEG[side]=[(x,0,.75) for x in (-.85,.85)]
    m.LIB[side]=((4.65,2.2,1.8,-.3),[(1,-2.25,.65,.8,1.3),(2,2.25,.65,.8,1.3),(3,-1.7,-1.3,.65,1.2),(4,1.7,-1.3,.65,1.2)],'67089 p8')
    m.LIB[slide]=((6.6,2.7,1.5,0),[(1,2.25,-1.78,.8,2),(2,-.75,-1.78,.60,2),(3,-2.25,-1.78,.60,2)]+[(4,x,y,1.4,.8) for x in [-3.65,3.65] for y in [1.35,-1.35]],'57291 p2')
    p=m.LIB[m.pkg('J1')][1]
    p[:]=[(n,*prev['pads'](n)) for n in range(1,27)]
    return m
def pcb(s,m):
    title='';out=[];count=0
    for line in s.splitlines():
        h,b=map(json.loads,line.rstrip('|').split('||'))
        key=h.get('id');t=h['type']
        if t=='META':title=b.get('title');index=0
        if title in (side,slide) and t=='PAD':
            n,x,y,w,l=m.LIB[title][1][index];index+=1
            assert int(b['num'])==n
            b.update(centerX=mil(x),centerY=mil(y))
            b['defaultPad'].update(width=mil(w),height=mil(l))
            count+=1
        elif title==side and t=='FILL':
            b['path'][0][2:]=[0,mil(.375)]
        elif t=='COMPONENT' and '3D Model Transform' in b.get('attrs',{}) and key in ['e453','e645','e659','e217']:
            model=b['attrs']['3D Model Transform'].split(',')
            if key=='e217':
                model[3]='0';model[4]='0';model[7]=str(mil(-1.20));model[8]=str(mil(-.95))
            elif key=='e453':b['y']=mil(32.95)
            else:
                b['y']=mil(33.4)
                model[7]=str(mil(.3));model[8]=str(mil(-.30))
            b['attrs']['3D Model Transform']=','.join(model)
        elif key in ['rt888','rt889','rt890','rt891','rt892','rt1008','rt1009']:
            if key=='rt888':b.update(endY=mil(29.7))
            if key=='rt889':b.update(centerY=mil(29.7))
            if key=='rt890':b.update(startY=mil(29.7),endX=mil(-9.65),endY=mil(29.7))
            if key=='rt891':b.update(startX=mil(-9.65),startY=mil(29.7),endY=mil(30.6))
            if key=='rt892':b.update(startY=mil(30.6))
            if key=='rt1008':b.update(endY=mil(30.0))
            if key=='rt1009':b.update(startY=mil(30.0),endX=mil(-15.75))
        elif key=='rt1010':b.update(startX=mil(-15.75))
        else:out.append(line);continue
        out.append(line.split('||')[0]+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
    assert count==11
    return '\n'.join(out)+'\n'
def build(kind):
    import c1
    m=switches(c1.layout(True,True))
    print(m.collisions(m.POS))
    src=base/'assembly-c13'/kind/old;dst=root/kind/new
    for f in src.rglob('*'):
        if not f.is_file():continue
        to=dst/str(f.relative_to(src)).replace(old,new)
        to.parent.mkdir(exist_ok=True,parents=True)
        s=f.read_text(encoding='utf8').replace('C6364666','YX-24P-TRIAL').replace('24P 0.5 共焊盘二选一','24P 下接 / 共用焊盘').replace('C13 HAND SOLDER / YX-24P-TRIAL or HW05200-24 lower','C14 YX HW05200-24 lower / HYH library proxy').replace('C1.3','C1.4').replace('HYH2.0 / HW05200-24 lower (trial)','HW05200-24 lower (trial)').replace('首韩 HYH2.0 或温达 HW05200 下接 · 试配','优信二代 HW05200 下接 · 试配')
        if f.suffix=='.epcb2':s=apply_fit(pcb(s,m))
        s=charge(f.name,s)
        if f.name in ('placement-review.csv','envelopes.csv'):
            rows=list(csv.reader(s.lstrip('\ufeff').splitlines()))
            for row in rows:
                r=row[0]
                if r not in ('SW1','SW2','SW4'):continue
                if f.name.startswith('placement'):
                    row[6]=m.POS[r][2];row[8]=m.LIB[m.pkg(r)][0][2]
                else:
                    row[2:]=[*[round(v,5) for v in next(m.rectangles(r))[1]],m.LIB[m.pkg(r)][0][2]]
            with to.open('w',encoding='utf-8-sig',newline='') as g:csv.writer(g).writerows(rows)
        else:to.write_bytes(s.encode('utf8'))
def check(kind):
    import c1
    fn=c1.layout
    def layout(*args):
        m=fn(*args)
        return switches(m)
    c1.layout=layout
    try:
        f=base/'check-layout.py'
        scope=dict(__file__=str(f),__name__='c13')
        exec(f.read_text(encoding='utf8').replace('dst.name==c1.TITLE12','dst.name in (c1.TITLE12,"Desk-C1.4-ETA")'),scope)
        with tempfile.TemporaryDirectory(dir=base/'build') as tmp:
            d=shutil.copytree(root/kind/new,Path(tmp)/new)
            scope['check'](d)
    finally:c1.layout=fn
if __name__=='__main__':
    for k in ('Rear','Side'):
        if len(sys.argv)==1:build(k)
        else:check(k)
