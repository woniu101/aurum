"""Read the ChatX epro2 in place. Compare the actual PCB instances, not library defaults."""
import sys, json, zipfile, math
from pathlib import Path

def records(raw):
    for line in raw.decode('utf-8-sig').splitlines():
        if '||' in line:
            yield tuple(map(json.loads,line.rstrip('|').split('||',1)))

def instance(rows):
    part, = [b['parentId'] for h,b in rows if h['type']=='ATTR'
             and b.get('key')=='Designator' and b['value']=='U2']
    attrs={b['key']:b['value'] for h,b in rows if h['type']=='ATTR' and b.get('parentId')==part}
    component, = [b for h,b in rows if h['type']=='COMPONENT' and h['id']==part]
    nets={json.loads(h['id'])[2]:b['padNet'] for h,b in rows
          if h['type']=='PAD_NET' and json.loads(h['id'])[1]==part}
    return component,attrs,nets

def exposed(rows):
    pad, = [b for h,b in rows if h['type']=='PAD' and b.get('num')=='9']
    assert pad['centerX']==pad['centerY']==0
    shape=pad['defaultPad']
    return shape['padType'],*[round(shape[k]*.0254,3) for k in ('width','height')]

def compare(source):
    with zipfile.ZipFile(source) as z:
        file, = [n for n in z.namelist() if n.endswith('.epru')]
        docs={}
        for h,b in records(z.read(file)):
            if h['type']=='DOCHEAD':
                docs[b['docType'],b['uuid']]=d=[]
            d.append((h,b))
    board, = [d for (t,_),d in docs.items() if t=='PCB' and any(
        h['type']=='META' and b['title']=='ESP_ChatX_V2.2' for h,b in d)]
    part,attrs,nets=instance(board)
    dev=docs['DEVICE',attrs['Device']][1][1]['attributes']
    pads=docs['FOOTPRINT',attrs['Footprint']]
    print('ChatX',dev['Manufacturer Part'],dev['Supplier Part'],exposed(pads),nets)
    assert dev['Supplier Part']=='C81910' and nets['9']==nets['3']=='GND'
    assert nets['1']=='GND' and nets['4']==nets['8']
    holes=[]
    for h,b in pads:
        if h['type']!='VIA':continue
        assert nets[h['id']]=='GND'
        holes.append(tuple(round(b[k]*.0254,6) for k in
                       ('centerX','centerY','holeDiameter','viaDiameter')))
    assert len(holes)==4
    print('x/y/drill/land mm in footprint axes',holes)
    here=Path(__file__).resolve().parent
    for kind in ('Rear','Side'):
        src, = (here/kind/'Desk-C1.4-ETA').rglob('*.epcb2')
        rows=list(records(src.read_bytes()))
        u,attrs,nets=instance(rows)
        assert u['angle']==0 and u['layerId']==1 and nets['3']=='GND' and nets['9']=='GND'
        active=False
        pads=[]
        for h,b in rows:
            if h['type']=='DOCHEAD':
                active=b.get('uuid')==attrs['Footprint']
            if active:pads.append((h,b))
        print(kind,exposed(pads),nets)
        crossed=0
        for h,b in rows:
            if h['type']!='LINE' or b['layerId']!=2:continue
            x,y,X,Y=[(b[k]-u[j])*.0254 for k,j in
                     zip(('startX','startY','endX','endY'),'xyxy')]
            if abs(y-Y)>.0001 or x*X>=0 or abs(y)>1.205:continue
            w=b['width']*.0254
            # Test the four old vias in the new package's local axes.
            margins=[abs(d-y)-(w+diam)/2 for a,d,_,diam in holes if min(x,X)<=a<=max(x,X)]
            if not margins:continue
            print(b['netName'],'center y, width, closest edge gap',round(y,4),round(w,4),round(min(margins),4))
            if b['netName']=='SYS':crossed+=sum(m<0 for m in margins)
        assert crossed==2

if __name__=='__main__':
    compare(sys.argv[1])
