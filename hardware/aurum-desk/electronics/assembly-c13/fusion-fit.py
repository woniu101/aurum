"""Run within Fusion. Inspect imported components against C1.3 enclosure bodies."""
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
    parts=[]
    bounds={}
    matrix=core.Matrix3D.create()
    matrix.setWithArray([1,0,0,0,0,0,-1,1.51,0,1,0,0,0,0,0,1])
    def collect(o,ref):
        for b in o.bRepBodies:
            if b.isSolid:
                temp=mgr.copy(b)
                assert mgr.transform(temp,matrix)
                parts.append((ref,temp))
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
    source=here.parent.parent/'enclosure/c1/fit.py'
    scope=dict(__file__=str(source),variant='youxin' if kind=='Rear' else 'side',opened=opened,revision=runpy.run_path(str(here/'flex.py'))['solve'](connector),parts=parts,out=out)
    s=source.read_text(encoding='utf8')
    s=s.replace('15.3,16.3','15.3,16.4').replace('15.5,16.5,34.775','15.55,16.45,34.775')
    s=s.replace("path = os.path.join(OUTPUT,'Desk-C1.2-ETA' if fork_board else 'Desk-'+title+'-ETA','envelopes.csv')","path = str(out.parent/'Desk-C1.3-ETA'/'envelopes.csv')")
    start=s.index("            # The AABB")
    end=s.index("        elif r=='J1':",start)
    s=s[:start]+"""
            f=revision
            lip=jx-f['mouth']
            width=f['span']/2
            mouthWidth=6.32 if f['name']=='SH' else 6.26
            part=box(lip,lip+(5.32 if f['name']=='SH' else 5.30),B-f['height'],B,jz-width,jz+width)
            cut(part,box(lip-.1,lip+f['ins']+.05,12.46,12.84,jz-mouthWidth,jz+mouthWidth))
            if opened:
                join(part,box(lip+2.1,lip+3.6,B-3.10,B-1.7,jz-width+.5,jz+width-.5))
            turn(part,(0,1,0),-angle-90,(jx,0,jz))
""" +s[end:]
    # Reserve the existing sensing area including tape. The SKU length is not the sensing head size.
    assert "add('10 NTC patch'" in s
    s=s.replace("add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')", """
    add('10 RT1 MF55 10k B3950 25mm - head and tape envelope',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('10 RT1 lead clearance',box(-10.65,-7,16.10,16.85,20.65,22.55),'B78C48')""")
    # Retain the solder clearance up to Y=16.10 in both the STEP and the proxy checks.
    s=s.replace('        add(r,part,color)',"        add('10 RT1 solder clearance' if r=='RT1' else r,part,color)")
    s=s.replace("    if sweep:", """    if not trial and not sweep:
        # Imported STEP assembly at its actual EDA origin. No duplicate proxy switches.
        for n in list(bodies):
            if n!="J1" and n[:2] not in ('01','02','03','04','09','10','12','13','19','23','24','28','29','30','31','32'):
                bodies.pop(n).deleteMe()
        for i,(ref,part) in enumerate(parts):
            if ref=='J1':continue
            rgb='146955' if ref=='Board' else '939A9F' if ref.startswith(('J','U1','SW')) else 'BF9969' if ref.startswith('C') else '363A40'
            spec={'C4':'4u7 25V','C21':'4u7 25V','R3':'6k98 1pct','R4':'220R 1pct'}.get(ref,'')
            add(('EDA '+ref+' '+str(i)+' '+spec).strip(),part,rgb)
    if sweep:""")
    s=s[:s.index('    if results.count or trial:')]+"""
    for a,b in [('J1','03 GDEY0213B74 glass'),('19 FPC continuous','02 Wedge rear'),('J1','19 FPC continuous')]:
        print('Gap mm',a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,5))
    if not trial and not opened:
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
        for isopen in [False,True]:
            scope['opened']=isopen
            print('LOCK OPEN',isopen)
            pose=(.85,0,0,False,False)
            print('POSE',pose,'RESULT',make(kind=='Rear',*pose))


