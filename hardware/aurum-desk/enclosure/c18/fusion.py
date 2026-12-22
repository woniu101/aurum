"""Rebuild C1.8 from the untouched flat C1.7 Fusion archive. Dimensions in mm."""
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
def hexagon(x,y,Y,s):
    def strip(a):return box(x-s/2,x+s/2,y,Y,-1.15,8.85,a)
    b=strip(90)
    for a in (30,150):op(b,strip(a),f.BooleanTypes.IntersectionBooleanType)
    return b
def revise(r):
    old={b.name[:2]:b for b in r.bRepBodies if b.name[:3] in ('01 ','02 ','41 ','42 ','43 ','44 ')}
    def replace(key,b,name):
        assert b.isSolid and b.lumps.count==1,key
        obj=r.bRepBodies.add(b)
        obj.appearance=old[key].appearance
        old[key].deleteMe()
        obj.name=key+' '+name
        print(key,round(obj.volume*1000,3))
    front=m.copy(old['01'])
    rear=m.copy(old['02'])
    for i,(x,sign) in enumerate([(-33.50,1),(36.10,-1)]):
        def lane(a,b,y,Y,z,Z):return box(*sorted([x+sign*a,x+sign*b]),y,Y,z,Z)
        # Fill the old insert pocket. Leave a blind screw relief behind the nut.
        add(front,rod(x,7.74,11.37,1.8))
        add(front,rod(x,6.05,6.78,2.82))
        op(front,rod(x,7.15,11.55,1.28))
        pocket=hexagon(x,7.92,9.87,4.24)
        add(pocket,lane(0,8.95,7.92,9.87,1.73,5.97))
        op(front,pocket)
        # Access for a keeper integral with the rear boss.
        op(front,lane(2.38,4.75,9.65,11.60,2.35,5.35))
        add(rear,lane(2.72,4.16,8.40,11.95,3.0,4.7))
        op(rear,rod(x,15.95,17.05,2.30))
        nut=op(hexagon(x,8.27,9.87,4),rod(x,8,10,1.03))
        replace(str(41+i),nut,'M2 DIN934 AF4')
        screw=m.copy(old[str(43+i)])
        mat=c.Matrix3D.create()
        mat.translation=c.Vector3D.create(0,-.1,0)
        assert m.transform(screw,mat)
        replace(str(43+i),screw,'M2x8 envelope')
    replace('01',front,'Front bezel')
    replace('02',rear,'Wedge rear')

def build(kind):
    assert kind in ('Rear','Side')
    folder=here/kind/'YX'
    folder.mkdir(parents=True,exist_ok=True)
    im=app.importManager
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(here.parent/'c17'/kind/'YX/Desk-fit.f3d')))
    doc.name='Aurum Desk C1.8 - '+kind+' 免胶装配'
    d=f.Design.cast(app.activeProduct)
    r=d.rootComponent
    assert not doc.isSaved and r.occurrences.count==0
    revise(r)

def export_mesh(kind):
    d=f.Design.cast(app.activeProduct)
    assert app.activeDocument.name=='Aurum Desk C1.8 - '+kind+' 免胶装配'
    meshdir=here.parents[1]/'electronics/build/mesh18-hex'
    meshdir.mkdir(exist_ok=True)
    with (meshdir/(kind+'.jsonl')).open('w',encoding='utf8') as fp:
        for b in d.rootComponent.bRepBodies:
            if b.name[:2] in ('13','29','30','31','32'):continue
            calc=b.meshManager.createMeshCalculator()
            calc.surfaceTolerance=.0004 if b.name[:2] in ('01','02','41','42','43','44') else .001
            mesh=calc.calculate()
            fp.write(json.dumps([b.name,[round(v*10,5) for v in mesh.nodeCoordinatesAsDouble],list(mesh.nodeIndices)])+'\n')

def finish(kind):
    doc=next(doc for doc in app.documents if doc.name=='Aurum Desk C1.8 - '+kind+' 免胶装配')
    doc.activate()
    d=f.Design.cast(app.activeProduct)
    r=d.rootComponent
    v=app.activeViewport
    folder=here/kind/'YX'
    labels=['01 前框','02 楔形后壳 · J4 背出' if kind=='Rear' else '02 楔形后壳 · J3 侧出','03 墨水屏 · GDEY0213B74','04 排线 · 24P','05 主板 · C1.4 与器件','06 电池 · 602535','07 NTC · 薄膜测温头及引线预留','08 电池线束包络','09 模式键帽','10 刷新键帽','11 电源拨帽','12 左六角螺母 · M2 对边4','13 右六角螺母 · M2 对边4','14 左螺丝 · M2×8','15 右螺丝 · M2×8','16 装配空间参考 · 非零件']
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
    doc=next(doc for doc in app.documents if doc.name=='Aurum Desk C1.8 - '+kind+' 免胶装配')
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

def coupon():
    doc=app.activeDocument
    assert doc.name=='Aurum Desk C1.8 - Rear 免胶装配'
    d=f.Design.cast(app.activeProduct)
    g={int(o.component.name[:2]):o for o in d.rootComponent.occurrences}
    folder=here/'optional-corner'
    folder.mkdir(exist_ok=True)
    for i in (1,2):
        a=m.copy(g[i].component.bRepBodies.item(0))
        op(a,box(-38,-23,0,26,-1,9),f.BooleanTypes.IntersectionBooleanType)
        print(i,a.isSolid,a.lumps.count)
        assert a.isSolid and a.lumps.count==1
        calc=a.meshManager.createMeshCalculator()
        calc.surfaceTolerance=.0004
        mesh=calc.calculate()
        path=here.parents[1]/'electronics/build/mesh18-hex'/f'corner{i}.json'
        path.write_text(json.dumps([[round(v*10,5) for v in mesh.nodeCoordinatesAsDouble],list(mesh.nodeIndices)]))
