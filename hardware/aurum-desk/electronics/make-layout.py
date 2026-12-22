"""A1 placement study. mm in Fusion X,Z. Emit independent LCEDA Pro folder projects."""
import csv, json, hashlib, argparse, math, itertools
from pathlib import Path
from collections import defaultdict

ROOT = Path(__file__).resolve().parent
OUTLINE = [(-27,4),(26,4),(26,6.7),(31,6.7),(31,31),(16,31),(16,35),(-27,35),(-27,4)]
def pair(dx,w,h):
    return [(1,-dx,0,w,h),(2,dx,0,w,h)]

def sot(n,pitch=.95,dy=1.1,w=.6,h=1):
    return [(1,-pitch,-dy,w,h),(2,0,-dy,w,h),(3,pitch,-dy,w,h),
            (4,pitch,dy,w,h),(n,-pitch,dy,w,h)]+([(5,0,dy,w,h)] if n==6 else [])

def mini():
    # Espressif v2.3 figs 3-1, 11-1. Pin 49 comprises nine GND islands.
    return ([(1+i,-5.9,4-.8*i,.8,.4) for i in range(11)] +
            [(12+i,-4.8+.8*i,-4.9,.4,.8) for i in range(13)] +
            [(25+i,5.9,-4+.8*i,.8,.4) for i in range(11)] +
            [(36+i,4.8-.8*i,4.9,.4,.8) for i in range(13)] +
            [(49,x,y,1.45,1.45) for x,y in itertools.product([-1.975,0,1.975],repeat=2)] +
            [(50+i,x*5.95,y*4.95,.7,.7) for i,(x,y) in enumerate([(1,1),(1,-1),(-1,-1),(-1,1)])])

def usbc():
    order='A1 B12 A4 B9 B8 A5 B7 A6 A7 B6 A8 B5 B4 A9 B1 A12'.split()
    xx=[-3.35,-3.05,-2.55,-2.25,-1.75,-1.25,-.75,-.25,.25,.75,1.25,1.75,2.25,2.55,3.05,3.35]
    return [(num,x,2.475,.30,1.14) for num,x in zip(order,xx)]+[
        (17,4.32,1.705,1.2,2.4,1.7),(18,4.32,-2.475,1.2,1.8,1.2),
        (19,-4.32,-2.475,1.2,1.8,1.2),(20,-4.32,1.705,1.2,2.4,1.7)]

# pads: terminal, x, y, width, height, optional plated slot length. Body w,h,stand-off+height,offset Y.
LIB={}
def lib(name,body,pads,source):
    LIB[name]=(body if len(body)==4 else (*body,0),pads,source)
lib('R0603',(1.6,.85,.55),pair(.75,.81,.86),'0603')
lib('C0603',(1.6,.85,.95),pair(.70,.8,.9),'0603')
lib('C1206',(3.2,1.6,1.8),pair(1.593,1.485,1.728),'C307575')
lib('LED0603-K1',(1.6,.85,.95),pair(.80,.85,.9),'K1')
lib('F0805',(2.1,1.4,1.2),pair(1.14,1.33,1.5),'MF-PSMF110X-2')
lib('SMA-K1',(5.3,2.8,2.5),pair(2.57,2.2,1.7),'SS14')
lib('SOD123-K1',(3.6,1.65,1.45),pair(1.69,.88,.99),'C232832')
lib('SOD323',(2.6,1.3,1.1),pair(1.14,.83,.63),'C46956327')
lib('L5040',(5.2,5.2,4.2),[(1,2,0,2.124,4.22),(2,-2,0,2.124,4.22)],'C86617')
lib('L0420',(4.2,4.2,2.2),pair(1.5,1.3,3.7),'0420 / C52024157')
lib('ESP32-C3-MINI-1',(13.2,16.6,2.55,2.7),mini(),'Espressif 11-1')
lib('SO8-EP-VERIFY',(4.9,6,1.8),[(i+1,(i-1.5)*1.27,-2.772,.60,1.8) for i in range(4)]+
    [(8-i,(i-1.5)*1.27,2.772,.60,1.8) for i in range(4)]+[(9,0,0,2.29,2.29)],'C81910 / EP TBD')
