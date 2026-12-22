"""Rebuild C1.9 from the untouched flat C1.7 Fusion archive. Dimensions in mm."""
from pathlib import Path
import adsk.core as c, adsk.fusion as f
import adsk,math,json
here=Path(__file__).resolve().parent
app=c.Application.get()
m=f.TemporaryBRepManager.get()
def pt(*v):return c.Point3D.create(*(a/10 for a in v))
def box(x,X,y,Y,z,Z,angle=0):
    a=math.radians(angle)
    axis=c.Vector3D.create(math.cos(a),0,math.sin(a))
    return m.createBox(c.OrientedBoundingBox3D.create(pt((X+x)/2,(Y+y)/2,(Z+z)/2),axis,c.Vector3D.create(0,1,0),(X-x)/10,(Y-y)/10,(Z-z)/10))
def rod(x,y,Y,r):
    return m.createCylinderOrCone(pt(x,y,3.85),r/10,pt(x,Y,3.85),r/10)
def op(body,tool,how=f.BooleanTypes.DifferenceBooleanType):
    assert m.booleanOperation(body,tool,how)
    return body
def add(body,tool):return op(body,tool,f.BooleanTypes.UnionBooleanType)
def controls(r):
    bodies={b.name:b for b in r.bRepBodies}
    def put(name,shape,source):
        assert shape.lumps.count==1 and shape.isSolid,name
        dest=r.bRepBodies.add(shape)
        dest.appearance=bodies[source].appearance
        dest.name=name
        return dest
    for i,x in enumerate((2.,11.)):
        name=f'{23+i} Key cap'
        cap=m.copy(bodies[name])
        # Leave both PCB stops intact. The board slides in along +Y.
        add(cap,box(x-2.65,x+2.65,15.42,18.10,35.20,36.60))
        op(cap,box(x-1.4,x+1.4,15.20,16.90,34.95,35.80))
        # 0.20 mm lead-in on both sides of the open mouth.
        for sign in (-1,1):
            u=x+sign*1.4
            a=math.sqrt(2)*.20
            tool=c.OrientedBoundingBox3D.create(pt(u,15.42,35.46),c.Vector3D.create(1,1,0),c.Vector3D.create(-1,1,0),a/10,a/10,.068)
            op(cap,m.createBox(tool))
        obj=put(name,cap,name)
        bodies[name].deleteMe()
        obj.name=name
    label='28 Captive slider'
    slider=m.copy(bodies[label])
    for x,X in [(-11.50,-11.20),(-9.10,-8.80)]:
        add(slider,box(x,X,15.42,17.15,34.75,36.60))
    obj=put(label,slider,label)
    bodies[label].deleteMe()
    obj.name=label
    # Mechanical allowances only; short insulated leads follow a smooth S-shaped transition.
    head=next(k for k in bodies if k.startswith('10 RT1 MF55'))
    lead='10 RT1 lead clearance'
    joint='10 RT1 solder clearance'
    put('10 RT1 MF55 10k sensor envelope',box(-11.4,-6.4,16.20,16.75,5.90,17.70),head)
    put('10 RT1 insulating adhesive',box(-11.4,-6.4,16.75,16.90,5.90,17.70),lead)
    for i,x in enumerate((-9.9,-7.9)):
        put(f'10 RT1 joint {i+1}',box(x-.58,x+.58,15.10,15.90,20.94,22.26),joint)
        # Centreline starts at solder fillet and ends at film. OD 0.50.
        pts=[pt(x,15.625,21.04)]+[pt(x,15.625+.85*(3*t*t-2*t**3),20.94-3.24*t) for t in [j/8 for j in range(9)]]+[pt(x,16.475,17.60)]
        wire=None
        for j,(a,b) in enumerate(zip(pts,pts[1:])):
            segment=m.createCylinderOrCone(a,.025,b,.025)
            if j==0:wire=segment
            else:
                add(wire,m.createSphere(a,.025))
                add(wire,segment)
        # Trim tilted terminal faces flush to avoid penetrating the fillet or film.
        op(wire,box(x-.4,x+.4,15.2,16.8,17.70,20.94),f.BooleanTypes.IntersectionBooleanType)
        put(f'10 RT1 insulated lead {i+1}',wire,lead)
    for k in (head,joint,lead):bodies[k].deleteMe()

def build(kind):
    assert kind in ('Rear','Side')
    folder=here/kind/'YX'
    folder.mkdir(parents=True,exist_ok=True)
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(here.parent/'c17'/kind/'YX/Desk-fit.f3d')))
    doc.name='Aurum Desk C1.9 - '+kind+' 免胶装配'
    d=f.Design.cast(app.activeProduct)
    r=d.rootComponent
    assert not doc.isSaved and r.occurrences.count==0
    import runpy
    runpy.run_path(str(here.parent/'c18/fusion.py'))['revise'](r)
    controls(r)

