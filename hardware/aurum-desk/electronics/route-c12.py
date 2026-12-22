"""Apply the reviewed trace paths (mm, board X/Z) to a separate C1.2 folder."""
import json,sys,shutil,math
from pathlib import Path
from collections import Counter
base=Path(__file__).resolve().parent
source=base/'Desk-C1.2-ETA'
paths=Path(sys.argv[1])
dst=Path(sys.argv[2])/source.name
if dst.exists():raise FileExistsError(dst)
raw=paths.read_text(encoding="utf-8-sig")
shutil.copytree(source,dst)
pcb=next((dst/'pcb').glob('*.epcb2'))
def dump(o):return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def mil(v):return round(v/.0254,5)
def parse(l):return tuple(map(json.loads,l.rstrip('|').split('||')))
data=pcb.read_text(encoding='utf8').splitlines()
j4=False
pads=0
for i,line in enumerate(data):
    h,b=parse(line)
    if h['type']=='META':j4=b['title']=='YX-16P-H10-FORK'
    if j4 and h['type']=='PAD' and b['hole']['holeType']=='ROUND':
        assert abs(b['defaultPad']['height']*.0254-1)<.001
        b['defaultPad']['height']=mil(.78 if b['num']=='B12' else .86)
        data[i]=dump(h)+'||'+dump(b)+'|'
        pads+=1
assert pads==16
ticket=parse(data[-1])[0]['ticket']
def add(kind,net,**props):
    global ticket
    ticket+=1
    data.append(dump(dict(type=kind,ticket=ticket,id='rt'+str(ticket)))+'||'+
                dump(dict(partitionId='',groupId=0,netName=net,locked=False,**props))+'|')
stats=Counter()
vias=set()
lines=set()
for row in raw.splitlines():
    if not row or row.startswith('#'):continue
    n,w,*coords=row.split()
    assert len(coords)%3==0
    pts=[(int(l),float(x),float(y)) for l,x,y in zip(*[iter(coords)]*3)]
    for (l,x,y),(m,u,v) in zip(pts,pts[1:]):
        if l==m:
            if x==u and y==v:continue
            key=(n,l,tuple(sorted(((x,y),(u,v)))))
            if key in lines:continue
            lines.add(key)
            add('LINE',n,layerId=l,startX=mil(x),startY=mil(y),endX=mil(u),endY=mil(v),width=mil(float(w)),zIndex=-1)
            stats['mm']+=math.hypot(x-u,y-v)
        else:
            assert (x,y)==(u,v)
            if (n,x,y) in vias:continue
            vias.add((n,x,y))
            add('VIA',n,ruleName='',centerX=mil(x),centerY=mil(y),holeDiameter=mil(.30),viaDiameter=mil(.55),
                viaType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,unusedInnerLayers=[],propagationDelay=0)
if '--planes' in sys.argv:
    # Pull back from the outline, including the antenna notch.
    edge=[(-26.6,4.4),(-26.6,34.6),(15.6,34.6),(15.6,30.6),(30.6,30.6),(30.6,17.85),(38.5,17.85),(38.5,7.6),(30.6,7.6),(30.6,7.1),(25.6,7.1),(25.6,4.4),(-26.6,4.4)]
    coords=[mil(a) for p in edge for a in p]
    for layer in (1,2):
        add('POUR','GND',layerId=layer,width=.2,name='GND'+str(layer),order=layer-1,path=[coords[:2]+['L']+coords[2:]],pourType=dict(pourType='SOLID',fineness=8),keepIsland=False,zIndex=-1)
pcb.write_text('\n'.join(data)+'\n',encoding='utf8')
print(len(lines),'tracks',len(vias),'vias',round(stats['mm'],1),'mm')


s=(base/'Desk-C1.2.html').read_text(encoding='utf8')
i=s.index('const boards=')+13
data,size=json.JSONDecoder().raw_decode(s[i:])
for pad in data['ETA']['J4']['pads']:
 if pad[0][0] in 'AB':
    z=(pad[2]+pad[4])/2
    h=.39 if pad[0]=='B12' else .43
    pad[2],pad[4]=round(z-h,3),round(z+h,3)
