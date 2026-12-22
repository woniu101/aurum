"""Run with python -B assembly-c13/build.py [check|step] from electronics."""
import sys,json,shutil,tempfile
from pathlib import Path
root=Path(__file__).resolve().parent
base=root.parent
sys.path.insert(0,str(base))
old='Desk-C1.2-ETA'
new='Desk-C1.3-ETA'
paths=json.loads((root/'routes.json').read_text())
def pads(n):
    if n<=24:return -.5*11.5+.5*(n-1),1.515,.32,1.35
    return (7.475 if n==25 else -7.475),-2.05,1.95,2.95
def mil(x):return round(x/.0254,5)
def pcb(s):
    on=False;out=[];changed=set();count=0
    for line in s.splitlines():
        h,b=map(json.loads,line.rstrip('|').split('||'))
        key=h.get('id');t=h['type']
        if t=='META':on=b.get('title')=='FPC24-C13'
        if on and t=='PAD':
            x,y,w,l=pads(int(b['num']))
            b.update(centerX=mil(x),centerY=mil(y))
            b['defaultPad'].update(width=mil(w),height=mil(l))
            count+=1
        elif key in paths:
            assert t in ('LINE','VIA')
            for k,(x,y) in zip(['center'] if t=='VIA' else ['start','end'],paths[key]):
                for ax,v in zip('XY',(x,y)):
                    assert abs(b[k+ax]*.0254-v)<.2
                    b[k+ax]=mil(v)
            changed.add(key)
        else:out.append(line);continue
        out.append(line.split('||')[0]+'||'+json.dumps(b,ensure_ascii=False,separators=(',',':'))+'|')
    assert count==26 and changed==paths.keys()
    return '\n'.join(out)+'\n'
def build(kind):
    src=base/'assembly-c12'/kind/old;dst=root/kind/new
    for f in src.rglob('*'):
        if not f.is_file():continue
        to=dst/str(f.relative_to(src)).replace(old,new)
        to.parent.mkdir(exist_ok=True,parents=True)
        s=f.read_text(encoding='utf8').replace('C1.2','C1.3').replace('FPC24-HYH2.0','FPC24-C13').replace('PLACEMENT STUDY / C6364666','C13 HAND SOLDER / C6364666 or HW05200-24 lower').replace('SHOU HAN FPC 0.5-24P HYH2.0','HYH2.0 / HW05200-24 lower (trial)').replace('24P 0.5 双接','24P 0.5 共焊盘二选一').replace('01    24P   /   0.5 mm   /   4-wire SPI','01    J1 首韩 HYH2.0 或温达 HW05200 下接 · 试配').replace('R37 默认空置。温检装配保留 RT1、U3。','无探头版 R37 0Ω，省 U3/RT1/R3/R4/R5/R8').replace('RT1 紧贴电芯，独立两焊点。','温检版 RT1 贴电芯，R37 空焊，断线停充').replace('TEMP 低于参考时 U3 拉低 CE。','JP1 断开禁充，验证后闭合使能')
        if f.suffix=='.epcb2':s=pcb(s)
        to.write_bytes(s.encode('utf8'))
def check(kind):
    import c1
    fn=c1.layout
    def layout(*args):
        m=fn(*args)
        p=m.LIB[m.pkg('J1')][1]
        p[:]=[(n,*pads(n)) for n in range(1,27)]
        return m
    c1.layout=layout
    try:
        f=base/'check-layout.py'
        scope=dict(__file__=str(f),__name__='c13')
        exec(f.read_text(encoding='utf8').replace('dst.name==c1.TITLE12','dst.name in (c1.TITLE12,"Desk-C1.3-ETA")'),scope)
        with tempfile.TemporaryDirectory(dir=base/'build') as tmp:
            d=shutil.copytree(root/kind/new,Path(tmp)/new)
            scope['check'](d)
    finally:c1.layout=fn
if __name__=='__main__':
    for k in ('Rear','Side'):
        if len(sys.argv)==1:build(k)
        else:check(k)