lib('SOT23-5',(2.95,2.85,1.45),sot(5),'SOT23-5')
lib('SOT23-6',(2.95,2.85,1.45),sot(6,.95,1.149,.532,1.072),'C7519')
lib('SOT363',(2.25,2.25,1.2),sot(6,.65,1.105,.42,1),'C232839')
lib('SOT323',(2.1,2.05,1.1),[(1,.898,-.65,.936,.5),(2,.898,.65,.936,.5),(3,-.898,0,.936,.5)],'C7603347')
lib('SOT23',(2.6,3,1.3),[(1,1.15,-.95,1.1,.7),(2,1.15,.95,1.1,.7),(3,-1.15,0,1.1,.7)],'AO3401A')
lib('FPC24-HYH2.0',(15.45,5.32,2.05,-.69),[(1+i,-5.75+.5*i,1.575,.30,1.2) for i in range(24)]+
    [(25,7.4,-1.575,1.8,2),(26,-7.4,-1.575,1.8,2)],'C6364666')
lib('HC-2P-VERIFY',(6.6,4.8,4,-1.35),[(1,-.625,1.45,.6,1.6),(2,.625,1.45,.6,1.6),
    (3,-3,-1.45,2,3),(4,3,-1.45,2,3)],'HCZZ0001-2')
lib('CF003-VERIFY',(8.94,7.35,4.26,-1.4),usbc(),'C3148202 / CF003')
lib('SIDE-VERIFY',(4.55,2.3,1.8,.525),[(1,-2.3,.775,.9,1.2),(2,2.3,.775,.9,1.2),
    (3,-1.675,-.775,1.15,1.3),(4,1.675,-.775,1.15,1.3)],'C393942 / TS24CA')
lib('PAIR-VERIFY',(4,3,2.2),pair(2.05,.95,1.55),'3x4 candidate')
lib('MSK-SMD-VERIFY',(6.65,2.8,1.4),[(1,2.25,-1.95,.6,1.3),(2,-.75,-1.95,.6,1.3),
    (3,-2.25,-1.95,.6,1.3)]+[(4,x,y,1.05,.7) for x in [-3.675,3.675] for y in [1.1,-1.1]],'C2681568 / MSK12CO2-SZ')
PEG={'SIDE-VERIFY':[(x,.775,.60) for x in (-.85,.85)],
     'MSK-SMD-VERIFY':[(x,0,.85) for x in (-1.5,1.5)],
     'CF003-VERIFY':[(x,1.205,.75) for x in (-2.875,2.875)]}
lib('NTC-LEADS',(4,2,1),pair(1,1.4,1.8),'probe wires')
lib('OPEN-JP',(2,1.25,.1),pair(.55,.80,1.2),'normally open')
lib('TP1MM',(1,1,.1),[(1,0,0,1,1)],'probe')
PKG=dict(U1='ESP32-C3-MINI-1',U2='SO8-EP-VERIFY',U3='SOT23-5',U4='SOT23-5',U5='SOT23-6',
         Q1='SOT323',Q2='SOT23',Q3='SOT23',Q4='SOT363',C3='C1206',L1='L5040',L2='L0420',
         J1='FPC24-HYH2.0',J2='HC-2P-VERIFY',J3='CF003-VERIFY',SW1='SIDE-VERIFY',SW2='SIDE-VERIFY',
         SW3='PAIR-VERIFY',SW4='MSK-SMD-VERIFY',RT1='NTC-LEADS',JP1='OPEN-JP',LED1='LED0603-K1',
         D1='SOD123-K1',D2='SOD123-K1',D3='SOD123-K1',D4='SMA-K1',D5='SOD323',F1='F0805')
def pkg(r):
    return PKG.get(r,'R0603' if r.startswith('R') else 'C0603' if r.startswith('C') else 'TP1MM')

# Positive X to right from screen side, positive Z up. Rear angles as seen on the assembly.
POS={}
def place(side,data):
    for line in data.strip().splitlines():
        if not line.strip() or line.startswith('#'): continue
        r,x,z,*a=line.split()
        assert r not in POS
        POS[r]=(side,float(x),float(z),int(a[0]) if a else 0)