s=s[:i]+ ' '+json.dumps(data,ensure_ascii=False,separators=(',',':'))+s[i+size:]
revision={'r2':' · 第二轮','r3':' · 第三轮'}.get(paths.stem.split('-')[-1],'')
title='优信背出 · 双层布线' + revision
s=s.replace('C1.2 双层布线</title>',f'C1.2 双层布线{revision}</title>')
s=s.replace('主板双面试排',title).replace('未布线，','布线评审，').replace('未布线',f'{len(lines)} 段走线 · {len(vias)} 个过孔').replace('../enclosure','../../enclosure').replace('J4 长圆焊盘','J4 排间 0.54 mm · B12 圆盘')
s=s.replace('</style>','''.body{opacity:.36}.wire{cursor:pointer}.dim{opacity:.10}.wire.bright{stroke:#fff387;opacity:1}.via.bright{fill:#fff387}section{grid-template-columns:1fr}article{overflow:auto}svg{min-width:760px}body{max-width:1250px}button{cursor:pointer}@media print{svg{min-width:0}section{grid-template-columns:1fr 1fr}}</style>''')
s=s.replace('<nav>','''<nav><button id="usb">背出 USB</button><button id="power">电源</button><button id="screen">屏幕</button><button id="reset">全部网络</button>''')
s=s.replace('点器件查看封装和焊盘','红色为顶层，蓝色为底层，示意图隐藏覆铜。点走线高亮网络，点器件查看封装和焊盘')
s=s.replace("for(const n of document.querySelectorAll('.part'))","""const active=key==='USB组'?/^(REAR_|USB_[PMD])/:key==='电源组'?/^(3V3|SYS|BAT$|IN5|VBUS|LX|MCU_3V3)/:key==='屏幕组'?/^(EPD_|PREV|GDR|RESE|VSH|VSL|SW_EPD|PUMP|VCOM)/:null;
 for(const e of document.querySelectorAll('.wire,.via')){
 const v=e.dataset.net,match=active?active.test(v):v===key;
 e.classList.toggle('bright',match);
 e.classList.toggle('dim',!!key&&!parts[key]&&!match)}
 for(const n of document.querySelectorAll('.part'))""")
s=s.replace("item?key+'　'+item.part", "active?key:item?key+'　'+item.part")
s=s.replace("el(side).innerHTML=body;", """for(const [n,w,l,x,y,m,u,v] of traces){
 if(m!==l)body+='<circle class="via" data-net="'+n+'" cx="'+(x*s)+'" cy="'+(-y)+'" r=".2" stroke="#d1b677" stroke-width=".13" fill="#142828"/>';
 else if(l===(s===1?1:2))body+='<path class="wire" data-net="'+n+'" stroke="'+(s===1?'#ff8b73':'#7fcaff')+'" stroke-linecap="round" stroke-width="'+w+'" d="M'+(s*x)+' '+(-y)+' L'+(s*u)+' '+(-v)+'"><title>'+n+' · '+w+' mm</title></path>';
 }
 el(side).innerHTML=body;""").replace('onclick=e=>{const r=',"onclick=e=>{if(e.target.dataset.net){el('query').value=e.target.dataset.net;show(e.target.dataset.net);return}const r=")
rows=[]
for l in raw.splitlines():
 n,*r=l.split()
 rows.append([n,*map(float,r)])
s=s.replace("el('port').onchange=draw;",'''for(const [id,k] of Object.entries({usb:'USB组',power:'电源组',screen:'屏幕组',reset:''}))el(id).onclick=()=>{el('query').value=k;show(k)};
const traces='''+json.dumps(rows,separators=(',',':'))+";el('port').onchange=draw;")
(dst.parent/'index.html').write_text(s,encoding='utf8')
