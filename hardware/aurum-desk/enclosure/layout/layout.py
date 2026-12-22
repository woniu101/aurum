"""A1 ETA layout envelope check in a fresh Fusion document, dimensions in mm."""
import adsk.core as core
import adsk.fusion as fusion
import math
import os

OUTPUT = os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','electronics'))
DEPTH, TILT, WALL = 26.5, 12, 1.6
BOARD_Y = 13.5
PACK = (36, 6, 25)
PREFIX = 'Aurum-Desk-A1'

def run(_context):
    make_stack(DEPTH,TILT,PACK,False,False)

def make_stack(DEPTH, TILT, PACK, trial=True, external=False):
    print('External',external)
    app = core.Application.get()
    print('Depth, tilt, pack', DEPTH, TILT, PACK)
    doc = app.documents.add(core.DocumentTypes.FusionDesignDocumentType)
    d = fusion.Design.cast(app.activeProduct)
    d.designType = fusion.DesignTypes.DirectDesignType
    root = d.rootComponent
    mgr = fusion.TemporaryBRepManager.get()
    P = lambda x,y,z: core.Point3D.create(x/10,y/10,z/10)
    V = core.Vector3D.create
    c,s = math.cos(math.radians(TILT)), math.sin(math.radians(TILT))
    def box(x,X,y,Y,z,Z,tilt=False):
        a,b,h = (x+X)/2,(y+Y)/2,(z+Z)/2
        center = P(a,b*c+h*s,h*c-b*s) if tilt else P(a,b,h)
        v = V(0,c,-s) if tilt else V(0,1,0)
        return mgr.createBox(core.OrientedBoundingBox3D.create(
            center,V(1,0,0),v,(X-x)/10,(Y-y)/10,(Z-z)/10))
    def cut(part,tool):
        if not mgr.booleanOperation(part,tool,fusion.BooleanTypes.DifferenceBooleanType):
            raise RuntimeError("Boolean cut failed")
        return part
    def rod(x,y,Y,z,r):
        return mgr.createCylinderOrCone(P(x,y,z),r/10,P(x,Y,z),r/10)
    bodies, colors = {}, {}
    library = app.materialLibraries.item(0)
    base = library.appearances.itemByName('ABS(白色)') or library.appearances.itemByName('ABS (White)')
    def add(name,part,rgb):
        body = root.bRepBodies.add(part)
        body.name = name
        if rgb not in colors:
            ap = d.appearances.addByCopy(base,'Aurum '+rgb)
            col = core.Color.create(*bytes.fromhex(rgb),255)
            ap.appearanceProperties.itemById('opaque_albedo').value = col
            colors[rgb] = ap
        body.appearance = colors[rgb]
        bodies[name] = body
        return body
    graphite,ink,metal,pcb,cream,gold = '373A3D','25292B','AFB8C1','13685E','E8E6DC','EEA134'
    D,t,B = DEPTH,WALL,BOARD_Y
    # Intersect the enclosure volume with a tilted front plane.
    frame = cut(box(-34,34,0,D,0,40),box(-40,40,-45,0,-10,60,True))
    cut(frame,box(-40,40,t,50,-10,60,True))
    cut(frame,box(-22.525,26.975,-2,4,8.3,33,True))
    add('01 Front bezel',frame,graphite)
    shell = cut(box(-34,34,0,D,0,40),box(-40,40,-45,t,-10,60,True))
    cut(shell,box(-34+t,34-t,-1,D-t,t,40-t))
    cut(shell,box(31,36,7.1,16.4,4.6,19.4))
    cut(shell,rod(-18,22,D+1,33.3,1.9))
    cut(shell,box(-10,-2,17,23,38,42))
    for x in (2,11):
        cut(shell,box(x-3.4,x+3.4,13.4,18.4,38,42))
    for x in (-29.8,29):
        cut(shell,rod(x,22,D+1,4.1,1.2))
    add('02 Wedge rear',shell,graphite)
    add('03 GDEY0213B74 glass',box(-29.6,29.6,2,3,6.05,35.25,True),ink)
    add('04 Active image proxy',box(-22.05,26.50,1.96,2,8.7977,32.5023,True),cream)
    # Components on the rear face. Antenna extends above the PCB notch.
    board = box(-27,31,B,B+1.6,4,35)
    if not external: cut(board,box(16,32,B-1,B+3,31,37))
    cut(board,box(26,32,B-1,B+3,2,6.7))
    add('05 Main PCB 58 x 31',board,pcb)
    R = B+1.6
    # ETA and FP share the same body envelopes except ETA's extra 0603 C26.
    import csv
    path = os.path.join(OUTPUT,'Desk-Layout-ETA','envelopes.csv')
    with open(path,encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        r = row['Ref']
        x,z,X,Z,h = [float(row[n]) for n in ('xMin','zMin','xMax','zMax','height')]
        if r == 'U1':
            add('U1 base',box(x,X,R,R+.8,z,Z),'224A46')
            add('U1 shield',box(x,X,R+.8,R+h,z,31),metal)
            add('Antenna',box(x,X,R+.8,R+.84,31,Z),gold)
            continue
        lo,hi = (B-h,B) if row['Side']=='F' else (R,R+h)
        color = {'R':'484F55','C':'C19969','J':'DFE4DF','D':'3A3D40','Q':'24292C',
                 'L':'68747A','S':'9AA1A5','F':'9CAA6B','U':'272A2C'}.get(r[0],gold)
        if r=='J3':color=metal
        add(r,box(x,X,lo,hi,z,Z),color)
    add('09 KXW 602535',box(-25,11,16.9,22.9,4,29),'889BB0')
    add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('12 Leads',box(11,14.5,16,22,6,16),gold)
    add('13 Plug access',box(14.5,16.8,15.5,20,7.2,13.8),gold)
    add('19 FPC bend',cut(box(-31.7,-29.8,4,B,12,28),box(-36,-28,-10,2.1,0,40,True)),gold)
    add('20 FPC lead',box(-29.8,-27.45,B-1.8,B,12,28),gold)
    for i,x in enumerate((2,11)):
        add(str(23+i)+' Key cap',box(x-3,x+3,13.8,18,35.1,40.7),graphite)
    add('26 Pair pusher',rod(-18,R+2.45,D-.3,33.3,1.4),graphite)
    add('28 Slider actuator',box(-7,-5,18,20,34.62,40.6),ink)
    for i,x in enumerate((-29.8,29)):
        add(str(29+i)+' M2 access',rod(x,5.5,D-t,4.1,2.1),'996B3B')
    add('31 USB plug clearance',box(32.45,48,7.5,16,5,19),'84929B')
    print('Bodies',len(bodies))
    items = core.ObjectCollection.create()
    for body in bodies.values():
        items.add(body)
    chk = d.createInterferenceInput(items)
    chk.areCoincidentFacesIncluded = False
    results = d.analyzeInterference(chk)
    print('Interferences', results.count)
    for result in results:
        print(result.entityOne.name,result.entityTwo.name,round(result.interferenceBody.volume*1000,3))
    for a,b in [('Antenna','03 GDEY0213B74 glass'),('Antenna','09 KXW 602535'),('J1','03 GDEY0213B74 glass'),('L1','03 GDEY0213B74 glass'),('J3','31 USB plug clearance'),('RT1','09 KXW 602535'),('SW3','26 Pair pusher')]:
        print(a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,3))
    if trial:
        doc.close(False)
        return
    if results.count:
        return
    export = d.exportManager
    path = os.path.join(os.path.dirname(__file__),'Desk-Layout-ETA-stack')
    for opt in (export.createFusionArchiveExportOptions(path+'.f3d'),
                export.createSTEPExportOptions(path+'.step')):
        print('Export',export.execute(opt))
    vp = app.activeViewport
    def view(name,eye,hidden):
        for n,body in bodies.items():
            body.isLightBulbOn = n[:2] not in hidden
        bodies['31 USB plug clearance'].isLightBulbOn = False
        cam = vp.camera
        cam.isSmoothTransition = False
        cam.cameraType = core.CameraTypes.OrthographicCameraType
        cam.target = P(0,13,20)
        cam.eye = P(*eye)
        cam.upVector = V(0,0,1)
        cam.isFitView = True
        vp.camera = cam
        vp.refresh()
        print(name,vp.saveAsImageFile(path+'-'+name+'.png',1400,900))

    view('pcb',(-60,-170,85),['01','02','03','04','20'])

    view('inside',(60,163,85),['02','09','10','12','13'])

    doc.close(False)