place('F',"""
J1 -22.30 19.4 -90
L1 -17.35 9.1 180
Q1 -15.76 14.82 180
R1 -15.8 17
R2 -13.4 15.3 90
C4 -22 8.7 90
C3 -10.8 11 -90
D1 -10.5 15.7
D2 -8.3 11 90
D3 -13.1 9.7 -90
C2 -18.65 23
C5 -18.65 13.5
C6 -18.65 18.2
C7 -18.65 16.6
C9 -18.65 15.05
C10 -15.7 18.4
C11 -15.7 19.85
C12 -18.65 19.85
R31 -17.35 5.6
U4 0.4 11.7 180
L2 -4.0 13.05 180
C22 3.05 11.4 90
C15 4.75 11.4 90
C19 -6.05 9.75
C25 -6.05 8.1
R22 -1.95 8.75
R20 1.05 8.75
C26 -1.95 7.1
R19 3.05 14.65
U2 11.25 11.3
R6 9.25 6.3
C21 13 6.3
C18 15.1 14.1 90
U3 6.25 18.3
C14 5.5 21
R3 6.85 9.25 90
R4 6.85 12.45 90
R5 1.85 17.65
R8 1.85 19.25
R7 10.3 16.5
R18 10.3 18.15
JP1 10.3 20.2
R27 13.5 18.15
LED1 13.5 16.5
Q2 16.25 10.2
R17 16.85 14.1 90
D4 19.5 5.95
J3 27.15 12 90
U5 21.4 12 90
R25 22.35 9.25
R26 22.35 14.75
F1 20.3 16.7
D5 25.3 18.2
R28 17.7 20 90
R29 19.3 20 90
C23 16.1 20 90
C24 20.9 20 90
C13 28.7 27.9
C17 28.7 26.2
R9 28.7 23.9
C20 28.7 22.2
R10 25.5 27.9
R16 25.5 26.2
R30 25.5 29.65
R11 21.75 23.2
R12 21.75 24.85
R32 18.1 23.2
R33 18.1 24.85
R13 2 30.5
R14 11 30.5
R15 -18 30.5
Q3 -2 24
Q4 2 24
R34 -2 21.4
R21 2 21.4
R23 -2 26.55
R24 1.1 26.55
C16 4.2 26.55
""")
place('B',"""
U1 23.6 25.40
J2 20.55 10.5 90
SW1 2 33.1
SW2 11 33.1
SW3 -18 33.3
SW4 -6 33.25
RT1 -8.9 21.6
TP1 -25 33
TP2 13.5 6
TP3 16 6
TP4 19 5.45
TP5 21.5 5.45
TP6 13.5 17
TP7 16 17
TP8 18.5 17
TP9 28.5 18.6
TP10 21 17
TP11 14.7 26
TP12 14.7 23.5
TP13 14.7 21
TP14 14.7 28.5
""")

def rotate(x,y,side,angle):
    c,s=round(math.cos(math.radians(angle)),12),round(math.sin(math.radians(angle)),12)
    return ((x*c-y*s)*(-1 if side=='B' else 1),x*s+y*c)

def rectangles(ref):
    side,x,z,a=POS[ref]
    (w,h,t,off),pads,_=LIB[pkg(ref)]
    for number,dx,dz,p,q,*slot in [('body',0,off,w,h)]+pads:
        u,v=rotate(dx,dz,side,a)
        if a%90:
            # Conservative axis-aligned collision bound. Copper stays rotated in EDA.
            co,si=map(abs,rotate(1,0,side,a))
            p,q=co*p+si*q,si*p+co*q
        elif a%180:p,q=q,p
        yield str(number),(x+u-p/2,z+v-q/2,x+u+p/2,z+v+q/2),bool(slot)

def holes(r):
    side,x,z,a=POS[r]
    for dx,dy,d in PEG.get(pkg(r),[]):
        u,v=rotate(dx,dy,side,a)
        yield round(x+u,4),round(z+v,4),d

def intersects(a,b,gap):
    return min(a[2]-b[0],b[2]-a[0],a[3]-b[1],b[3]-a[1])>-gap+1e-7

def within_board(x,y,X,Y,g=.25):
    if x < -27+g or y < 4+g or Y > 35-g or (X>16-g and Y>31-g) or (X>26-g and y<6.7+g):
        return False
    if X<=31-g:return True
    return (38.9,7.2) in OUTLINE and X<=38.9-g and y>=7.2+g and Y<=18.25-g

def separated(ref,label,other,gap):
    # Axis-aligned bounds were already tested. Check the slanted rectangle's axes.
    side,x,z,a=POS[ref]
    if not a%90: return False
    (w,h,t,off),pads,_=LIB[pkg(ref)]
    if label=='body':
        dx,dz=0,off
    else:
        _,dx,dz,w,h,*_=next(row for row in pads if str(row[0])==label)
    u,v=rotate(dx,dz,side,a)
    l,b,r,top=other
    for i,j,size in [(*rotate(1,0,side,a),w),(*rotate(0,1,side,a),h)]:
        distance=abs((x+u-(l+r)/2)*i+(z+v-(b+top)/2)*j)
        if distance >= (size+abs(i)*(r-l)+abs(j)*(top-b))/2+gap:
            return True
    return False

