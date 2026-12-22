"""Apply the approved population to a C1.2 dual-port assembly without rerouting."""
import json
from pathlib import Path

PARTS = {
    'Q1': ('SI1308EDL   /   NMOS', 'SI1308EDL-T1-GE3'),
    'C4': ('4.7u_25V', 'CL10A475KA8NQNC'),
    'C21': ('4.7u_25V', 'CL10A475KA8NQNC'),
    'R3': ('6.98k', '6.98 kΩ ±1%'),
    'R4': ('220R', '0603WAF2200T5E'),
    'RT1': ('MF55_10k_B3950', 'MF55 10K 3950 25mm'),
}
def sync_flags(folder, variant):
    import csv
    with (folder/'assembly.csv').open(encoding='utf-8-sig') as fd:
        fit={r['Ref']:r[variant]=='FIT' for r in csv.DictReader(fd)}
    seen=set()
    for page in (folder/'sch/Desk').glob('*.esch2'):
        lines=page.read_bytes().splitlines(keepends=True)
        for n,line in enumerate(lines):
            if b'"Add into BOM"' not in line: continue
            obj=json.loads(line.split(b'||')[1].strip().rstrip(b'|'))
            ref=obj['title'].split()[0]
            flag=obj['attributes']['Add into BOM']
            want='yes' if fit[ref] else 'no'
            seen.add(ref)
            lines[n]=line.replace(f'"Add into BOM":"{flag}"'.encode(), f'"Add into BOM":"{want}"'.encode())
        if b''.join(lines)!=page.read_bytes():page.write_bytes(b''.join(lines))
    assert seen==fit.keys()

def apply(folder,variant):
    # Routing baseline retains the previous values. Copy the regenerated charge sheet
    # and population lists only if both projects use the same pin and footprint maps.
    from shutil import copyfile
    src=Path(__file__).resolve().parent/folder.name
    for file in ('pins.csv','envelopes.csv'):
        assert (src/file).read_bytes()==(folder/file).read_bytes()
    for file in ('sch/Desk/03-Charge.esch2','sch/Desk/05-Display.esch2','assembly.csv','placement-review.csv'):
        copyfile(src/file,folder/file)
    sync_flags(folder,variant)
    pcb=next((folder/'pcb').glob('*.epcb2'))
    rows=[tuple(map(json.loads,l.rstrip('|').split('||'))) for l in pcb.read_text(encoding='utf8').splitlines()]
    refs={b['value']:b for h,b in rows if h['type']=='ATTR' and b['key']=='Designator'}
    ticket=max(h.get('ticket',0) for h,b in rows)
    def dump(v): return json.dumps(v,ensure_ascii=False,separators=(',',':'))
    with pcb.open('ab') as f:
        for ref,values in PARTS.items():
            for key,value in zip(('Name','Manufacturer Part'),values):
                ticket+=1
                h=dict(type='ATTR',ticket=ticket,id='pop'+str(ticket))
                b=dict(refs[ref],key=key,value=value,keyVisible=False,valueVisible=False)
                f.write((dump(h)+'||'+dump(b)+'|\n').encode())
