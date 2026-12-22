"""A1 controls and tail study check in a fresh Fusion document, dimensions in mm."""
import adsk.core as core
import adsk.fusion as fusion
import math
import os

OUTPUT = os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','electronics'))
DEPTH, TILT, WALL = 26.5, 12, 1.6
BOARD_Y = 13.5
PACK = (36, 6, 25)


def run(_context):
    if make_stack(.8,0,0,False,True): return
    for slide,play,press,trial in [(-.8,-.23,.25,True),(0,0,.15,True),(.8,.23,0,False)]:
        if make_stack(slide,play,press,trial): break

def make_stack(slide,play,press,trial,sweep=False):
    external=False
    drop=press+.15 if press else 0
    print('State',slide,play,press)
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
    def join(part,tool):
        if not mgr.booleanOperation(part,tool,fusion.BooleanTypes.UnionBooleanType):
            raise RuntimeError("Union failed")
        return part
    def zrod(x,y,z,Z,r):
        return mgr.createCylinderOrCone(P(x,y,z),r/10,P(x,y,Z),r/10)
    def softbox(x,X,y,Y,z,Z,r,axis='Z'):
        # round four edges along the extrusion axis
        if axis=='X':
            b=box(x,X,y+r,Y-r,z,Z)
            join(b,box(x,X,y,Y,z+r,Z-r))
            for yy in (y+r,Y-r):
                for zz in (z+r,Z-r):
                    join(b,mgr.createCylinderOrCone(P(x,yy,zz),r/10,P(X,yy,zz),r/10))
        elif axis=='Y':
            b=box(x+r,X-r,y,Y,z,Z)
            join(b,box(x,X,y,Y,z+r,Z-r))
            for xx in (x+r,X-r):
                for zz in (z+r,Z-r):join(b,rod(xx,y,Y,zz,r))
        else:
            b=box(x+r,X-r,y,Y,z,Z)
            join(b,box(x,X,y+r,Y-r,z,Z))
            for xx in (x+r,X-r):
                for yy in (y+r,Y-r):join(b,zrod(xx,yy,z,Z,r))
        return b
    def shell_edges(b):
        for i in (-1,1):
            for j in (-1,1):
                xx,zz=31*i,20+17*j
                b1=box(*sorted((xx,35*i)),-5,30,*sorted((zz,20+21*j)))
                cut(b1,rod(xx,-6,31,zz,3))
                cut(b,b1)
        return b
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
    # R3 at the four corners of the front projection. Trial C wedge, graphite.
    frame = cut(box(-34,34,0,D,0,40),box(-40,40,-45,0,-10,60,True))
    cut(frame,box(-40,40,t,50,-10,60,True))
    window=softbox(-22.525,26.975,-2,4,8.3,33,1.5,'Y')
    rotate=core.Matrix3D.create()
    rotate.setToRotation(-math.radians(TILT),V(1,0,0),P(0,0,0))
    mgr.transform(window,rotate)
    cut(frame,window)
    shell_edges(frame)
    # Recess A into the lower front rail.
    for x,deg in [(-.82,23),(.82,-23)]:
        leg=box(x-.34,x+.34,-.15,.40,2.0,6.2)
        ang=core.Matrix3D.create()
        ang.setToRotation(math.radians(deg),V(0,1,0),P(x,0,4.1))
        mgr.transform(leg,ang)
        mgr.transform(leg,rotate)
        cut(frame,leg)
    cut(frame,box(-.95,.95,-.15,.4,3.3,3.92,True))
    add('01 Front bezel',frame,graphite)
    shell = cut(box(-34,34,0,D,0,40),box(-40,40,-45,t,-10,60,True))
    shell_edges(shell)
    cut(shell,softbox(-34+t,34-t,-1,D-t,t,40-t,1.4,'Y'))
    # Local wall relief for the left cable. Full-size plug body can enter the side.
    cut(shell,box(-32.95,-32,4,14.1,12,27))
    cut(shell,softbox(31,36,6.9,15.9,4.75,19.25,3.15,'X'))
    # Recessed pairing access. No free-floating plunger.
    join(shell,rod(-18,17.75,25.6,33.3,2.0))
    cut(shell,rod(-18,17,D+1,33.3,.95))
    cut(shell,softbox(-10.3,-1.7,13.9,17.7,38,42,1.2))
    for x in (2,11):
        cut(shell,softbox(x-3.1,x+3.1,14.1,17.9,38,42,1.2))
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
        part=box(x,X,lo,hi,z,Z)
        if r=='J1':
            cut(part,box(-26,-23.50,12.46,12.84,13.08,25.72))
            if trial:join(part,box(-23.5,-22,10.40,11.6,z+.5,Z-.5))
        if r=='J3':
            part=softbox(x,X,lo,hi,z,Z,1.65,'X')
            cut(part,softbox(26,33,10.10,12.66,7.82,16.18,1.17,'X'))
        add(r,part,color)
    add('09 KXW 602535',box(-25,11,16.9,22.9,4,29),'889BB0')
    add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('12 Leads',box(11,14.5,16,22,6,16),gold)
    add('13 Plug access',box(14.5,16.8,15.5,20,7.2,13.8),gold)
    # Five independent axial strip samples, no assumption of arbitrary tail extension.
    # Curve endpoints are on successive sections of the tilted panel edge.
    for i in range(5):
        local=20.45+(i-2)*2.5
        y0=3*c+local*s
        y1=12.65
        rad=1.1
        a=(14.30-6.0-(y1-y0)-(math.pi-2)*rad)/2
        x0=-29.6-a
        z0=13.15+2.5*i
        z1=z0+2.49
        def elbow(y,sign):
            tube=cut(zrod(x0,y,z0,z1,rad+.06),zrod(x0,y,z0-.1,z1+.1,rad-.06))
            cut(tube,box(x0,x0+2,y-2,y+2,z0-.1,z1+.1))
            cut(tube,box(x0-2,x0+2,*sorted((y,y+sign*2)),z0-.1,z1+.1))
            return tube
        ribbon=box(x0,-29.6,y0-.06,y0+.06,z0,z1)
        join(ribbon,elbow(y0+rad,1))
        join(ribbon,box(x0-rad-.06,x0-rad+.06,y0+rad,y1-rad,z0,z1))
        join(ribbon,elbow(y1-rad,-1))
        join(ribbon,box(x0,-29.6,y1-.06,y1+.06,z0,z1))
        join(ribbon,box(-29.6,-23.6,y1-.15,y1+.15,z0,z1))
        add('19 FPC section '+str(i),ribbon,gold)
    # Keys are placed at their upper stop. The nominal free play is 0.15 mm.
    for i,x in enumerate((2,11)):
        add('Stem'+str(i),box(x-1,x+1,15.5,16.5,34.775,35.975-press),cream)
        key=softbox(x-2.8,x+2.8,14.4,17.6,38.1-drop,40.50-drop,.9)
        join(key,softbox(x-3.32,x+3.32,13.55,18.45,37.6-drop,38.4-drop,.8))
        join(key,box(x-1.55,x+1.55,14.9,17.1,36.125-drop,37.7-drop))
        if i:cut(key,zrod(x,16,40.20-drop,41-drop,.6))
        add(str(23+i)+' Key cap',key,'505459')
    # The fork is open to the front and bottom so the PCB can enter from the front.
    x=-6+slide
    add('Slider lever',box(x-.65,x+.65,15.3,16.3,34.65,36.10),cream)
    x+=play
    slider=softbox(x-2.85,x+2.85,14.2,17.4,38.1,40.55,.9)
    join(slider,softbox(x-3.25,x+3.25,13.35,18.25,37.55,38.4,.7))
    for sign in (-1,1):
        join(slider,box(*sorted((x+sign*.88,x+sign*2.05)),14.75,16.85,35.28,37.72))
    for j in (-1,0,1):cut(slider,box(x+j*1.2-.28,x+j*1.2+.28,14.8,16.8,40.24,41))
    add('28 Captive slider',slider,'505459')
    for i,x in enumerate((-29.8,29)):
        add(str(29+i)+' M2 access',rod(x,5.5,D-t,4.1,2.1),'996B3B')
    add('31 USB plug clearance',softbox(32.45,48,7.4,15.4,5.25,18.75,2.75,'X'),'84929B')
    add('32 Pair tool',rod(-18,17.35,29.6,33.3,.64),'A3B9BC')
    if sweep:
        stationary=('02','23','24','28','29','30','31','32')
        leads=(0,.25,1,2,3,5,8,11,14,19,24,28)
        # Move the fixed rear subassembly towards +Y, equivalent to backing out the module.
        found=[]
        fixed=core.ObjectCollection.create()
        for name,body in bodies.items():
            if name[:2] in stationary:fixed.add(body)
        previous=0
        for distance in leads:
            trans=core.Matrix3D.create()
            trans.translation=V(0,(distance-previous)/10,0)
            if distance:
                moves=root.features.moveFeatures
                move=moves.createInput2(fixed)
                move.defineAsFreeMove(trans)
                moves.add(move)
            previous=distance
            items=core.ObjectCollection.create()
            for body in bodies.values():items.add(body)
            chk=d.createInterferenceInput(items)
            chk.areCoincidentFacesIncluded=False
            result=d.analyzeInterference(chk)
            if result.count:
                found.append((distance,[(v.entityOne.name,v.entityTwo.name) for v in result][:4]))
    
        print('Travel',len(leads),'collisions',found[:6])
        doc.close(False)
        return len(found)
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
    if results.count or trial:
        doc.close(False)
        return results.count
    for a,b in [('J1','03 GDEY0213B74 glass'),('J3','31 USB plug clearance'),('32 Pair tool','SW3'),('19 FPC section 4','02 Wedge rear'),('23 Key cap','Stem0')]:
        print(a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,3))
    for n in ['29 M2 access','30 M2 access','31 USB plug clearance','32 Pair tool']:
        bodies[n].isLightBulbOn=False
    export = d.exportManager
    path = os.path.join(os.path.dirname(__file__),'A1-fit')
    for opt in (export.createFusionArchiveExportOptions(path+'.f3d'),
                export.createSTEPExportOptions(path+'.step')):
        print('Export',export.execute(opt))
    vp = app.activeViewport
    def view(name,eye,hidden):
        for n,body in bodies.items():
            body.isLightBulbOn = n[:2] not in (hidden+['29','30','31','32'])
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
        print(name,vp.saveAsImageFile(path+'-'+name+'.png',1520,1000))

    view('front',(90,-175,89),[])
    view('rear',(100,169,95),[])
    view('controls',(75,163,110),['02','09','10','12','13'])
    view('cable',(-160,-125,79),['01','02','03','04'])
    # Separate 1.6 mm test coupons, outside the saved assembly. Millimetre STL.
    coupon=box(-13,17,11.5,20.5,38.4,40)
    cut(coupon,softbox(-10.3,-1.7,13.9,17.7,38,42,1.2))
    for x in (2,11):
        cut(coupon,softbox(x-3.1,x+3.1,14.1,17.9,38,42,1.2))
    add('Top gauge',coupon,graphite)
    gauge=box(32.4,34,3.9,18.9,1.75,22.25)
    cut(gauge,softbox(31,36,6.9,15.9,4.75,19.25,3.15,'X'))
    add('USB gauge',gauge,graphite)
    for ref,code in [('23 Key cap','mode'),('24 Key cap','refresh'),('28 Captive slider','slider'),
                     ('Top gauge','top'),('USB gauge','usb')]:
        stl=export.createSTLExportOptions(bodies[ref],path+'-'+code+'.stl')
        stl.meshRefinement=fusion.MeshRefinementSettings.MeshRefinementHigh
        stl.sendToPrintUtility=False
        assert export.execute(stl),code
    doc.close(False)