def collisions(refs):
    problems=[]
    items={r:list(rectangles(r)) for r in refs}
    for r in refs:
        for x,y,d in holes(r):
            box=(x-d/2,y-d/2,x+d/2,y+d/2)
            for s,ss in items.items():
                for n,b,k in ss:
                    if s==r and n=='body':continue
                    if intersects(box,b,.20):problems.append((r,'NPTH',s,n))
    for r,rr in items.items():
        for label,box,slot in rr:
            if label=='body':continue
            x,y,X,Y=box
            if not within_board(x,y,X,Y):problems.append((r,label,'edge',box))
        for s,ss in items.items():
            if s<=r:continue
            for (n,b,k),(m,c,j) in itertools.product(rr,ss):
                if POS[r][0]!=POS[s][0] and not (k or j):continue
                if intersects(b,c,.3) and not separated(r,n,c,.3) and not separated(s,m,b,.3):
                    problems.append((r,n,s,m));break
    return problems
def mil(x):
    return round(x/.0254,5)
def dump(v):
    return json.dumps(v,separators=(',',':'),ensure_ascii=False)
def uid(k):
    return hashlib.sha256(('A1-Place/'+k).encode()).hexdigest()[:16]
def rec(h,v):
    return dump(h)+'||'+dump(v)+'|'

class Doc:
    def __init__(self,kind,name,**meta):
        self.key=uid(name)
        self.rows=[rec(dict(type='DOCHEAD'),dict(docType=kind,client=uid('client'),uuid=self.key,
                    updateTime=1797379200000,version='1797379200000',editVersion='3.2.148',user={}))]
        self.add('META','META',title=name,**meta)
        self.add('CANVAS','CANVAS',originX=0,originY=0,unit='mm',gridXSize=mil(.25),gridYSize=mil(.25),
                 snapXSize=mil(.05),snapYSize=mil(.05),gridType='OUTLETS')
        types='TOP BOTTOM TOP_SILK BOT_SILK TOP_SOLDER_MASK BOT_SOLDER_MASK TOP_PASTE_MASK BOT_PASTE_MASK TOP_ASSEMBLY BOT_ASSEMBLY OUTLINE MULTI DOCUMENT MECHANICAL'.split()
        for i,t in enumerate(types,1):
            color='#'+('df4532 3289f1 ead660 83e5df 955698 399e94 686868 797979 b08957 98ab87 e543ca a5a5a5 8ca39c 9371cf'.split()[i-1])
            self.add('LAYER',dump(['LAYER',i]),layerType=t,layerName=t,use=True,show=i in [1,2,3,4,11,12],
                     locked=False,activeColor=color,activateTransparency=1,inactiveColor=color,inactiveTransparency=.5)
        self.add('ACTIVE_LAYER','ACTIVE_LAYER',layerId=1)
    def add(self,t,k=None,**v):
        n=len(self.rows)
        key=k or 'e'+str(n)
        self.rows.append(rec(dict(type=t,ticket=n,id=key),v))
        return key
    def poly(self,points,layer=13,kind='NORMAL'):
        path=[mil(points[0][0]),mil(points[0][1]),'L']
        for x,y in points[1:]:path.extend([mil(x),mil(y)])
        self.add('POLY',partitionId='',groupId=0,netName='',layerId=layer,width=mil(.10),path=path,
                 locked=False,zIndex=len(self.rows),polyType=kind)
    def attr(self,parent,k,value,layer=3,X=None,Z=None,angle=0):
        self.add('ATTR',partitionId='',groupId=0,parentId=parent,layerId=layer,x=X,y=Z,key=k,
                 value=value,keyVisible=False,valueVisible=X is not None,fontFamily='default',fontSize=18,
                 strokeWidth=3,bold=False,italic=False,origin='CENTER_MIDDLE',angle=angle,reverse=False,
                 expansion=0,mirror=layer in (4,10),locked=False,zIndex=None)
    def net(self,net):
        self.add('NET',dump(['NET',net]),netType=None,specialColor=None,retLine=False,
                 differentialName=None,isPositiveNet=False,equalLengthGroupName=None)

