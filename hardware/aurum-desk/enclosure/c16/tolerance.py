"""Screen nominal Fusion mesh distances against stated adverse allowances, mm."""
from motion import here,temp,trimesh,np,json,CollisionManager
for kind in ['Rear','Side']:
    meshes={}
    for line in (temp/'mesh16'/(kind+'.jsonl')).read_text().splitlines():
        name,p,t=json.loads(line)
        meshes[name]=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)),process=False)
    def group(prefix):
        mgr=CollisionManager()
        names=[n for n in meshes if n.startswith(prefix)]
        assert names,prefix
        for n in names:mgr.add_object(n,meshes[n])
        return mgr
    def check(label,x,budget):
        print(f'{label:34s} {x:7.4f}  {budget:.3f}  {x-budget:+.4f}', 'REVIEW' if x<=budget else '')
    print(kind,'nominal / loss / residual, mm')
    for a,b,loss in [('01','03',.35),('02','09',.5),('01','EDA Board',.35),('02','EDA Board',.35),('01','19',.4),('02','19',.4),('J1','19',.1),('01','41',.125),('01','42',.125),('02','SW4',.35),('02','EDA J4 ' if kind=='Rear' else 'EDA J3 ',.35),('01','EDA J4 ' if kind=='Rear' else 'EDA J3 ',.35)]:
        check(a+' to '+b,group(a).min_distance_other(group(b)),loss)
    for label,x,loss in [('Battery depth at back',.4 if kind=='Rear' else .6,.5),('Display horizontal',24.85-24.275,.35),('Display vertical',12.45-11.8523,.35),('Cap perimeter',.60,.40),('Slider fork',.55,.35),('Slider end',.68,.40),('Button rest',.2,.35),('Button stop',.15,.35),('Hook approach',.40,.4),('Hook overlap',.87,.4),('Head radial',2.30-1.9,.1+.2+.025),('Shank radial',1.36-1,.1+.2),('Engagement',8-16.95+11.37,.2+.2+.1),('Blind end',16.95-8-7.78,.2+.2+.2),('Insert end',3-(8-16.95+11.37),.2+.2+.1)]:
        check(label,x,loss)
