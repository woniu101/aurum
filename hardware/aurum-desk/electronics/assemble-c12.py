from pathlib import Path
import json,csv,shutil,sys
import c1
m=c1.layout(True,True)
models=json.loads(Path('c12-models.json').read_text(encoding='utf8'))
variant=sys.argv[1]
assert variant in ('Rear','Side')
src=Path('routed-c12-r3/Desk-C1.2-ETA')
dst=Path(sys.argv[2])/src.name
shutil.copytree(src,dst)
bom={r['Ref']:r for r in csv.DictReader(open(src/'assembly.csv',encoding='utf-8-sig'))}
pcb=next((dst/'pcb').glob('*.epcb2'))
data=[tuple(map(json.loads,line.rstrip('|').split('||'))) for line in pcb.read_text(encoding='utf8').splitlines()]
refs={b['parentId']:b['value'] for h,b in data if h['type']=='ATTR' and b['key']=='Designator'}
def mil(x):return round(x/.0254,5)
def dump(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
for h,b in data:
    if h['type']!='COMPONENT':continue
    r=refs[h['id']]
    if bom[r][variant]!='FIT' or r=='RT1':continue
    name,uuid,deg=models[m.pkg(r)]
    w,t,height,off=m.LIB[m.pkg(r)][0]
    if deg%180:w,t=t,w
    trans=','.join(map(str,[mil(w),mil(t),0,deg,0,0,0,mil(off),0]))
    trans={'SIDE-VERIFY':'179.134,141.732,0,0,0,0,0.003,44.293,-15.748',
           'MSK-SMD-VERIFY':'307.086,204.724,0,0,0,0,0.001,9.84,-19.685',
           'CF003-VERIFY':'351.9678,307.086,0,180,0,0,0.001,-42.044,-43.307',
           'BOOT-VERIFY':'196.85,118.11,0,0,0,0,0,0,0',
           'C1206':'126,64,0,0,0,0,0,0,0',
           'HC-2P-VERIFY':'300,205,0,0,0,0,0,-47.24,0',
           'YX-16P-H10-FORK':'390,190,0,0,0,0,0,0,0'}.get(m.pkg(r),trans)
    b['attrs'].update({'3D Model':uuid,'3D Model Title':name,'3D Model Transform':trans})
# Occupancy masks, 40 pixels/mm. Keep ink clear of holes and pad rectangles.
from PIL import Image,ImageDraw
import math
S=40
def px(x,y):return round((x+30)*S),round(y*S)
masks={}
for side in 'FB':
    mask=Image.new('L',(72*S,40*S),1)
    dr=ImageDraw.Draw(mask)
    dr.polygon([px(*p) for p in [(-26.65,4.35),(25.65,4.35),(25.65,7.05),(30.65,7.05),(30.65,7.55),(38.55,7.55),(38.55,17.9),(30.65,17.9),(30.65,30.65),(15.65,30.65),(15.65,34.65),(-26.65,34.65)]],0)
    masks[side]=mask
def block(s,x,y,X,Y,g):
    ImageDraw.Draw(masks[s]).rectangle((*px(x-g,y-g),*px(X+g,Y+g)),1)
pads={}
for r in refs.values():
    side=m.POS[r][0]
    for num,bounds,through in m.rectangles(r):
        if num!='body':pads[r,num]=bounds
        for s in ('FB' if through else side):block(s,*bounds,.17 if num!='body' else .04)
    for x,y,d in m.holes(r):
        for s in 'FB':block(s,x,y,x,y,d/2+.2)
for h,b in data:
    if h['type']=='VIA':
        x,y=b['centerX']*.0254,b['centerY']*.0254
        for s in 'FB':block(s,x,y,x,y,.24)
ticket=data[-1][0]['ticket']
marks=[]
def label(r,text,x,y,limit,sz=.72,attr=None):
    global ticket
    side=m.POS[r][0]
    a,b=px(x,y)
    W=round((len(text)*.82+.26)*sz*S/2)
    H=round((sz+.22)*S/2)
    for dx,dy,rot in offsets:
        if dx*dx+dy*dy>(S*limit)**2:return False
        w,h=(H,W) if rot else (W,H)
        u,v=a+dx,b+dy
        rect=(u-w,v-h,u+w+1,v+h+1)
        if masks[side].crop(rect).getbbox():continue
        X,Y=u/S-30,v/S
        if text in ('K','1','+','-'):
            pin='2' if text=='-' else '1'
            def dist(rect):
                x1,y1,x2,y2=rect
                return math.hypot(X-(x1+x2)/2,Y-(y1+y2)/2)
            if any(dist(rect)<dist(pads[r,pin])+.10 for (ref,p),rect in pads.items() if ref==r and p!=pin and (r!='J1' or p=='2')):continue
        block(side,X-w/S,Y-h/S,X+w/S,Y+h/S,.13)
        prop=dict(layerId=3 if side=='F' else 4,x=mil(X),y=mil(Y),fontFamily='default',fontSize=mil(sz),strokeWidth=mil(.155),bold=False,italic=False,origin='CENTER_MIDDLE',angle=rot,reverse=False,expansion=0,mirror=side=='B',locked=False)
        if attr is not None:attr.update(prop)
        else:
            ticket+=1
            data.append((dict(type='STRING',ticket=ticket,id='silk'+str(ticket)),dict(groupId=0,text=text,zIndex=ticket,**prop)))
        marks.append((side,r,text,X,Y,rot))
        return True
offsets=sorted([(i,j,k) for i in range(-280,281,5) for j in range(-280,281,5) for k in (0,90)],key=lambda p:p[0]**2+p[1]**2+(500 if p[2] else 0))
for r,p,t in [('J2','1','+'),('J2','2','-'),('J1','1','1')]+[(r,'1','K') for r in ('D1','D2','D3','D4','LED1')]+[(r,'1','1') for r in refs.values() if r[0] in 'UQ']:
    a,b,x,y=pads[r,p]
    if r=='U1':continue
    if not label(r,t,(a+x)/2,(b+y)/2,2.6,.7):
        assert label(r,t,(a+x)/2,(b+y)/2,2.8,.47),r
for r,t,x,y in [('SW3','BOOT',-19,30),('SW1','MODE',2,30),('SW2','SYNC',11,30),('SW4','PWR',-11,29),('J2','BAT',17,10),('J4','AURUM C1.2',-5,16)]:
    label(r,t,x,y,4,.82)
for h,b in list(data):
    if h['type']=='ATTR' and b['key']=='Designator':
        r=b['value']
        side,x,y,a=m.POS[r]
        label(r,r,x,y,7 if r.startswith(('J','U1')) else 2.1,.7,b)
with (dst.parent/'silk.csv').open('w',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['Side','Ref','Text','X','Z','Angle'])
    writer.writerows(marks)
print(len(marks),'silk marks',len([r for s,r,t,*_ in marks if r==t]),'references')
pcb.write_text(''.join(dump(h)+'||'+dump(b)+'|\n' for h,b in data),encoding='utf8')


from c12_parts import apply
apply(dst,variant)
