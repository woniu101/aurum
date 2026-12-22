"""C1 enclosure and controls study check in a fresh Fusion document, dimensions in mm."""
import adsk.core as core
import adsk.fusion as fusion
import math
import os

OUTPUT = os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','electronics'))
DEPTH, TILT, WALL = 26.5, 12, 2.0
BOARD_Y = 13.5
PACK = (36, 6, 25)


def run(_context):
    if make_stack(.8,0,0,False,True): return
    for slide,play,press,trial in [(-.8,-.53,.25,True),(0,0,.15,True),(.8,.53,0,False)]:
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
    bodies, colors = {}, {}
    library = app.materialLibraries.item(0)
    base = library.appearances.itemByName('ABS(白色)') or library.appearances.itemByName('ABS (White)')
    def add(name,part,rgb):
        if not part.isValid: raise ValueError(name)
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
    # Datum retained from ETA. The outline follows the image centre, not the glass.
    mid=2.625
    left,right=mid-37.5,mid+37.5
    H=20/c
    split=11.37
    def wedge(a,b):
        part=softbox(left,right,a,b,0,40,4.2,'Y')
        cut(part,box(-45,45,-40,0,-10,60,True))
        coretool=softbox(left+2,right-2,-1,D-2,2,38,2.2,'Y')
        cut(coretool,box(-45,45,-40,2.0,-10,60,True))
        cut(part,coretool)
        cut(part,softbox(37,42,8.62,14.12,7.62,17.82,2.24,'X'))
        return part
    frame=wedge(-.5,split)
    shell=wedge(split,D)
    # Pocket for the PCB edge behind the connector. 1.00 mm local skin.
    cut(shell,box(37.9,39.125,11.2,15.45,6.90,18.55))
    window=softbox(mid-24.85,mid+24.85,-2,4,H-12.45,H+12.45,1.1,'Y')
    rotate=core.Matrix3D.create()
    rotate.setToRotation(-math.radians(TILT),V(1,0,0),P(0,0,0))
    mgr.transform(window,rotate)
    cut(frame,window)
    # Thickened rail under the deep engraving.
    join(frame,box(mid-3.7,mid+3.7,1.9,2.65,1.55,5.28,True))
    for x,deg in [(-1,26),(1,-26)]:
        leg=box(mid+x-.61,mid+x+.61,-.15,.81,H-18.31,H-14.76)
        ang=core.Matrix3D.create()
        ang.setToRotation(math.radians(deg),V(0,1,0),P(mid+x,0,H-16.535))
        mgr.transform(leg,ang)
        mgr.transform(leg,rotate)
        cut(frame,leg)
    # Short rear guide with a larger inside counterbore.
    join(shell,rod(-18,17.85,25.6,33.3,3.25))
    cut(shell,rod(-18,17,D+1,33.3,1.05))
    cut(shell,rod(-18,17,22.5,33.3,1.72))
    cut(shell,softbox(-16,-6,13.3,18.3,37,42,1.65))
    for x in (2,11):
        cut(shell,softbox(x-3.6,x+3.6,13.5,18.5,37,42,1.65))
    # Lower fastener towers. Screw heads sit at Y16.6, metal inserts on front half.
    for x,z in [(-30.68,4.05),(35.45,3.50)]:
        join(frame,rod(x,5.9,split,z,3.35))
        cut(frame,rod(x,6.9,12,z,1.73))
        join(shell,rod(x,split,25,z,3.35))
        cut(shell,rod(x,11,28,z,1.36))
        cut(shell,rod(x,16.6,28,z,2.32))
    # Hard stops on non-populated margins. Soft shim on the rear contact face.
    for x,X,z,Z in [(-26.75,-25.35,1.7,5.44),(12.35,15.25,1.7,5.12),
                     (-25.8,-22.8,33.55,38.4),(-5.35,-3.5,33.6,38.4)]:
        join(frame,box(x,X,10.91,11.25,z,Z))
        join(frame,box(x,X,11.11,13.25,max(2.28,z),min(37.72,Z)))
        join(shell,box(x,X,15.35,24.7,z,Z))
        if z<5:join(shell,box(x,X,13.55,15.5,1.9,3.7))
        else:join(shell,box(x,X,13.55,15.5,35.3,38.1))
    # Fixed side guides clear the returning flex and the battery.
    join(shell,box(-33.2,-27.30,11.55,19.2,7.8,10.4))
    join(shell,box(31.30,38.5,11.55,19.2,21,24))
    add('01 Front bezel',frame,graphite)
    add('02 Wedge rear',shell,graphite)
    add('03 GDEY0213B74 glass',box(-29.6,29.6,2.4,3.4,H-14.6,H+14.6,True),ink)
    add('04 Active image proxy',box(mid-24.275,mid+24.275,2.36,2.4,H-11.8523,H+11.8523,True),cream)
    # Components on the rear face. Antenna extends above the PCB notch.
    board = box(-27,31,B,B+1.6,4,35)
    if not external: cut(board,box(16,32,B-1,B+3,31,37))
    cut(board,box(26,32,B-1,B+3,2,6.7))
    join(board,box(30,38.9,B,B+1.6,7.20,18.25))
    add('05 Main PCB with USB tab',board,pcb)
    R = B+1.6
    # ETA and FP share the same body envelopes except ETA's extra 0603 C26.
    import csv
    path = os.path.join(OUTPUT,'Desk-Layout-ETA','envelopes.csv')
    with open(path,encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        r = row['Ref']
        x,z,X,Z,h = [float(row[n]) for n in ('xMin','zMin','xMax','zMax','height')]
        if r in ('J3','U5','R25','R26'): x,X=x+7.9,X+7.9
        if r in ('J3','U5','R25','R26'):z,Z=z+.72,Z+.72
        if r=='SW4':x,X=x-5,X-5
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
            cut(part,softbox(33.9,41,10.10,12.66,8.54,16.90,1.17,'X'))
        add(r,part,color)
    add('09 KXW 602535',box(-25,11,16.9,22.9,4,29),'889BB0')
    add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('12 Leads',box(11,14.5,16,22,6,16),gold)
    add('13 Plug access',box(14.5,16.8,15.5,20,7.2,13.8),gold)
    # Five independent axial strip samples, no assumption of arbitrary tail extension.
    # Curve endpoints are on successive sections of the tilted panel edge.
    for i in range(5):
        local=H-.20+(i-2)*2.5
        y0=3.4*c+local*s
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
        key=softbox(x-3,x+3,14.1,17.9,37.1-drop,41.23-drop,1.12)
        join(key,softbox(x-4.12,x+4.12,12.8,19.2,36.84-drop,38-drop,.8))
        join(key,box(x-1.55,x+1.55,14.9,17.1,36.125-drop,37.2-drop))
        if i:cut(key,zrod(x,16,40.40-drop,42-drop,.82))
        add(str(23+i)+' Key cap',key,'505459')
    x=-11+slide
    add('Slider lever',box(x-.65,x+.65,15.3,16.3,34.65,36.10),cream)
    x+=play
    slider=softbox(x-3,x+3,13.9,17.7,37.4,40.57,1.12)
    join(slider,softbox(x-4,x+4,12.55,19.05,36.65,38,.7))
    for sign in (-1,1):
        join(slider,box(*sorted((x+sign*1.18,x+sign*2.55)),14.45,17.15,35.28,36.88))
        join(slider,softbox(x+sign*1.24-.625,x+sign*1.24+.625,14.5,17.1,40.46,41.42,.5))
    add('28 Captive slider',slider,'505459')
    for i,(x,z) in enumerate([(-30.68,4.05),(35.45,3.50)]):
        add(str(29+i)+' M2 access',rod(x,16.65,27,z,2.0),'996B3B')
    add('31 USB plug clearance',softbox(40.35,56,7.37,15.37,5.97,19.47,2.75,'X'),'84929B')
    add('32 Service tool',rod(-18,17.35,29.6,33.3,.64),'A3B9BC')
    if sweep:
        stationary=('02','23','24','28','29','30','32')
        leads=(0,.25,1,2,3,5,8,11,14,19,24,28)
        # Check module insertion before attaching front, with cable unplugged.
        for name in list(bodies):
            if name[:2] in ('01','31'): del bodies[name]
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
    for n,body in bodies.items():
        if n[:2] in ('01','02','23','24','28'):
            print(n,body.lumps.count,round(body.volume,2))
            assert body.isSolid and body.lumps.count==1, n
    items = core.ObjectCollection.create()
    for body in bodies.values():
        items.add(body)
    chk = d.createInterferenceInput(items)
    chk.areCoincidentFacesIncluded = False
    results = d.analyzeInterference(chk)
    print('Interferences', results.count)
    for result in results:
        print(result.entityOne.name,result.entityTwo.name,round(result.interferenceBody.volume*1000,3),result.interferenceBody.boundingBox.minPoint.asArray(),result.interferenceBody.boundingBox.maxPoint.asArray())
    if results.count or trial:
        doc.close(False)
        return results.count
    for a,b in [('J1','03 GDEY0213B74 glass'),('J3','31 USB plug clearance'),('32 Service tool','SW3'),('19 FPC section 4','02 Wedge rear'),('23 Key cap','Stem0')]:
        print(a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,3))
    for n in ['29 M2 access','30 M2 access','31 USB plug clearance','32 Service tool']:
        bodies[n].isLightBulbOn=False
    export = d.exportManager
    path = os.path.join(os.path.dirname(__file__),'C1-study')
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

    view('rear',(95,174,86),[])
    view('fixture',(65,-168,70),['01','03','04','19'])
    view('inside',(-38,150,55),['02','09','10','12','13'])
    doc.close(False)