def footprint(name):
    (w,h,t,off),pads,source=LIB[name]
    fp=Doc('FOOTPRINT',name,description='PLACEMENT STUDY / '+source,source='',tags=[])
    fp.net('')
    fp.poly([(-w/2,off-h/2),(w/2,off-h/2),(w/2,off+h/2),(-w/2,off+h/2),(-w/2,off-h/2)],9)
    fp.attr('','Footprint',name)
    for x,y,d in PEG.get(name,[]):
        fp.add('FILL',groupId=0,netName='',layerId=12,width=1,fillStyle='SOLID',
               path=[['CIRCLE',mil(x),mil(y),mil(d/2)]],locked=False,zIndex=len(fp.rows),
               isBridgingCopper=False,networkList=[],refs=[])
    if name=='FPC24-HYH2.0':
        fp.poly([(-5.75,2.6),(-5.95,2.95),(-5.55,2.95),(-5.75,2.6)],3)
    if name=='ESP32-C3-MINI-1':
        fp.poly([(-6.6,5.6),(6.6,5.6)],3)
    for i,(num,x,y,W,H,*slot) in enumerate(pads):
        kind='OVAL' if slot or name=='TP1MM' else 'RECT'
        hole=dict(holeType='SLOT',width=mil(slot[0]),height=mil(.6)) if slot else None
        relative=90 if slot else None
        if name=='YX-16P-H10-FORK':
            relative=0
            hole=dict(holeType='ROUND' if slot[0]==.5 else 'SLOT',width=mil(slot[0]),height=mil(.5))
        elif name=='Y449-VERIFY':
            relative=0
            hole=(dict(holeType='ROUND',width=mil(.45),height=mil(.45)) if len(str(num))>1 and str(num)[0] in 'AB'
                  else dict(holeType='SLOT',width=mil(1.4),height=mil(.5)))
        fp.add('PAD','p'+str(i),groupId=0,netName='',layerId=12 if slot else 1,num=str(num),
               centerX=mil(x),centerY=mil(y),padAngle=0,hole=hole,defaultPad=dict(padType=kind,width=mil(W),height=mil(H),radius=0),
               specialPad=[],padOffsetX=0,padOffsetY=0,relativeAngle=relative,plated=True,
               padType='NORMAL',topSolderExpansion=None,bottomSolderExpansion=None,topPasteExpansion=None,
               bottomPasteExpansion=None,locked=False,zIndex=i+1,connectMode=None,spokeSpace=None,
               spokeWidth=None,spokeAngle=None,unusedInnerLayers=[],padLen=0)
    return fp.rows

