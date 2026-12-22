"""Compare the routed boards and keep a compact Fusion report. Run after Fusion."""
from pathlib import Path
import csv,json,zipfile,collections
here=Path(__file__).resolve().parent
def records(folder):
    return [tuple(map(json.loads,line.rstrip('|').split('||'))) for line in next(folder.rglob('*.epcb2')).read_text(encoding='utf8').splitlines()]
common=[]
for kind in ['Rear','Side']:
    d=here/kind
    before=records(here.parent/'assembly-c13'/kind)
    after=records(d)
    assert len(before)+2==len(after) and after[-2][0]['id']=='silkU1'
    h0,ep=after[-1]
    assert h0['id']=='epGndU2' and ep['netName']=='GND' and ep['layerId']==1
    assert abs(ep['width']*.0254-.50)<.001
    def bottom_text(h,b):
        return b.get('layerId')==4 and (h['type']=='STRING' or
                (h['type']=='ATTR' and b.get('valueVisible')))
    silk=[b for h,b in after if bottom_text(h,b)]
    assert len(silk)==27 and all(b.get('mirror') is False for b in silk)
    delta=collections.Counter()
    j1=False
    for (h,b),(hh,c) in zip(before,after):
        assert h==hh
        t=h['type']
        if bottom_text(h,b):
            # Account for the C1.4 bottom text fix separately from geometry changes.
            b=dict(b,mirror=False)
        if t=='META':j1=c.get('title') in ('MSK-SMD-VERIFY','SIDE-VERIFY','SO8-EP-VERIFY')
        if h.get('id') in ('pop1946','pop1947'):
            assert c['parentId']=='e318' and c['value'] in ('10u_25V','CL10A106MA8NRNC')
            continue
        if t=='PAD_NET' and json.loads(h['id'])[1:3]==['e299','9']:
            assert c['padNet']=='GND'
            continue
        if b==c:continue
        delta[t]+=1
        if t=='PAD':assert j1
        if t in ['LINE','VIA']:
            assert b['netName']==c['netName']
            assert b['netName'] in ('SYS','BOOT_N')
    assert delta==dict(PAD=12,LINE=6,COMPONENT=11,META=3,FILL=2,STRING=3)
    common.append([(h,b) for h,b in after if h['type'] in ('LINE','VIA','PAD','POUR','POLY','PAD_NET')])
    print(kind,delta)
    with next(d.rglob('pins.csv')).open(encoding='utf-8-sig') as f:
        nets={r[1]+'.'+r[2]:r[-1] for r in csv.reader(f)}
    for net,terms in {'IN5':'JP1.1 R3.1 U2.4 Q2.1 D4.2','TEMP':'U2.1 R37.1 R3.2 U3.3 R4.1','CE':'U2.8 R7.2 R18.1 U3.1','CE_PULL':'R7.1 JP1.2','GND':'U2.3 U2.9 R37.2 RT1.2 R18.2 J2.2','BAT':'U2.5 J2.1 Q2.3','SYS':'Q2.2 D4.1 SW4.3','NTC_PAD':'RT1.1 R4.2'}.items():
        assert all(nets[p]==net for p in terms.split())
    for name in ('YX',):
        sub=d/name
        import zstandard,struct,zlib
        with (sub/'Desk-fit.f3d').open('rb') as src,zipfile.ZipFile(src) as z:
            assert z.infolist()
            for info in z.infolist():
                if info.compress_type==93:
                    src.seek(info.header_offset+26)
                    src.seek(sum(struct.unpack('<HH',src.read(4))),1)
                    data=zstandard.ZstdDecompressor().decompress(src.read(info.compress_size),max_output_size=info.file_size)
                    assert len(data)==info.file_size and zlib.crc32(data)==info.CRC
                else:z.read(info)
        log=sub/'fit.log'
        text=(log if log.exists() else sub/'interference.txt').read_text(encoding='utf8')
        assert text.count('LOCK OPEN')==4 and text.count('Gap mm')==12 and text.count('POSE (')==4
        assert not any('19 FPC' in s and not s.startswith('Gap mm') for s in text.splitlines())
        for line in text.splitlines():
            if line.startswith('Interferences '):
                assert int(line.split()[1])==(11 if kind=='Side' else 3)
            if 'EDA Board' in line:assert kind=='Rear' and 'EDA J4 ' in line and ' 0.004 (' in line
            if 'EDA J3 ' in line:assert line.count('EDA J3 ')==2
        assert text.count('Key 0 Stem0 0.2')==1 and text.count('Key 1 Stem1 0.2')==1
        assert text.count('Switch Slider lever 0.0')==2
        (sub/'interference.txt').write_text(text,encoding='utf8')
assert common[0]==common[1]
print('Same board. CE, TEMP and battery paths checked. Two Fusion archives and logs checked.')
