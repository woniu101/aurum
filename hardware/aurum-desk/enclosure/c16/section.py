"""Nominal radial material sampled from the two screw axes; section screening, not FEA."""
from motion import np,trimesh,here,math
for k in ('Rear','Side'):
    for part in ('01','02'):
        g=trimesh.load_mesh(next((here/k/'YX/review-stl').glob(part+'*.stl')))
        g.apply_translation([-37.375,0 if part=='01' else 10.05,0])
        # 01 in assembly starts at Y=0 on the bottom face except for its front chamfer.
        if part=='01':
            # Recover exact assembly placement from the mesh before STL normalization.
            from motion import temp,json
            p=next(json.loads(l)[1] for l in (temp/'mesh16'/(k+'.jsonl')).read_text().splitlines() if json.loads(l)[0].startswith('01 '))
            g.apply_translation([0,min(p[1::3]),0])
        for x,z in [(-33.5,3.85),(36.10,3.85)]:
            for a,b,r in ([(7.80,11.35,1.75)] if part=='01' else [(11.39,16.93,1.36),(16.97,(24.8 if k=='Rear' else 25.3)-.02,2.30)]):
                samples=[]
                for y in np.linspace(a,b,11):
                    theta=np.radians(np.arange(360))
                    direction=np.column_stack([np.cos(theta),theta*0,np.sin(theta)])
                    origin=direction*(r+.02)+np.array([x,y,z])
                    p,i,_=g.ray.intersects_location(origin,direction,multiple_hits=False)
                    assert len(i)==360
                    samples.append(min(np.linalg.norm(p-origin[i],axis=1))+.02)
                print(k,part,x,r,'min wall',round(min(samples),3))
for label,w,t,L in [('old',3.85,1.10,8.78),('left',3.92,1.6,8.78),('right',4.8,1.6,8.78)]:
    print(label,'Z mm3',round(w*t*t/6,3),'nominal MPa per 1 N transverse',round(6*L/(w*t*t),3))
print('M2 projection',8-(16.95-11.37),'blind clearance',16.95-8-7.78,'seat area',math.pi*(1.9**2-1.36**2))