def build(path,eta,*,source=None,title=None,status=None):
    src=ROOT/('Aurum-Desk-A1-ETA' if eta else 'Aurum-Desk-A1')
    name='Desk-Layout-'+('ETA' if eta else 'FP')
    if source is not None:src=source
    if title:name=title
    dst=path/name
    (dst/'pcb').mkdir(parents=True,exist_ok=False)
    (dst/'sch/Desk').mkdir(parents=True)
    p=json.loads(next(src.glob('*.eprj3')).read_text(encoding='utf8'))
    p['name']=name
    board=next(iter(p['profile']['boards']))
    b=Doc('PCB',name,board=board,parent='',zIndex=1)
    p['profile']['pcbs'][b.key]=dict(uuid=b.key,title=name,name=name,board=board,zIndex=1,
                                    source='',version='1797379200000',updateTime=1797379200000)
    (dst/(name+'.eprj3')).write_text(json.dumps(p,indent=2)+'\n',encoding='utf8')
    netmap=defaultdict(dict)
    (dst/'pins.csv').write_bytes((src/'pins.csv').read_bytes())
    for row in csv.DictReader((src/'pins.csv').read_text(encoding='utf-8-sig').splitlines()):
        netmap[row['Ref']][row['Pin']]='' if row['Net']=='-' else row['Net']
    assert set(netmap)==set(POS)-({'C26'} if not eta else set())
    assert not collisions(netmap),collisions(netmap)
    devs,unique,values={}, {}, {}
    for f in sorted((src/'sch/Desk').glob('*.esch2')):
        rows=[]
        docid=kind=ref=None
        for line in f.read_text(encoding='utf8').splitlines():
            h,v=map(json.loads,line.rstrip('|').split('||'))
            if h['type']=='DOCHEAD':
                kind=v['docType'];docid=v['uuid']
            if kind=='DEVICE' and h['type']=='META':
                ref=v['title'].split()[0]
                devs[ref]=docid
                values[ref]=v['attributes']['Manufacturer Part']
                v['attributes']['Footprint']=uid(pkg(ref))
                if ref in ('J2','J3','SW1','SW2','SW4'):
                    v['attributes'].pop('Candidate LCSC',None)
                    v['attributes']['Fit check']='Measure stock before routing'
            rows.append(rec(h,v))
            if kind=='SCH_PAGE' and h['type']=='ATTR':
                if v['key']=='Device':
                    ref=next(r for r,id_ in devs.items() if id_==v['value'])
                    rows.append(rec(dict(h,id=uid('attr'+ref),ticket=h['ticket']),dict(v,key='Footprint',value=uid(pkg(ref)))))
                if v['key']=='Unique ID':unique[ref]=v['value']
        # Restore strictly increasing record tickets within each modified document.
        for i,line in enumerate(rows):
            h,v=map(json.loads,line.rstrip('|').split('||'))
            if h['type']=='DOCHEAD': first=i
            else: rows[i]=rec(dict(h,ticket=i-first),v)
        (dst/'sch/Desk'/f.name).write_text('\n'.join(rows)+'\n',encoding='utf8')
    assert set(unique)==set(netmap)==set(devs)
    for net in sorted({n for pins in netmap.values() for n in pins.values()}):b.net(net)
    b.poly(OUTLINE,11,'BOARD_OUTLINE')
    librows=[]
    for key in sorted({pkg(r) for r in netmap}):librows+=footprint(key)
    placement=[]
    for r,nets in netmap.items():
        side,x,z,a=POS[r]
        top=side=='F'
        part=pkg(r)
        body,pads,srcid=LIB[part]
        cid=b.add('COMPONENT',partitionId='',groupId=0,layerId=1 if top else 2,x=mil(x),y=mil(z),
                  angle=(a if top else 180-a)%360,attrs={'Unique ID':unique[r],'Reuse Block':'','Group ID':'','Channel ID':''},
                  locked=False,zIndex=len(b.rows))
        for k,val in [('Footprint',uid(part)),('Device',devs[r]),('Designator',r)]:
            if k=='Designator':
                b.attr(cid,k,val,9 if top else 10,mil(x),mil(z),a%180)
            else:
                b.attr(cid,k,val,3 if top else 4)
        assert set(nets)<={str(row[0]) for row in pads},r
        for i,pad in enumerate(pads):
            num=str(pad[0])
            net=nets.get(num,'GND' if r in ('J3','J4') else '')
            b.add('PAD_NET',dump(['PAD_NET',cid,num,'p'+str(i)]),partitionId='',padNet=net,padLen=0)
        placement.append([r,values[r],part,srcid,side,x,z,a,body[2],'DNP' if r in ('C23','C24','C25') else 'OPEN' if r=='JP1' else 'REVIEW'])
        if status and r in status:placement[-1][-1]=status[r]
    (dst/'pcb'/(name+'.epcb2')).write_text('\n'.join(librows+b.rows)+'\n',encoding='utf8')
    with (dst/'placement-review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow('Ref Part Footprint Basis Side FusionX_mm FusionZ_mm SideCCW_deg H_mm Status'.split())
        w.writerows(placement)
    with (dst/'envelopes.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['Ref','Side','xMin','zMin','xMax','zMax','height'])
        for r in netmap:
            if r.startswith('TP') or r in ('JP1','C23','C24','C25'):continue
            box=next(rectangles(r))[1]
            w.writerow([r,POS[r][0],*[round(v,4) for v in box],LIB[pkg(r)][0][2]])
    print(name,len(placement),len(LIB),'patterns',sum(len(LIB[pkg(r)][1]) for r in netmap),'pads')
    info={}
    for r,part,pattern,basis,side,x,z,a,h,state in placement:
        body,*contacts=rectangles(r)
        pads=[[n,*[round(u,4) for u in box],netmap[r].get(n,'GND' if r in ('J3','J4') else ''),slot]
              for n,box,slot in contacts]
        info[r]=dict(part=part,pkg=pattern,side=side,x=x,z=z,a=a,status=state,holes=list(holes(r)),
                     box=[round(v,4) for v in body[1]],pads=pads)
    return info

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    target=parser.parse_args().output
    boards={key:build(target,key=='ETA') for key in ('ETA','FP')}
    template=(ROOT/'layout-template.html').read_text(encoding='utf8')
    (target/'Desk-Layout.html').write_text(template.replace('__LAYOUT__',dump(boards)),encoding='utf8')
