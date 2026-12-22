"""Desk C1. Generate one ETA PCB with mutually exclusive rear and side USB variants."""
import importlib.util
import subprocess
import sys
import tempfile
import csv
from pathlib import Path

ROOT=Path(__file__).resolve().parent
TITLE='Desk-C1-ETA'
EXTRA={
    # GDEY0213B74 reference circuit §12, C4 only. Keep C21 on its own BOM line.
    'C4':('CL10A475KA8NQNC','0603','C69335','1'),
    'J4':('TYPE-C 16PIN(Y449) H10.5','DIP-16','VERIFY','1'),
    'Q5':('S8050 J3Y B-E-C','SOT-23','VERIFY','1'),
    'R35':('100k','0603','STOCK','1'),
    'R36':('100k','0603','STOCK','1'),
    'R37':('0R TEMP OPTION','0603','DNP','0'),
    **{f'R{i}':('0R USB SELECT','0603','STOCK','0' if i<=39 else '1') for i in range(38,42)}
}
STATUS={'J3':'SIDE ONLY','J4':'REAR ONLY','R37':'DNP / HOLD','JP1':'OPEN',
        'R38':'SIDE ONLY','R39':'SIDE ONLY','R40':'REAR ONLY','R41':'REAR ONLY'}

TITLE12='Desk-C1.2-ETA'
SIDE12='Desk-C1.2-Side-ETA'
OMIT_SIDE=('J4','R38','R39','R40','R41')
YX='YX-16P-H10-FORK'
YX_PART='Type-C母座_16P_立插鱼叉脚10.0'

def interface_sheet(Page,pins,c12=False,side_only=False):
    if side_only:
        p=Page('Options','侧出专板与供电识别   /   C1.2','JP1 保持断开。仅 J3，数据线见 02。')
        p.text(55,155,'J3 直连 USB_P / USB_M，保留 U5、R28 和 R29。',16)
    else:
        p=Page('Options','两种 USB 方向与供电识别   /   C1','J3、J4 严禁同装。JP1 保持断开。无温检配置仅供评审，禁止用于未验证的电芯。')
        p.text(50,105,'01    J4 背出   /   优信 16P 立插鱼叉脚 H10' if c12 else '01    J4 背出   /   Y449 立式',16)
        p.place('J4',270,380,'YX 16P H10' if c12 else 'Y449 16P DIP',pins.replace('USB_', 'REAR_'),220,40)
        p.text(550,105,'02    数据选择   /   成对选装',16)
        p.bank(700,190,['R38 0R SIDE_M USB_M','R39 0R SIDE_P USB_P',
                        'R40 0R REAR_M USB_M','R41 0R REAR_P USB_P'],110)
    p.text(1020,105,'03    GPIO3   /   外电低有效',16)
    p.place('Q5',1170,195,'S8050','B/SENSE_B E/GND C/USB_IN_N',160)
    p.bank(1170,320,['R35 100k IN5 SENSE_B','R36 100k SENSE_B GND','R15 10k MCU_3V3 USB_IN_N'],100)
    p.bank(700,690,['R37 DNP TEMP GND'])
    if side_only:
        p.text(55,705,'侧出专板不支持背出座选焊。',15)
    else:
        p.text(55,656,'J3 侧出焊 R38、R39',15)
        p.text(55,705,'J4 背出焊 R40、R41',15)
        p.text(55,754,'VBUS、CC 仅供单座使用',15)
    p.text(550,760,'R37 默认空置。温检装配保留 RT1、U3。',14)
    p.text(1000,660,'SW3 仅接 GPIO9，见 06。',14)
    p.text(1000,705,'GPIO3 不可直接接 5 V。',14)
    p.save()

