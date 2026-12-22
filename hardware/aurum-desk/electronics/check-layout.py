from pathlib import Path
import json,subprocess,sys,shutil,tempfile,csv
from collections import Counter
ROOT=Path(__file__).resolve().parent
import importlib.util
sys.dont_write_bytecode=True
spec=importlib.util.spec_from_file_location('placement',ROOT/'make-layout.py')
layout=importlib.util.module_from_spec(spec)
spec.loader.exec_module(layout)
def cli(*args):
    run=subprocess.run(['lceda-pro',*args],capture_output=True,encoding='utf8',timeout=100,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if not run.stdout.strip():raise RuntimeError(run.stderr[:300])
    reply=json.loads(run.stdout)
    if not reply['ok']:raise RuntimeError(str(reply['error'])[:500])
    return reply['value']

def check(dst):
    import c1
    side_only=dst.name==c1.SIDE12
    c12=side_only or dst.name==c1.TITLE12
    c11=c12 or dst.name==c1.TITLE11
    layout=c1.layout(c11,c12) if c11 or dst.name==c1.TITLE else globals()['layout']
    src=next(dst.glob('*.eprj3'))
    pcb=next(iter(json.loads(src.read_text(encoding='utf8'))['profile']['pcbs']))
    sid=cli('open','--headless','--path',str(src.resolve()))['sessionId']
    def js(code):return cli('invoke','--session',sid,'--code',code.replace('\n',' '))
    try:
        res=js("""
        for(let i=0;i<30;i++){if ((await eda.dmt_Schematic.getAllSchematicsInfo())?.[0]?.page?.length>=6)break; await new Promise(f=>setTimeout(f,300))}
        const doc=await eda.dmt_EditorControl.openDocument('"""+pcb+"""');
        await new Promise(f=>setTimeout(f,700));
        const pcs=await eda.pcb_PrimitiveComponent.getAll();
        const tracks=(await eda.pcb_PrimitiveLine.getAll()).length;
        const vias=(await eda.pcb_PrimitiveVia.getAll()).length;
        const pours=(await eda.pcb_PrimitivePour.getAll()).length;
        if(pours)await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
        const dr=await eda.pcb_Drc.check(false,false,true);
        const pads=await eda.pcb_PrimitivePad.getAll();
        const padInfo=pads.map(p=>[p.getState_Net(),p.getState_X(),p.getState_Y()]);
        const data=pcs.map(c=>[c.getState_Designator(),c.getState_Layer(),c.getState_X(),c.getState_Y(),c.getState_Rotation(),c.getState_Pads().map(p=>[p.padNumber,p.net])]);
        return {tracks,vias,pours,components:data,netNames:await eda.pcb_Net.getAllNetsName(),pads:padInfo,errors:dr.map(x=>[x.name,x.count])};
        """)
        sch=js("""
        const pages=(await eda.dmt_Schematic.getAllSchematicsInfo())[0].page;
        for(const p of pages)await eda.dmt_EditorControl.openDocument(p.uuid);
        const list=await eda.sch_Drc.check(false,false,true);
        const f=await eda.sch_ManufactureData.getNetlistFile();
        const items=Object.values(JSON.parse(await f.text()).components);
        return {errors:list.map(i=>i.rule),parts:items.map(c=>[c.props.Designator,c.props.Footprint,
                    Object.values(c.pinInfoMap).map(p=>[p.number,p.net||''])])};
        """)
    finally:
        cli('session','close','--session',sid)
    expected={(row['Ref'],row['Pin']):'' if row['Net']=='-' else row['Net'] for row in
              csv.DictReader((dst/'pins.csv').read_text(encoding='utf-8-sig').splitlines())}
    refs={r for r,p in expected}
    for r,n in [('SW1','KEY_MODE'),('SW2','KEY_SYNC')]:
        assert [expected[r,str(i)] for i in (1,2,3,4)]==['GND','GND',n,'GND']
    assert [expected['SW4',i] for i in '1234']==['GND','BUCK_EN','SYS','GND']
    if side_only:
        assert not refs.intersection(c1.OMIT_SIDE)
        assert not any(n.startswith(('SIDE_', 'REAR_')) for n in expected.values())
        assert [expected['J3',p] for p in ('A6','A7','B6','B7')]==['USB_P','USB_M']*2
    if 'J4' in refs or side_only:
        # Independent of the generated pins.csv. Good Display GDEY0213B74 pp. 7–9, 29.
        display = {
            'J1': '- GDR RESE - VSH2 - - GND EPD_BUSY EPD_RST_N EPD_DC EPD_CS_N '
                  'EPD_SCLK EPD_MOSI EPD_3V3 EPD_3V3 GND EPD_VDD - VSH1 PREVGH VSL PREVGL VCOM',
            'Q1': 'GDR RESE SW_EPD', 'L1': 'EPD_3V3 SW_EPD',
            'R1': 'GDR GND', 'R2': 'RESE GND', 'C3': 'SW_EPD PUMP',
            'D1': 'PUMP PREVGL', 'D2': 'GND PUMP', 'D3': 'PREVGH SW_EPD',  # K, A
            'C2': 'VSH2 GND', 'C4': 'EPD_3V3 GND', 'C5': 'PREVGH GND', 'C6': 'EPD_3V3 GND',
            'C7': 'EPD_VDD GND', 'C9': 'VSH1 GND', 'C10': 'VSL GND', 'C11': 'PREVGL GND',
            'C12': 'VCOM GND', 'R32': 'RXD0 EPD_BUSY', 'R33': 'TXD0 EPD_DC', 'R31': '3V3 EPD_3V3'
        }
        for ref,nets in display.items():
            assert {p:n for (r,p),n in expected.items() if r==ref} == {
                str(i):'' if n=='-' else n for i,n in enumerate(nets.split(),1)},ref
        for p,net in zip('5 16 20 21 30 31'.split(),'EPD_CS_N EPD_RST_N EPD_SCLK EPD_MOSI RXD0 TXD0'.split()):
            assert expected['U1',p]==net,p
        assembly={row['Ref']:row for row in csv.DictReader((dst/'assembly.csv').read_text(encoding='utf-8-sig').splitlines())}
        assert assembly['C4']['Part']=='CL10A475KA8NQNC' and assembly['C4']['Package']=='C0603'
        sch5=(dst/'sch'/'Desk'/'05-Display.esch2').read_text(encoding='utf8')
        assert '4.7u_25V' in sch5 and assembly['C4']['Part'] in sch5 and '4.7u_16V' not in sch5
        assert layout.POS['J1'][0]=='F' and layout.POS['J1'][3]==(-102 if c11 else -90)
        print('GDEY0213B74: J1 pins 1-24, boost circuit, C4, SPI and series links checked.')
        for k,v in {'SW3.1':'BOOT_N','U1.23':'BOOT_N','U1.6':'USB_IN_N','Q5.3':'USB_IN_N',
                    'Q5.1':'SENSE_B','R35.1':'IN5','R37.1':'TEMP','R37.2':'GND',
                    'J4.A6':'REAR_P','J4.B7':'REAR_M','J3.A6':'SIDE_P','J3.B7':'SIDE_M'}.items():
            if not (side_only and k.startswith(('J3.','J4.'))):assert expected[tuple(k.split('.'))]==v,k
    assert sum(len(list(layout.holes(r))) for r in refs)==8
    fp=list(layout.rectangles('J1'))[1:25]
    assert [p for p,_,_ in fp]==list(map(str,range(1,25)))
    import math
    for a,b in zip(fp,fp[1:]):
        dx,dz=a[1][0]-b[1][0],a[1][1]-b[1][1]
        assert dz>0 and abs(math.hypot(dx,dz)-.5)<1e-6
        assert abs(math.degrees(math.atan2(dx,dz))-(12 if c11 else 0))<1e-5
    print(dst.name, len(expected), 'logical pins,',len(res['pads']),'pads,',len(res['netNames']),'nets')
    print('PCB',res['errors'],'SCH',Counter(sch['errors']))
    assert not sch['errors']
    assert {(r,str(n)):net for r,fp,pins in sch['parts'] for n,net in pins}==expected
    assert {r for r,fp,pins in sch['parts'] if fp}==refs
    assert {c[0] for c in res['components']}==refs and len(res['components'])==len(refs)
    assert set(res['netNames'])==set(expected.values())-{''}
    assert not layout.collisions(refs)
    geom=Counter()
    for ref,layer,x,z,angle,pads in res['components']:
        side,X,Z,A=layout.POS[ref]
        assert layer==(1 if side=='F' else 2),ref
        assert abs(x*.0254-X)<.001 and abs(z*.0254-Z)<.001,ref
        assert round(angle)%360==(A if side=='F' else 180-A)%360, (ref,angle)
        terms=Counter()
        for n,box,slot in list(layout.rectangles(ref))[1:]:
            net=expected.get((ref,n),'GND' if ref in ('J3','J4') else '')
            terms[n,net]+=1
            geom[net,round((box[0]+box[2])/2,3),round((box[1]+box[3])/2,3)]+=1
        assert terms==Counter((str(n),net or '') for n,net in pads),ref
    assert sum(geom.values())==len(res['pads'])
    actual=Counter((n or '',round(x*.0254,3),round(z*.0254,3)) for n,x,z in res['pads'])
    # LCEDA's readback quantizes transformed coordinates. Match each contact only once.
    largest=0
    for net,x,y in geom.elements():
        delta,pin=min((max(abs(x-u),abs(y-v)),(n,u,v)) for n,u,v in actual if n==net and actual[n,u,v])
        assert delta<.003,(net,x,y,pin)
        largest=max(delta,largest)
        actual[pin]-=1
    print('Largest rounded pad coordinate delta (mm)',round(largest,4))
    if res['tracks']:
        print('Routed',res['tracks'],'segments',res['vias'],'vias',res['pours'],'zones')
        assert not res['errors'],res['errors']
        print('All terminals checked after copper rebuild.')
        return
    assert all(k=='Connection Error' for k,n in res['errors']),res['errors']
    print('All schematic and PCB terminals checked. Placement only, unrouted.')

if __name__=='__main__':
    if not __debug__: raise RuntimeError("Run without -O")
    (ROOT/'build').mkdir(exist_ok=True)
    root=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT
    for target in sys.argv[2:] or ['Desk-Layout-ETA','Desk-Layout-FP']:
        with tempfile.TemporaryDirectory(dir=ROOT/'build') as tmp:
            check(shutil.copytree(root/target,Path(tmp)/target))
