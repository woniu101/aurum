"""Compare the routed boards and keep a compact Fusion report. Run after Fusion."""
from pathlib import Path
import csv,json,zipfile,collections
here=Path(__file__).resolve().parent
def records(folder):
    return [tuple(map(json.loads,line.rstrip('|').split('||'))) for line in next(folder.rglob('*.epcb2')).read_text(encoding='utf8').splitlines()]
common=[]
for kind in ['Rear','Side']:
    d=here/kind
    before=records(here.parent/'assembly-c12'/kind)
    after=records(d)
    assert len(before)==len(after)
    delta=collections.Counter()
    j1=False
    for (h,b),(hh,c) in zip(before,after):
        assert h==hh
        t=h['type']
        if t=='META':j1=c.get('title')=='FPC24-C13'
        if b==c:continue
        delta[t]+=1
        if t=='PAD':assert j1
        if t in ['LINE','VIA']:
            assert b['netName']==c['netName']
            assert all(v*.0254 < -15 for k,v in c.items() if k.endswith('X') and abs(v-b[k])>.001)
    assert delta==dict(PAD=26,LINE=38,VIA=8,META=2,ATTR=1,STRING=1)
    common.append([(h,b) for h,b in after if h['type'] in ('LINE','VIA','PAD','POUR','POLY','PAD_NET')])
    print(kind,delta)
    with next(d.rglob('pins.csv')).open(encoding='utf-8-sig') as f:
        nets={r[1]+'.'+r[2]:r[-1] for r in csv.reader(f)}
    for net,terms in {'IN5':'JP1.1 R3.1 U2.4 Q2.1 D4.2','TEMP':'U2.1 R37.1 R3.2 U3.3 R4.1','CE':'U2.8 R7.2 R18.1 U3.1','CE_PULL':'R7.1 JP1.2','GND':'R37.2 RT1.2 R18.2 J2.2','BAT':'U2.5 J2.1 Q2.3','SYS':'Q2.2 D4.1 SW4.3','NTC_PAD':'RT1.1 R4.2'}.items():
        assert all(nets[p]==net for p in terms.split())
    for name in ('SH','YX'):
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
        assert text.count('LOCK OPEN')==2 and text.count('Gap mm')==6
        assert not any('19 FPC' in s and not s.startswith('Gap mm') for s in text.splitlines())
        (sub/'interference.txt').write_text(text,encoding='utf8')
assert common[0]==common[1]
print('Same board. CE, TEMP and battery paths checked. Four Fusion archives and logs checked.')