def configure(m,c12=False):
    m.OUTLINE[4:4]=[(31,7.2),(38.9,7.2),(38.9,18.25),(31,18.25)]
    m.PKG.update(J4='Y449-VERIFY',Q5='J3Y-VERIFY',SW3='BOOT-VERIFY')
    m.lib('J3Y-VERIFY',*m.LIB['SOT23'][:2],'S8050 J3Y 1B 2E 3C / check stock')
    m.lib('BOOT-VERIFY',*m.LIB['PAIR-VERIFY'][:2],'3x4 candidate')
    # Both drawings use the same pin centres, viewed from mounting side. Mirror once on B.
    pads=[]
    for row,z in [('A1 A4 A5 A6 A7 A8 A9 A12',.70),('B12 B9 B8 B7 B6 B5 B4 B1',-.70)]:
        for n,x in zip(row.split(),(-3.25,-2.3,-1.35,-.45,.45,1.35,2.3,3.25)):
            # Preserve the drawing's hole centres. Extend copper across the rows.
            # Outer VBUS/GND pairs have .95 pitch, the four central pins .90.
            width=.78 if abs(x)>=2.3 else .73
            pads.append((n,x,z,width,1.0,.50) if c12 else (n,x,z,.73,.73,.45))
    for i,(x,z) in enumerate([(-2,1.93),(2,1.93),(2,-1.93),(-2,-1.93)]):
        pads.append((17+i,x,z,2,.9,1.6) if c12 else (17+i,x,z,1.8,.9,1.4))
    if c12:
        m.PKG['J4']=YX
        m.lib(YX,(9.5,4.76,10),pads,'YX H10 PDF / XY clearance proxy')
    else:m.lib('Y449-VERIFY',(9.5,4.76,10.5),pads,'Y449 rev C / round drill trial')
    for r in ('J1 C2 C5 C6 C7 C9 C10 C11 C12 Q1 R1 R2 D1').split():
        side,x,z,a=m.POS[r]
        m.POS[r]=(side,round(x+1.2,3),z,a)
    m.POS.update(J3=('F',35.05,12.72,90),J4=('B',28,12.1,0),SW3=('B',-18.65,33.3,0),SW4=('B',-11,33.25,0),
                 L1=('F',-17.35,8.65,180),R31=('F',-17.35,5.1,0),R15=('F',11.5,26.9,0),R25=('F',21,9,0),R26=('F',21,14.65,0),
                 U5=('F',20.8,11.9,90),D5=('F',27.1,18.7,0))
    m.place('F','''
Q5 11.55 24
R35 8.35 23.3 90
R36 8.35 26.2 90
R37 6.95 6.15 90
R38 23.9 16.04
R39 23.9 17.44
R40 24.05 8.55 90
R41 25.45 8.20 90
''')
    return m

TITLE11='Desk-C1.1-ETA'

def layout(c11=False,c12=False):
    spec=importlib.util.spec_from_file_location('layout',ROOT/'make-layout.py')
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    configure(m,c12)
    if c11:
        import runpy
        flex=runpy.run_path(str(ROOT.parent/'enclosure/c11/flex.py'))
        m.POS.update(J1=flex['J1'])
        for r,x,z,a in [('C4',-21.9,6.45,90), ('L1',-17.35,7.2,180), ('R31',-24,6.25,90),
                         ('C2',-16.4,19.15,0), ('C5',-18.03,13.6,0), ('C6',-17.70,15,0),
                         ('C7',-17.35,16.35,0), ('C9',-17.25,17.75,0), ('C10',-15.38,12.05,0),
                         ('C11',-18.6,12.2,0), ('C12',-18.65,10.95,0), ('D3',-13.1,8.7,-90)]:
            m.POS[r]=('F',x,z,a)
    return m

