"""Export independent mesh checks and review-only STL, in mm."""
from pathlib import Path
import sys,json,math
from collections import Counter
from motion import here,temp,trimesh,np
sys.path.append(str(temp/'j1lib'))
for kind in sys.argv[1:] or ['Rear','Side']:
    out=here/kind/'YX'
    folder=out/'review-stl'
    folder.mkdir(exist_ok=True)
    for line in (temp/'mesh18-hex'/(kind+'.jsonl')).read_text().splitlines():
        name,p,t=json.loads(line)
        if name[:2] not in ('01','02','23','24','28'):continue
        g=trimesh.Trimesh(np.reshape(p,(-1,3)),np.reshape(t,(-1,3)))
        g.update_faces(g.nondegenerate_faces(height=1e-6))
        g.remove_unreferenced_vertices()
        print(kind,name,np.round(g.extents,3),round(g.volume/1000,3),g.is_volume,g.body_count)
        if not g.is_volume or g.body_count!=1:continue
        g.apply_translation(-g.bounds[0])
        fn=folder/(name.replace(' ','-')+'.stl')
        g.export(fn)
        test=trimesh.load_mesh(fn)
        assert test.is_volume and test.body_count==1 and abs(test.volume-g.volume)<.1

