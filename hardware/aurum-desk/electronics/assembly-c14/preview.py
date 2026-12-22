"""Read each C1.4 archive back into Fusion. Export fitted parts in assembly coordinates."""
from pathlib import Path
import adsk.core as c, adsk.fusion as f
app=c.Application.get()
im=app.importManager
def preview(kind):
    folder=Path(__file__).resolve().parent/kind/'YX'
    doc=im.importToNewDocument(im.createFusionArchiveImportOptions(str(folder/'Desk-fit.f3d')))
    try:
        root=app.activeProduct.rootComponent
        bodies={b.name:b for b in root.bRepBodies}
        m=f.TemporaryBRepManager.get()
        parts=[]
        for key in ('01','02','03','04','19','23','24','28'):
            part=next(b for n,b in bodies.items() if n.startswith(key+' '))
            assert part.isSolid and part.lumps.count==1
            parts.append((part.name,m.copy(part)))
        if kind=='Side':
            j3=[b for n,b in bodies.items() if n.startswith('EDA J3 ')]
            for prefix in ('01 ','02 ','EDA Board'):
                a=next(b for n,b in bodies.items() if n.startswith(prefix))
                print(prefix,round(min(app.measureManager.measureMinimumDistance(a,b).value*10 for b in j3),4))
        import json
        meshdir=folder.parents[2]/'build'/'mesh14'
        meshdir.mkdir(exist_ok=True)
        with (meshdir/(kind+'.jsonl')).open('w') as fp:
            for name,body in bodies.items():
                if name[:2] in ('29','30','31','32','13'):continue
                calc=body.meshManager.createMeshCalculator()
                calc.surfaceTolerance=.001
                mesh=calc.calculate()
                fp.write(json.dumps([name,[round(v*10,5) for v in mesh.nodeCoordinatesAsDouble],list(mesh.nodeIndices)])+'\n')
    finally:doc.close(False)
    doc=app.documents.add(c.DocumentTypes.FusionDesignDocumentType)
    try:
        d=app.activeProduct
        d.designType=f.DesignTypes.DirectDesignType
        for n,b in parts:
            oc=d.rootComponent.occurrences.addNewComponent(c.Matrix3D.create())
            oc.component.name=n
            oc.component.bRepBodies.add(b)
        e=d.exportManager
        assert e.execute(e.createSTEPExportOptions(str(folder/'housing-display-review.step')))
    finally:doc.close(False)