def build(target,c11=False,c12=False,side_only=False):
    c12=c12 or side_only
    c11=c11 or c12
    title=TITLE12 if c12 else TITLE11 if c11 else TITLE
    html='Desk-C1.2.html' if c12 else 'Desk-C1.1.html' if c11 else 'Desk-C1.html'
    m=layout(c11,c12)
    if side_only:
        title,html=SIDE12,'Desk-C1.2-Side.html'
        for ref in OMIT_SIDE: del m.POS[ref]
    assert not m.collisions(m.POS),m.collisions(m.POS)
    if (target/title).exists() or (target/html).exists():
        raise FileExistsError('Choose an empty output path to preserve prior EDA edits.')
    with tempfile.TemporaryDirectory() as work:
        src=Path(work)/'schematic'
        subprocess.run([sys.executable,str(ROOT/'make-a1.py'),'--side12' if side_only else '--c12' if c12 else '--c11' if c11 else '--c1',str(src)],check=True)
        info=m.build(target,True,source=src,title=title,status=STATUS)
    for key in (['J3'] if side_only else ['J3','R38','R39']):
        info[key]['status']='侧出专用'
    for key in ([] if side_only else ['J4','R40','R41']):
        info[key]['status']='背出专用'
    template=(ROOT/'layout-template.html').read_text(encoding='utf8')
    if c11:
        # The preview rotates the whole part, not individual AABB pads.
        j=info['J1']
        x,z=j['x'],j['z']
        m.POS['J1']=('F',x,z,-90)
        body,*pads=m.rectangles('J1')
        j['box']=body[1]
        for pad,(_,b,_) in zip(j['pads'],pads):
            pad[1:5]=b
        template=template.replace("""'<g class="part" data-ref="'""","""'<g '+(r==='J1'?'transform="rotate(12 '+d.x+' '+(-d.z)+')" ':'')+'class="part" data-ref="'""")
        template=template.replace("const rot=[","const rot=r==='J1'?-90:[")
        start=template.index("   if(r==='J1')body+=")
        end=template.index("   if(r==='U1')",start)
        template=template[:start]+f"""   if(r==='J1')body+='<g transform="translate({x} {-z})" fill="white" font-size=".82" text-anchor="middle"><path d="M.82 -5.75 l-.58 -.32 v.64 Z" fill="#ffeaad"/><text x="-1" y="-5.45">1</text><text x="-1" y="6">24</text></g>';
"""+template[end:]
    svg='M' +'L'.join(f'{x} {-z}' for x,z in m.OUTLINE)+'Z'
    page=(template.replace('__LAYOUT__',m.dump({'ETA':info})).replace('　　A1','　　C1')
          .replace('58 × 31','65.9 × 31').replace('width:64mm','width:74mm')
          .replace('-30 -38 64 37','-30 -38 74 37').replace('-34 -38 64 37','-44 -38 74 37')
          .replace('M-27 -4H26V-6.7H31V-31H16V-35H-27Z',svg)
          .replace('<option value="FP">FP6381A 对照</option>','')
          .replace('</select><input','</select><select id="port" aria-label="USB 装配"><option>背出</option><option>侧出</option><option>全部焊位</option></select><input')
          .replace('if(d.side!==side)continue;',"""if(d.side!==side)continue;
   const mode=el('port').value, skip=mode!=='全部焊位' && d.status.endsWith('专用') && !d.status.startsWith(mode);""")
          .replace('class="part" data-ref=',"""class="part" opacity="'+(skip ? .23 : 1)+'" data-ref=""")
          .replace('if(hole)body+=rect','''if(hole&&r==="J4"){
     if(/^[AB]/.test(n))body+='<circle cx="'+s*(x+X)/2+'" cy="'+(-(y+Y)/2)+'" r=".225" fill="#142928"/>';
     else body+=rect([x+.2,y+.2,X-.2,Y-.2],'fill="#142928" rx=".25"');
    }else if(hole)body+=rect''')
          .replace('el(\'model\').onchange=draw;',"""el('port').onchange=draw;el('model').onchange=draw;""")
          .replace('左侧进排线，右侧出 USB-C。','J3 侧出配 R38、R39，J4 背出配 R40、R41。淡色为该装配不焊。')
          .replace('圆孔为定位孔。','J4 贯穿双面，按电池侧显示。')
          .replace('Aurum-A1-BOM.html">查 BOM','../docs/c1-plan.md">装配说明')
          .replace('C23～C25 默认不装','C23～C25、R37 默认不装，两个 USB 座严禁同装')
          .replace('M-20 -25.15','M-18.8 -25.15'))
    if c11:
        page=page.replace('　　C1</b>','　　C1.1</b>').replace('双面布局</title>','C1.1 双面布局</title>')
        page=page.replace('../docs/c1-plan.md','../enclosure/c11/README.md').replace('J1 上端','J1 顺时针斜放 12°，上端')
        page=page.replace('class="part" data-ref=', '''class="part" opacity="'+(skip ? .23 : 1)+'" data-ref=''')
    if c12:
        page=page.replace('C1.1','C1.2').replace('c11/README','c12/README').replace('r=".225"','r=".25"')
        page=page.replace("r.startsWith('TP') ? .5 : .04","r==='J4' ? Math.min(X-x,Y-y)/2 : r.startsWith('TP') ? .5 : .04")
    if side_only:
        page=(page.replace('主板双面试排','侧出专板 · 仅 J3')
             .replace('<option>背出</option><option>侧出</option><option>全部焊位</option>','<option>侧出</option>')
             .replace('J3 侧出配 R38、R39，J4 背出配 R40、R41。淡色为该装配不焊。','仅 J3，数据线直连 USB_P / USB_M。')
             .replace('J4 贯穿双面，按电池侧显示。','已移除背出孔阵列及选择电阻。')
             .replace('、R37 默认不装，两个 USB 座严禁同装','、R37 默认不装')
             .replace('C1.2 双面布局','C1.2 侧出专板'))
    elif c12:
        page=page.replace('<p id="boardnote">','<p><a href="https://item.taobao.com/item.htm?id=573090887123">优信 16P 立插鱼叉脚 H10</a> · <a href="Desk-C1.2-ETA/assembly.csv">装配清单</a> · J4 长圆焊盘 · 窄边 0.115 mm 仍需厂审，暂停制板</p><p id="boardnote">')
    (target/html).write_text(page,encoding='utf8')
    with (target/title/'assembly.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['Ref','Part','Package','Rear','Side'])
        for r,i in info.items():
            def state(direction):
                if r.startswith('TP'):return 'PAD'
                if r in ('JP1','R37','C23','C24','C25'):return 'DNP'
                if i['status'].endswith('专用') and not i['status'].startswith(direction):return 'DNP'
                return 'FIT'
            writer.writerow([r,i['part'],i['pkg'],'N/A' if side_only else state('背出'),state('侧出')])

if __name__=='__main__':
    build(Path(sys.argv[1]),'--c11' in sys.argv,'--c12' in sys.argv,'--side12' in sys.argv)
