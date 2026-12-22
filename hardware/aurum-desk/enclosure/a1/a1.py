"""Aurum Desk Rev.A packaging study. Run inside Autodesk Fusion, dimensions in mm."""
import adsk.core as core
import adsk.fusion as fusion
import math
import os

OUTPUT = os.path.dirname(os.path.abspath(__file__))
DEPTH, TILT, WALL = 26.5, 12, 1.6
BOARD_Y = 13.5
PACK = (36, 6, 25)
PREFIX = 'Aurum-Desk-A1'

def run(_context):
    for external in (True, False):
        for length in (31,36):
            make_stack(DEPTH,TILT,(length,6,25),length==31,external)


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
    cut(shell,box(31,36,8.6,14.5,6.3,17.7))
    cut(shell,rod(-18,22,D+1,33.8,1.9))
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
    add('06 C3 MINI carrier',box(17,30.2,R,R+.8,20,32.5 if external else 36.6),'224A46')
    add('07 C3 shield',box(17,30.2,R+.8,R+2.4,20,29.5 if external else 31.2),metal)
    if external:
        add('08 Remote antenna envelope', box(24.3,31.3,D-t-.5,D-t,17,33),gold)
    else:
        add('08 Antenna marker',box(17,30.2,R+.8,R+.84,31.2,36.6),gold)
    x,y,z = PACK
    add('09 KXW 6025xx with PCM',box(-25,x-25,16.9,16.9+y,4,4+z),'889BB0')
    add('10 NTC pad',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('11 Battery socket',box(20,26,R,R+4,7,12),cream)
    add('12 Cell lead exit zone',box(x-25,15,16,22,6,16),gold)
    add('13 Plug access zone',box(15,20,15.5,20,6,13),gold)
    add('14 USB C side',box(24,33.8,B-3.4,B,7.5,16.5),metal)
    add('15 AP5056 SO8-EP zone',box(8,22,B-2.3,B,6,17),'B95439')
    add('16 FP6381A + power inductor',box(-7,6,B-2.3,B,6,17),'4C5663')
    add('17 EPD boost zone',box(-19.5,-8,B-2.3,B,15,27),'475567')
    add('18 FPC 24P',box(-27,-20,B-2.2,B,10.5,29.5),cream)
    add('19 FPC side bend zone',cut(box(-31.7,-29.8,4,B,12,28),box(-36,-28,-10,2.1,0,40,True)),gold)
    add('20 FPC approach zone',box(-29.8,-27,B-1.8,B,12,28),gold)
    for i,x in enumerate((2,11)):
        add(str(21+i)+' Top switch',box(x-2,x+2,R,R+2.4,31.5,35),ink)
        add(str(23+i)+' Key cap',box(x-3,x+3,13.8,18,35.3,40.7),graphite)
    add('25 Pair switch',box(-20,-16,R,R+3.5,32,35),ink)
    add('26 Pair pusher',rod(-18,R+3.8,D-.3,33.8,1.4),graphite)
    add('27 Power slider',box(-11,-1,R,R+5,31,35),metal)
    add('28 Slider actuator',box(-7,-5,18,20,35,40.6),ink)
    for i,x in enumerate((-29.8,29)):
        add(str(29+i)+' M2 access',rod(x,5.5,D-t,4.1,2.1),'996B3B')
    add('31 USB plug clearance',box(34,48,7.5,16,5,19),'84929B')
    add('32 SWPA5040S470MT clearance',box(-19,-13,B-4.2,B,8,14),metal)
    add('33 SS14 and MOS zone',box(9,21,B-2.5,B,18,25),ink)
    add('34 Temperature network zone',box(-6,7,B-1.8,B,18,26),'AA5848')
    add('35 Probe lead reserve',box(-16,-7,R+.4,R+1.7,20,23),gold)
    if external:
        add('36 MHF III plug envelope',box(21.5,25.5,R+.8,20,29.6,32.5),metal)
        add('37 Cable route reserve',box(20,26,20,24,26,34),'51443A')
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
    for a,b in [(8,3),(8,9),(8,7),(8,5),(3,18),(3,32)]:
        aa,bb = list(bodies.values())[a-1],list(bodies.values())[b-1]
        print(aa.name,bb.name,round(app.measureManager.measureMinimumDistance(aa,bb).value*10,3))
    if trial:
        doc.close(False)
        return
    if results.count:
        return
    export = d.exportManager
    path = os.path.join(OUTPUT,PREFIX+('-B' if external else '-A'))
    for opt in (export.createFusionArchiveExportOptions(path+'.f3d'),
                export.createSTEPExportOptions(path+'.step')):
        print('Export',export.execute(opt))
    vp = app.activeViewport
    def view(name,eye,hidden):
        for n,body in bodies.items():
            body.isLightBulbOn = int(n[:2]) not in hidden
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

    view('pcb',(-60,-170,85),[1,2,3,4])

    view('inside',(60,163,85),[2])
