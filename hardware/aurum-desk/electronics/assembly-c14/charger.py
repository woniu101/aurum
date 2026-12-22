"""Apply the C1.4 common charger change to C1.3-derived data, without moving components."""
import json


def record(h, b):
    return '||'.join(json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in (h, b)) + '|'


def extend(lines, start, count, index, names, shift):
    # Duplicate the existing 3/GND pin or its net stub with a fresh parent ID.
    records = [tuple(map(json.loads, line.rstrip('|').split('||'))) for line in lines]
    first = records[start][0]['id']
    next_ticket = records[index-1][0]['ticket'] + 1
    new = []
    for i, (h, b) in enumerate(records[start:start+count]):
        h.update(id=names[i], ticket=next_ticket+i)
        if 'zIndex' in b:
            b['zIndex'] = h['ticket']
        for k in ('parentId','lineGroup'):
            if k in b:
                assert b[k]==first
                b[k]=names[0]
        for k in ('y','startY','endY'):
            if b.get(k) is not None:
                b[k]+=shift
        if b.get('key')=='Pin Name':
            b['value']='EP'
        elif b.get('key')=='Pin Number':
            b['value']='9'
        elif h['type']=='TEXT':
            b['value']='9   EP'
        new.append(record(h,b))
    return lines[:index]+new+lines[index:]


def charge(name, text):
    old, new = 'CL10A475KA8NQNC', 'CL10A106MA8NRNC'
    if name=='03-Charge.esch2':
        assert 'EP TBD' in text and text.count(old)==1
        text=text.replace('EP TBD','EP GND').replace(old,new).replace('C69335','C96446').replace('4.7u_25V','10u_25V')
        text=text.replace('U2 背焊盘','U2 底片接地与温升')
        lines=text.splitlines()
        left=next(i for i,l in enumerate(lines) if '"value":"3   GND"' in l)-4
        end=next(i for i,l in enumerate(lines[1:],1) if '"type":"DOCHEAD"' in l)
        lines=extend(lines,left,5,end,['c14e90000000000'+str(i) for i in range(5)],20)
        wire,=[i for i,l in enumerate(lines) if '"startX":160,"startY":280,"endX":120,"endY":280' in l]
        assert '"value":"GND"' in lines[wire+1]
        lines=extend(lines,wire-1,3,len(lines),['c14e91000000000'+str(i) for i in range(3)],20)
        return '\n'.join(lines)+'\n'
    if name.endswith('.epcb2'):
        lines=text.replace('C81910 / EP TBD','C81910 / EP GND').splitlines()
        changed=0
        for i,line in enumerate(lines):
            h,b=map(json.loads,line.rstrip('|').split('||'))
            if h['type']=='PAD_NET' and json.loads(h['id'])[1:3]==['e299','9']:
                assert not b['padNet']
                b['padNet']='GND'
                lines[i]=record(h,b)
                changed+=1
            if h['type']=='ATTR' and b.get('parentId')=='e318' and b.get('value') in (old,'4.7u_25V'):
                lines[i]=line.replace(old,new).replace('4.7u_25V','10u_25V')
                changed+=1
        assert changed==3 and h['id']=='silkU1'
        # Local x=+0.635 passes through pad 3. Stay on the component side, clear of SYS.
        def mil(x): return round(x/.0254,5)
        track=dict(partitionId='', groupId=0, netName='GND', locked=False, layerId=1,
                   startX=mil(11.885),startY=mil(11.3),endX=mil(11.885),endY=mil(8.528),
                   width=mil(.50),zIndex=-1)
        lines.append(record(dict(type='LINE',ticket=h['ticket']+1,id='epGndU2'),track))
        return '\n'.join(lines)+'\n'
    if name=='pins.csv':
        last='03-Charge,U2,8,CE,CE'
        assert last in text and 'U2,9,' not in text
        return text.replace(last,last+'\n03-Charge,U2,9,EP,GND')
    if name in ('assembly.csv','placement-review.csv'):
        assert 'C21,'+old in text
        return text.replace('C21,'+old,'C21,'+new).replace('C81910 / EP TBD','C81910 / EP GND')
    return text