def export_mesh(kind):
    d=f.Design.cast(app.activeProduct)
    assert app.activeDocument.name=='Aurum Desk C1.9 - '+kind+' 免胶装配'
    meshdir=here.parents[1]/'electronics/build/mesh19'
    meshdir.mkdir(exist_ok=True)
    with (meshdir/(kind+'.jsonl')).open('w',encoding='utf8') as fp:
        for b in d.rootComponent.bRepBodies:
            if b.name[:2] in ('13','29','30','31','32'):continue
            calc=b.meshManager.createMeshCalculator()
            calc.surfaceTolerance=.0004 if b.name[:2] in ('01','02','10','23','24','28','41','42','43','44') else .001
            mesh=calc.calculate()
            fp.write(json.dumps([b.name,[round(v*10,5) for v in mesh.nodeCoordinatesAsDouble],list(mesh.nodeIndices)])+'\n')

def finish(kind):
    doc=next(doc for doc in app.documents if doc.name=='Aurum Desk C1.9 - '+kind+' 免胶装配')
    doc.activate()
    d=f.Design.cast(app.activeProduct)
    r=d.rootComponent
    v=app.activeViewport
    folder=here/kind/'YX'
    labels=['01 前框','02 楔形后壳 · J4 背出' if kind=='Rear' else '02 楔形后壳 · J3 侧出','03 墨水屏 · GDEY0213B74','04 排线 · 24P','05 主板 · C1.4 与器件','06 电池 · 602535','07 NTC · 薄膜、胶层、双引线与焊点','08 电池线束包络','09 模式键帽','10 刷新键帽','11 电源拨帽','12 左六角螺母 · M2 对边4','13 右六角螺母 · M2 对边4','14 左螺丝 · M2×8','15 右螺丝 · M2×8','16 装配空间参考 · 非零件']
    groups={int(o.component.name[:2]):o for o in r.occurrences}
    for i,label in enumerate(labels,1):
        if i not in groups:
            o=r.occurrences.addNewComponent(adsk.core.Matrix3D.create())
            o.component.name=label
            groups[i]=o
    keys={'01':1,'02':2,'03':3,'04':3,'19':4,'09':6,'10':7,'12':8,'23':9,'24':10,'28':11,'41':12,'42':13,'43':14,'44':15,'13':16,'29':16,'30':16,'31':16,'32':16}
    for b in list(r.bRepBodies):
        i=keys.get(b.name.split()[0],5)
        new=b.moveToComponent(groups[i])
        new.isLightBulbOn=True
    groups[16].isLightBulbOn=False
    v.refresh()
    def look(target,eye,width,height):
        cam=v.camera
        cam.cameraType=adsk.core.CameraTypes.OrthographicCameraType
        cam.isSmoothTransition=False
        cam.isFitView=False
        cam.target=adsk.core.Point3D.create(*(x/10 for x in target))
        cam.eye=adsk.core.Point3D.create(*(x/10 for x in eye))
        cam.upVector=adsk.core.Vector3D.create(0,0,1)
        cam.setExtents(width/10,height/10)
        v.camera=cam
        v.refresh()
        print(v.camera.getExtents())

    assert r.bRepBodies.count==0 and len(groups)==16
    look((2.6,12.5,20),(72,-165,83),101,64)
    em=d.exportManager
    assert em.execute(em.createFusionArchiveExportOptions(str(folder/'Desk-fit.f3d'),r))
    assert em.execute(em.createSTEPExportOptions(str(folder/'Desk-fit.step'),r))
    print(kind,[(i,o.component.bRepBodies.count) for i,o in groups.items()])

def contacts(kind):
    doc=next(doc for doc in app.documents if doc.name=='Aurum Desk C1.9 - '+kind+' 免胶装配')
    doc.activate()
    d=f.Design.cast(app.activeProduct)
    g={int(o.component.name[:2]):o for o in d.rootComponent.occurrences}
    pairs=[(2,9),(2,10),(2,11),(1,2),(1,12),(1,13),(2,14),(2,15),(12,14),(13,15),(2,12),(2,13)]
    lines=[]
    for i,j in pairs:
        a,b=[m.copy(g[t].component.bRepBodies.item(0)) for t in (i,j)]
        assert m.booleanOperation(a,b,f.BooleanTypes.IntersectionBooleanType)
        value=a.volume*1000 if a.lumps.count else 0
        lines.append(f'{i:02d} / {j:02d}   {value:.8f} mm3')
    (here/kind/'YX'/'contacts.txt').write_text('\n'.join(lines)+'\n',encoding='utf8')
    print(kind,lines)

def verify_rt1(kind):
    doc=next(doc for doc in app.documents if doc.name=='Aurum Desk C1.9 - '+kind+' 免胶装配')
    doc.activate()
    d=f.Design.cast(app.activeProduct)
    g={int(o.component.name[:2]):o for o in d.rootComponent.occurrences}
    parts=list(g[7].component.bRepBodies)
    other=[g[6].component.bRepBodies.item(0),next(b for b in g[5].component.bRepBodies if b.name.startswith('EDA Board'))]
    report=[]
    for i,part in enumerate(parts):
        for obj in parts[i+1:]+other:
            a,b=m.copy(part),m.copy(obj)
            assert m.booleanOperation(a,b,f.BooleanTypes.IntersectionBooleanType)
            value=a.volume*1000 if a.lumps.count else 0
            report.append(f'{part.name} / {obj.name}   {value:.8f} mm3')
            assert value<1e-7,report[-1]
    (here/kind/'YX'/'rt1-contacts.txt').write_text('\n'.join(report)+'\n',encoding='utf8')
    print(kind,len(report))
