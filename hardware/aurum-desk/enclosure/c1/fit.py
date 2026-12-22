"""C1 dual connector and battery cassette study check in a fresh Fusion document, dimensions in mm."""
import adsk.core as core
import adsk.fusion as fusion
import math
import os

OUTPUT = os.path.abspath(os.path.join(os.path.dirname(__file__),'..','..','electronics'))
DEPTH, TILT, WALL = 26.5, 12, 2.0
revision = globals().get('revision')
output_folder = globals().get('output_folder',os.path.dirname(__file__))
title = 'C1.1' if revision else 'C1'
variant = globals().get('variant')
yx = variant=='youxin'
if variant:
    DEPTH = 24.8 if yx else 25.3
BOARD_Y = 13.5
PACK = (36, 6, 25)


def run(_context):
    for rear in (True,False):
        for slide,play,press,trial,sweep in [(.8,0,0,False,True),(.8,0,0,False,2),(-.8,-.53,.25,True,False),
                                            (0,0,.15,True,False),(.8,.53,0,False,False)]:
            if make_stack(rear,slide,play,press,trial,sweep):return

def make_stack(rear,slide,play,press,trial,sweep):
    port='J4' if rear else 'J3'
    print(port)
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
    depth=revision['DEPTH'] if revision else 4.5
    shift=depth-4.5
    def wedge(a,b):
        part=softbox(left,right,a,b,0,40,4.2,'Y')
        cut(part,box(-45,45,-40,0,-10,60,True))
        coretool=softbox(left+2,right-2,-1,23.5 if variant else D-2,2,38,2.2,'Y')
        cut(coretool,box(-45,45,-40,2.0,-10,60,True))
        cut(part,coretool)
        if not rear or a<0:cut(part,softbox(37,42,8.62,14.12,7.62,17.82,2.24,'X'))
        return part
    frame=wedge(-.5,split)
    shell=wedge(split,D)
    # Pocket for the PCB edge behind the connector. 1.00 mm local skin.
    cut(shell,box(37.9,39.125,11.2,15.45,6.90,18.55))
    if rear:
        # Side filler tongue belongs to the rear version. Shared bezel keeps the side U cut.
        tongue=softbox(39.125,right,8.92,13.82,7.92,17.52,1.94,'X')
        cut(tongue,box(38,41,11.8,15,7,19))
        join(shell,tongue)
        # Y449 mouth at Y25.60. Overmould recess 1.20 deep; locally thicken from inside.
        if not variant:
            join(shell,softbox(18.95,37.05,23.3,24.9,5.7,18.5,3.9,'Y'))
            cut(shell,softbox(20.5,35.5,25.30,28,7.35,16.85,3.35,'Y'))
        cut(shell,softbox(23.05 if variant else 22.75,32.95 if variant else 33.25,22,28,
                          9.67 if variant else 9.2,14.53 if variant else 15,2.25,'Y'))
    # Rear retaining ribs, split at the cable exit. Clear pouch, seams and NTC.
    for x,X in [(-27.65,-25.75),(11.75,13.65)]:
        join(shell,box(x,X,19.75,min(24.85,D-.1),18.75,26.5))
    for x,X in [(-20,-12),(0,8)]:
        join(shell,box(x,X,19.75,min(24.85,D-.1),1.86,3.25))
        join(shell,box(x,X,19.75,min(24.85,D-.1),29.75,31.30))
        join(shell,box(x,X,23.5,min(24.85,D-.1),6,27))
    # Four ledges under non-active glass edges. 0.50 gap for compliant shims.
    for x,X in [(-21,-10),(7,18)]:
        for z,Z in [(H-14.4,H-12.75),(H+12.75,H+14.4)]:
            join(frame,box(x,X,1.8,3.0+shift,z,Z,True))
    for x,X in [(-24,-16),(8,17)]:
        for z,Z in [(H-16.9,H-15.0),(H+15.0,H+16.9)]:
            join(frame,box(x,X,1.85,4.3+shift,z,Z,True))
    join(frame,box(30.0,31.8,1.8,4.3+shift,13,27,True))
    for z in (8.1,29.0):
        join(frame,box(-31.8,-30,1.8,4.3+shift,z,z+3,True))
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
    join(shell,rod(-18.65,17.85,D-.4 if variant else 25.6,33.3,3.25))
    cut(shell,rod(-18.65,17,D+1,33.3,1.05))
    cut(shell,rod(-18.65,17,22.5,33.3,1.72))
    cut(shell,softbox(-16,-6,13.3,18.3,37,42,1.65))
    for x in (2,11):
        cut(shell,softbox(x-3.6,x+3.6,13.5,18.5,37,42,1.65))
    # Lower fastener towers. Screw heads sit at Y16.6, metal inserts on front half.
    for x,z in [(-31.76,3.15),(35.45,3.50)]:
        boss=rod(x,6.68,split,z,2.65 if x<0 else 3.35)
        if x<0:cut(boss,box(-30.1 if variant else -29.95,-26,6.1,11.9,3.9 if variant else 4.47,9))
        join(frame,boss)
        cut(frame,rod(x,7.68,12,z,1.50))
        join(shell,rod(x,split,min(25,D-.1),z,2.65 if x<0 else 3.35))
        if x<0:
            # Tie the counterbore into both adjacent walls for support.
            join(shell,box(-33.18,-28.0,split,24.7,1.74,6.91))
        cut(shell,rod(x,11,28,z,1.36))
        cut(shell,rod(x,16.6,28,z,2.04 if variant else 2.26))
    # Hard stops on non-populated margins. Soft shim on the rear contact face.
    for x,X,z,Z in [(-26.75,-25.35,1.7,5.44),(12.35,15.25,1.7,5.12),
                     (-25.8,-22.8,33.55,38.4),(-5.35,-3.5,33.6,38.4)]:
        if z<5:
            Z=4.47
            join(frame,box(x,X,10.91,11.25,z,Z))
            join(frame,box(x,X,11.11,13.25,2.28,Z))
        else:
            z=33.90
            join(frame,box(x,X,10.91,11.25,35.55,Z))
            join(frame,box(x,X,11.11,12.35,35.55,37.72))
            join(frame,box(x,X,12.1,13.25,z,37.72))
        join(shell,box(x,X,15.35,24.7,z,Z))
        if z<5:join(shell,box(x,X,13.55,15.5,1.9,3.7))
        else:join(shell,box(x,X,13.55,15.5,35.3,38.1))
    # Fixed side guides clear the returning flex and the battery.
    join(shell,box(-33.2,-27.30,11.55,19.2,7.8,10.4))
    join(shell,box(31.30,38.5,11.55,19.2,21,24))
    if variant:
        # Rigid hooks rotate under the catches. No snap-through of printed resin.
        for x,X in [(-31.45,-27.6),(32.5,36.4)]:
            join(frame,box(x,X,9.4,split,35.6,38.5))
            join(frame,box(x,X,10.6,22,35.6,36.7))
            join(frame,box(x,X,20.65,22,36.5,37.75))
            join(shell,box(x-.2,X+.2,18.6,20.15,37.0,38.6))
        for x in (left,right-2):
            join(shell,box(x+.55,x+1.85,10.4,12,26,31))
            cut(frame,box(x+.25,x+2.2,10.05,12,25.6,31.4))
    bezel=add('01 Front bezel',frame,graphite)
    # One seed on each tangent chain. Front face d=y*cos(a)-z*sin(a)=0.
    for length,size in ((47.5,1.12),(66.6,.62)):
        seed=next(e for e in bezel.edges if abs(e.length*10-length)<.01 and
                  abs(e.pointOnEdge.y*c-e.pointOnEdge.z*s)<.00001)
        edges=core.ObjectCollection.create()
        edges.add(seed)
        chamfers=root.features.chamferFeatures
        ci=chamfers.createInput2()
        ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges,core.ValueInput.createByReal(size/10),True)
        chamfers.add(ci)
    add('02 Wedge rear',shell,graphite)
    add('03 GDEY0213B74 glass',box(-29.6,29.6,depth-1,depth,H-14.6,H+14.6,True),ink)
    add('04 Active image proxy',box(mid-24.275,mid+24.275,depth-1.04,depth-1,H-11.8523,H+11.8523,True),cream)
    # Components on the rear face. Antenna extends above the PCB notch.
    board = box(-27,31,B,B+1.6,4,35)
    cut(board,box(16,32,B-1,B+3,31,37))
    cut(board,box(26,32,B-1,B+3,2,6.7))
    join(board,box(30,38.9,B,B+1.6,7.20,18.25))
    # PTH/NPTH from the C1 drill readback. Slots include semicircular ends.
    def slot(x,z,w,h):
        if abs(w-h)<1e-6: return rod(x,B-.5,B+2.1,z,h/2)
        a=x-(w-h)/2
        b=x+(w-h)/2
        slab=box(a,b,B-.5,B+2.1,z-h/2,z+h/2)
        for edge in (a,b):join(slab,rod(edge,B-.5,B+2.1,z,h/2))
        return slab
    fork_board=variant in ('youxin','side')
    drill=.50 if fork_board else .45
    for z in (11.40,12.80):
        for x in (24.75,25.70,26.65,27.55,28.45,29.35,30.30,31.25):
            cut(board,slot(x,z,drill,drill))
    for z in (10.17,14.03):
        for x in (26,30):cut(board,slot(x,z,1.60 if fork_board else 1.40,.50))
    for z in (8.4,17.04):
        for x,w in [(33.345,1.7),(37.525,1.2)]:cut(board,slot(x,z,w,.6))
    for x,z,h in [(x,33.875,.60) for x in (1.15,2.85,10.15,11.85)]+[
            (-9.5,33.25,.85),(-12.5,33.25,.85),(33.845,9.845,.75),(33.845,15.595,.75)]:
        cut(board,slot(x,z,h,h))
    add('05 Main PCB with USB tab',board,pcb)
    R = B+1.6
    # Import positions from the C1 EDA export. DNP positions remain drilled on both versions.
    import csv
    path = os.path.join(OUTPUT,'Desk-C1.2-ETA' if fork_board else 'Desk-'+title+'-ETA','envelopes.csv')
    with open(path,encoding='utf-8-sig') as f:
        rows = list(csv.DictReader(f))
    if revision:
        with open(os.path.join(os.path.dirname(path),'placement-review.csv'),encoding='utf-8-sig') as f:
            j=next(t for t in csv.DictReader(f) if t['Ref']=='J1')
        jx,jz,angle=map(float,(j['FusionX_mm'],j['FusionZ_mm'],j['SideCCW_deg']))
        assert (j['Side'],jx,jz,angle)==revision['J1']
        assert revision['ANGLE']==TILT and revision['SLOT']==B-.85
        def turn(part,axis,deg,pivot):
            mat=core.Matrix3D.create()
            mat.setToRotation(math.radians(deg),V(*axis),P(*pivot))
            assert mgr.transform(part,mat)
            return part
    for row in rows:
        r = row['Ref']
        x,z,X,Z,h = [float(row[n]) for n in ('xMin','zMin','xMax','zMax','height')]
        if r in (('J3','R38','R39','R37') if rear else ('J4','R40','R41','R37')): continue
        if r == 'U1':
            add('U1 base',box(x,X,R,R+.8,z,Z),'224A46')
            add('U1 shield',box(x,X,R+.8,R+h,z,31),metal)
            add('Antenna',box(x,X,R+.8,R+.84,31,Z),gold)
            continue
        lo,hi = (B-h,B) if row['Side']=='F' else (R,R+h)
        color = {'R':'484F55','C':'C19969','J':'DFE4DF','D':'3A3D40','Q':'24292C',
                 'L':'68747A','S':'9AA1A5','F':'9CAA6B','U':'272A2C'}.get(r[0],gold)
        if r in ('J3','J4'):color=metal
        part=box(x,X,lo,hi,z,Z)
        if r=='J1' and revision:
            # The AABB in envelopes.csv must not be rotated again.
            part=box(jx-3.35,jx+1.97,lo,hi,jz-7.725,jz+7.725)
            cut(part,box(jx-3.65,jx-1.20,12.46,12.84,jz-6.32,jz+6.32))
            if trial:join(part,box(jx-1.2,jx+.3,10.40,11.6,jz-7.225,jz+7.225))
            turn(part,(0,1,0),-angle-90,(jx,0,jz))
        elif r=='J1':
            cut(part,box(-24.8,-22.30,12.46,12.84,13.08,25.72))
            if trial:join(part,box(-22.3,-20.8,10.40,11.6,z+.5,Z-.5))
        if r=='J3':
            part=softbox(x,X,lo,hi,z,Z,1.65,'X')
            cut(part,softbox(33.9,41,10.10,12.66,8.54,16.90,1.17,'X'))
        if r=='J4':
            if yx:assert h==10 and (x+X)/2==28
            part=softbox(x,X,lo,lo+1,z,Z,.45,'Y')
            join(part,softbox(23.53,32.47,lo+.8,hi,10.17,14.03,1.65,'Y'))
            cut(part,softbox(23.83,32.17,hi-4,hi+1,10.82,13.38,1.2,'Y'))
            # PDF total length 12.0, shoulder height 10.0. No solder fillets.
            end=R-2 if yx else B-.85
            half_pin=.125 if yx else .075
            for zz in (11.4,12.8):
                for xx in (24.75,25.70,26.65,27.55,28.45,29.35,30.30,31.25):
                    join(part,box(xx-.14,xx+.14,end,R+.2,zz-half_pin,zz+half_pin))
            for zz in (10.17,14.03):
                for xx in (26,30):
                    if yx:
                        # Simplified seated prongs, not an elastic insertion simulation.
                        fork=box(xx-.75,xx+.75,end,R+.2,zz-.12,zz+.12)
                        cut(fork,box(xx-.2,xx+.2,end-.1,R-.35,zz-.2,zz+.2))
                        join(part,fork)
                    else:join(part,box(xx-.54,xx+.54,end,R+.2,zz-.12,zz+.12))
        add(r,part,color)
    add('09 KXW 602535',box(-25,11,16.9,22.9,4,29),'889BB0')
    add('10 NTC patch',box(-7,5,16.2,16.9,19,24),'AC5532')
    add('12 Leads',box(11,14.5,16,22,6,16),gold)
    add('13 Plug access',box(14.5,16.8,15.5,20,7.2,13.8),gold)
    if revision:
        # Uniform-width first bend and planar bridge. The second bend is
        # conservatively extended in Z to bound both helical side edges.
        f=revision
        half,r,slot=f['HALF'],f['R'],f['SLOT']
        x0=-29.6-f['ROOT']
        local=f['H']
        w=.06
        def elbow(y,sign,z,Z):
            tube=cut(zrod(x0,y,z,Z,r+w),zrod(x0,y,z-.1,Z+.1,r-w))
            cut(tube,box(x0,x0+2,y-2,y+2,z-.1,Z+.1))
            return cut(tube,box(x0-2,x0+2,*sorted((y,y+sign*2)),z-.1,Z+.1))
        low,high=local-half,local+half
        ribbon=box(x0,-29.6,depth-w,depth+w,low,high)
        join(ribbon,elbow(depth+r,1,low,high))
        join(ribbon,box(x0-r-w,x0-r+w,depth+r,depth+10,low,high))
        turn(ribbon,(1,0,0),-TILT,(0,0,0))
        cut(ribbon,box(-34,-28,slot-r,30,0,40))
        span=f['path']()[2]
        az=local*c-depth*s-s*(r+span)
        join(ribbon,elbow(slot-r,-1,az-half/c-s*f['ARC']/c,az+half/c))
        tx,tz=f['X'],f['Z']
        tail=box(tx-13,tx,slot-w,slot+w,tz-half,tz+half)
        join(tail,box(tx-6,tx,slot-.15,slot+.15,tz-half,tz+half))
        turn(tail,(0,1,0),TILT,(tx,0,tz))
        cut(tail,box(-45,x0,11,14,0,40))
        join(ribbon,tail)
        flex=add('19 FPC continuous',ribbon,gold)
        assert flex.isSolid and flex.lumps.count==1
        print('FPC volume mm3',round(flex.volume*1000,3))
    else:
        # Five independent axial strip samples, no assumption of arbitrary tail extension.
        # Curve endpoints are on successive sections of the tilted panel edge.
        for i in range(5):
            local=H+(14.6-8.15-6.25)+(i-2)*2.5
            y0=4.5*c+local*s
            y1=12.65
            rad=1.1
            a=(14.30-7.2-(y1-y0)-(math.pi-2)*rad)/2
            assert a>0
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
            join(ribbon,box(-29.6,-22.4,y1-.15,y1+.15,z0,z1))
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
    for i,(x,z) in enumerate([(-31.76,3.15),(35.45,3.50)]):
        add(str(29+i)+' M2 access',rod(x,16.65,27,z,1.8 if variant else 2.0),'996B3B')
    if rear:
        add('31 USB plug clearance',softbox(21.25,34.75,25.325 if yx else 25.825,42,8.1,16.1,2.75,'Y'),'84929B')
    else:add('31 USB plug clearance',softbox(40.35,56,7.37,15.37,5.97,19.47,2.75,'X'),'84929B')
    add('32 Service tool',rod(-18.65,17.35,29.6,33.3,.64),'A3B9BC')
    if sweep:
        stationary=('02','23','24','28','29','30','32')
        leads=(0,.25,1,2,3,5,8,11,14,19,24,28)
        # Check module insertion before attaching front, with cable unplugged.
        for name in list(bodies):
            if name[:2]=='31' or (sweep==1 and name[:2]=='01'): del bodies[name]
        # Move the fixed rear subassembly towards +Y, equivalent to backing out the module.
        found=[]
        fixed=core.ObjectCollection.create()
        for name,body in bodies.items():
            if (sweep==1 and name[:2] in stationary) or (sweep==2 and name[:2]!='01'):fixed.add(body)
        if variant and sweep==2:
            poses=[(6.5,g) for g in (22,12,6,4,3,2,1,.5,0)]+[(i/2,0) for i in range(12,-1,-1)]
            for angle,gap in poses:
                mat=core.Matrix3D.create()
                mat.setToRotation(-math.radians(angle),V(1,0,0),P(0,10.45,40))
                t=mat.translation
                t.y-=gap/10
                mat.translation=t
                temp=mgr.copy(bezel)
                assert mgr.transform(temp,mat)
                moved=root.bRepBodies.add(temp)
                items=core.ObjectCollection.create()
                items.add(moved)
                for body in fixed:items.add(body)
                result=d.analyzeInterference(d.createInterferenceInput(items))
                for v in result:
                    found.append((angle,gap,v.entityOne.name,v.entityTwo.name,tuple(round(i*10,2) for i in v.interferenceBody.boundingBox.minPoint.asArray())))
                moved.deleteMe()
            print('Tilt',len(poses),'hits',len(found),found[:12])
            doc.close(False)
            return len(found)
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
                found.append((distance,[(v.entityOne.name,v.entityTwo.name,v.interferenceBody.boundingBox.minPoint.asArray(),v.interferenceBody.boundingBox.maxPoint.asArray()) for v in result][:4]))
    
        print('Module' if sweep==1 else 'Bezel',len(leads),'collisions',found[:6])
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
    for a,b in [('J1','03 GDEY0213B74 glass'),(port,'31 USB plug clearance'),('32 Service tool','SW3'),('19 FPC continuous' if revision else '19 FPC section 4','02 Wedge rear'),('23 Key cap','Stem0')]:
        print(a,b,round(app.measureManager.measureMinimumDistance(bodies[a],bodies[b]).value*10,3))
    for n in ['29 M2 access','30 M2 access','31 USB plug clearance','32 Service tool']:
        bodies[n].isLightBulbOn=False
    export = d.exportManager
    path = os.path.join(output_folder,'C1.2-'+variant if variant else title+'-'+('rear' if rear else 'side'))
    for opt in (export.createFusionArchiveExportOptions(path+'.f3d'),
                export.createSTEPExportOptions(path+'.step')):
        print('Export',export.execute(opt))
    # Temporary per-body meshes for offline illustrations only, never production files.
    scratch=os.path.join(OUTPUT,'build','c12mesh' if variant else 'c11mesh' if revision else 'c1mesh')
    os.makedirs(scratch,exist_ok=True)
    for key,body in bodies.items():
        if not (revision and key[0] in 'CRQDLJ') and key[:2] not in ('01','02','03','05','09','10','12','13','23','24','28',port,'U1','J2','SW','An','19'):continue
        filename=(variant+'-' if variant else 'rear-' if rear else 'side-')+key+'.stl'
        stl=export.createSTLExportOptions(body,os.path.join(scratch,filename))
        stl.meshRefinement=fusion.MeshRefinementSettings.MeshRefinementHigh
        stl.sendToPrintUtility=False
        assert export.execute(stl),key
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
    view('battery',(-38,150,55),['02'])
    view('tray',(12,-155,65),[k[:2] for k in bodies if k[:2] not in ('02','23','24','28')])
    if revision:
        view('flex',(-125,-66,50),['01','02','03','04'])
        view('edge',(-165,14,20),['01','02'])
    view('front',(107,-172,89),[])
    doc.close(False)
