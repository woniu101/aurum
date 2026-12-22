"""Run within Fusion. Inspect imported components against C1.4 enclosure bodies."""
from pathlib import Path
import runpy,contextlib,json
import adsk.core as core
import adsk.fusion as fusion

here=Path(__file__).resolve().parent
def check(kind, connector, opened=False):
    out=here/kind/connector
    out.mkdir(exist_ok=True,parents=True)
    app=core.Application.get()
    im=app.importManager
    doc=im.importToNewDocument(im.createSTEPImportOptions(str(out.parent/'board.step')))
    root=fusion.Design.cast(app.activeProduct).rootComponent
    mgr=fusion.TemporaryBRepManager.get()
    parts=[];sheets=[]
    bounds={}
    matrix=core.Matrix3D.create()
    matrix.setWithArray([1,0,0,0,0,0,-1,1.51,0,1,0,0,0,0,0,1])
    def collect(o,ref):
        for b in o.bRepBodies:
            if b.isSolid or ref=='J3':
                temp=mgr.copy(b)
                assert mgr.transform(temp,matrix)
                if b.isSolid:parts.append((ref,temp))
                else:sheets.append(temp)
        for sub in o.childOccurrences:collect(sub,ref)
    for o in root.occurrences:
        name=o.name.split('~')[0]
        if 'Silkscreen' in name:continue
        b=o.boundingBox
        bounds[name]=[round(x*10,4) for x in b.minPoint.asArray()+b.maxPoint.asArray()]
        collect(o,name)
    (out/'dimensions.json').write_text(json.dumps(bounds,indent=1))
    assert len(bounds)==86
    doc.close(False)
    if kind=='Side':
        j3=next(b for r,b in parts if r=='J3')
        print('J3 pin ends',sorted(set(tuple(round(v*10,3) for v in p.geometry.asArray()) for p in j3.vertices if p.geometry.y>1.355))[:12])
    source=here.parent.parent/'enclosure/c1/fit.py'
    scope=dict(__file__=str(source),variant='youxin' if kind=='Rear' else 'side',opened=opened,revision=runpy.run_path(str(here.parent/'assembly-c13/flex.py'))['solve'](connector),parts=parts,sheets=sheets,out=out)
    s=source.read_text(encoding='utf8')
    s=s.replace('15.3,16.3','15.3,16.4').replace('15.5,16.5,34.775','15.55,16.45,34.775')
    s=s.replace("path = os.path.join(OUTPUT,'Desk-C1.2-ETA' if fork_board else 'Desk-'+title+'-ETA','envelopes.csv')","path = str(out.parent/'Desk-C1.4-ETA'/'envelopes.csv')")
    start=s.index("            # The AABB")
    end=s.index("        elif r=='J1':",start)
    s=s[:start]+"""
            f=revision
            lip=jx-f['mouth']
            width=f['span']/2
            mouthWidth=6.32 if f['name']=='SH' else 6.26
            part=box(lip,lip+(5.32 if f['name']=='SH' else 5.30),B-f['height'],B-.16,jz-width,jz+width)
            cut(part,box(lip-.1,lip+f['ins']+.05,12.46,12.84,jz-mouthWidth,jz+mouthWidth))
            if opened:
                join(part,box(lip+2.1,lip+3.6,B-3.10,B-1.7,jz-width+.5,jz+width-.5))
            turn(part,(0,1,0),-angle-90,(jx,0,jz))
""" +s[end:]
    # Secondary stops over the 1.6 mm PCB edge. Key stem and hat move separately.
    s=s.replace('drop=press+.15 if press else 0','drop=press+.20 if press else 0')
    s=s.replace('36.125-drop','35.70-drop').replace('14.9,17.1,35.70','14.95,17.05,35.70')
    s=s.replace('        if i:cut(key',"""        for dx in (-2.25,2.25):
            join(key,box(x+dx-.68,x+dx+.68,13.62,14.96,35.60-drop,37.1-drop))
        if i:cut(key""")
    s=s.replace('x-3.6,x+3.6,13.5,18.5,37,42,1.65','x-3.35,x+3.35,13.75,18.25,37,42,1.4')
    s=s.replace('-16,-6,13.3,18.3,37,42,1.65','-15.7,-6.3,13.55,18.05,37,42,1.4')
    s=s.replace('sign*1.18','sign*1.0').replace('14.45,17.15,35.28','15.42,17.15,34.75')
    s=s.replace("    add('28 Captive slider'", """        join(slider,box(x+sign*2-.65,x+sign*2+.65,13.62,14.96,35.32,36.92))
    add('28 Captive slider'""")
    s=s.replace('        add(r,part,color)',"""        if r in ('SW1','SW2','SW4'):
            continue
        add(r,part,color)""")
    s=s.replace('15.55,16.45,34.775,35.975-press','15.55,16.45,34.2,35.5-press')
    s=s.replace('15.3,16.4,34.65,36.10','15.3,16.4,34.30,35.80')
    # Reserve the existing sensing area including tape. The SKU length is not the sensing head size.
    assert "add('10 NTC patch'" in s
    s=s.replace("add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')", """
    add('10 RT1 MF55 10k B3950 25mm - head and tape envelope',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('10 RT1 lead clearance',box(-10.65,-7,16.10,16.85,20.65,22.55),'B78C48')""")
    # Retain the solder clearance up to Y=16.10 in both the STEP and the proxy checks.
    s=s.replace('        add(r,part,color)',"        add('10 RT1 solder clearance' if r=='RT1' else r,part,color)")
    s=s.replace("    if sweep:", """    if not trial and not sweep:
        # Vendor-based swept parts
        for n in list(bodies):
            if n not in ('Stem0','Stem1','Slider lever','J1') and n[:2] not in ('01','02','03','04','09','10','12','13','19','23','24','28','29','30','31','32'):
                bodies.pop(n).deleteMe()
        # HW05200 lower-contact variant. Leads are simplified to the solder tails.
        def tail(label, u, v, w, l):
            tab=box(jx+v-l/2,jx+v+l/2,B-.16,B-.001,jz-u-w/2,jz-u+w/2)
            turn(tab,(0,1,0),-angle-90,(jx,0,jz))
            add('J1 '+label,tab,'EEA134' if label=='01' else metal)
        for i in range(24):tail('%02d'%(i+1),-5.75+i*.5,1.515,.20,1.05)
        for k in (-1,1):tail('anchor '+str(k),k*7.275,-1.82,1.3,1.9)
        for i,x in enumerate((2,11)):
            sw=box(x-2.325,x+2.325,15.26,16.9,32.0,34.2)
            for dx in (-.85,.85):join(sw,rod(x+dx,14.70,15.36,33.4,.25))
            for k in (-1,1):
                a=x+k*1.70
                add('SW%d signal %d'%(i+1,k),box(a-.225,a+.225,15.101,15.26,31.90,32.70),metal)
                a=x+k*2.21
                add('SW%d tab %d'%(i+1,k),box(a-.18,a+.18,15.101,15.26,33.58,34.18),metal)
            add('SW'+str(i+1)+' YX 67089',sw,'393C41')
        sw=box(-14.3,-7.7,15.30,16.6,31.60,34.30)
        for dx in (-1.5,1.5):join(sw,rod(-11+dx,14.60,15.4,32.95,.35))
        add('SW4 MSK12C02',sw,'393C41')
        for i,a in enumerate((-13.25,-10.25,-8.75)):
            add('SW4 terminal '+str(i+1),box(a-.2,a+.2,15.101,15.30,30.60,31.80),metal)
        for a in (-14.55,-7.45):
            for z in (31.85,34.05):
                add('SW4 tab %.2f %.2f'%(a,z),box(a-.30,a+.30,15.101,15.30,z-.2,z+.2),metal)
        for i,(ref,part) in enumerate(parts):
            if ref in ('J1','SW1','SW2','SW4'):continue
            rgb='146955' if ref=='Board' else '939A9F' if ref.startswith(('J','U1','SW')) else 'BF9969' if ref.startswith('C') else '363A40'
            spec={'C4':'4u7 25V','C21':'10u 25V','R3':'6k98 1pct','R4':'220R 1pct'}.get(ref,'')
            add(('EDA '+ref+' '+str(i)+' '+spec).strip(),part,rgb)
    if sweep:""")
    s=s[:s.index('    if results.count or trial:')]+"""
    for a,b in [('J1','03 GDEY0213B74 glass'),('19 FPC continuous','02 Wedge rear'),('J1','19 FPC continuous')]:
        print('Gap mm',a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,5))
    for i in (0,1):
        for n in ('Stem'+str(i),'02 Wedge rear'):
            print('Key',i,n,round(app.measureManager.measureMinimumDistance(bodies[str(23+i)+' Key cap'],bodies[n]).value*10,4))
    for n in ('Slider lever','SW4 MSK12C02','SW1 YX 67089','SW2 YX 67089'):
        print('Switch',n,round(app.measureManager.measureMinimumDistance(bodies['28 Captive slider'],bodies[n]).value*10,4))
    if not trial and not opened:
        if sheets:
            assert len(sheets)==9
            for i,sheet in enumerate(sheets):
                add('EDA J3 surface '+str(i),sheet,'BFC2C7')
            shell=max(sheets,key=lambda obj:obj.area)
            idx=next(i for i,o in enumerate(sheets) if o==shell)
            for name in ('01 Front bezel','02 Wedge rear'):
                print('J3 metal clearance',name,round(app.measureManager.measureMinimumDistance(bodies[name],bodies['EDA J3 surface '+str(idx)]).value*10,4))
        bodies['J1'].name='J1 '+revision['name']+' envelope'
        for name,b in bodies.items():
            if name[:2] in ('29','30','31','32'):b.isLightBulbOn=False
        export=d.exportManager
        assert export.execute(export.createFusionArchiveExportOptions(str(out/'Desk-fit.f3d')))
    doc.close(False)
    return results.count
"""
    exec(compile(s,str(source),'exec'),scope)
    with (out/('open.log' if opened else 'fit.log')).open('w',encoding='utf8') as log,contextlib.redirect_stdout(log):
        print('Imported',len(bounds)-1,'parts and board',len(parts),'solids')
        make=scope['make_stack']
        for slide,play,press,isopen in [(.85,0,0,False),(-.85,-.35,.25,True),(.85,.35,.25,True),(0,0,.15,True)]:
            scope['opened']=isopen
            print('LOCK OPEN',isopen)
            pose=(slide,play,press,False,False)
            print('POSE',pose,'RESULT',make(kind=='Rear',*pose))


