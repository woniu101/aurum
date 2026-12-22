"""Rear C1.9 clearance sensitivity with the printed STL and the exported assembly.
Runs locally like motion.py. Offsets are deliberately imposed, not measured tolerances.
"""
from itertools import product
from motion import CollisionManager, here, temp, trimesh, np, json, translation_matrix

sample = here.parents[1] / 'sample-c19/02-SLA-Rear'
case, module, rear = CollisionManager(), CollisionManager(), CollisionManager()
moving = []
for line in (temp/'mesh19/Rear.jsonl').read_text(encoding='utf-8').splitlines():
    name, vertices, faces = json.loads(line)
    part = trimesh.Trimesh(np.reshape(vertices,(-1,3)),np.reshape(faces,(-1,3)),process=False)
    code = name[:2]
    if code in ('01','02','23','24','28'):
        path, = sample.glob('C19-Rear-'+code+'-*.stl')
        printed = trimesh.load_mesh(path)
        printed.apply_translation(part.bounds[0])
        assert printed.is_volume and printed.body_count == 1
        assert np.allclose(printed.bounds,part.bounds,atol=1e-5) and abs(printed.volume-part.volume)<.1
        part = printed
    if code=='02':
        rear.add_object(name,part)
    if code in ('01','02','23','24','28','41','42','43','44'):
        case.add_object(name,part)
    else:
        moving.append(name)
        module.add_object(name,part)
    if name.startswith('EDA J4 '):
        usb = part

def assembly(offset):
    mat = translation_matrix(offset)
    for name in moving:
        module.set_transform(name,mat)
    hit,pairs = module.in_collision_other(case,return_names=True)
    if hit:
        print('module',offset,'contact / intersection',sorted(pairs))
    else:
        gap,pair = module.min_distance_other(case,return_names=True)
        print('module',offset,'closest',round(gap,4),pair)
    return hit

# Hold the caps at rest and translate everything inside as one rigid module.
for y in (-.35,-.20,0,.20,.30,.35):
    hit = assembly((0,y,0))
    if not y:
        assert not hit
for z in (-.30,.30):
    assembly((0,0,z))

# Vary jack position relative to the actual rear opening in both transverse axes.
for d in (0,.20,.25,.30,.32,.35):
    margins = []
    for x,z in product((-d,d),repeat=2):
        mat = translation_matrix((x,0,z))
        margins.append(0 if rear.in_collision_single(usb,transform=mat)
                       else rear.min_distance_single(usb,transform=mat))
    print('J4 diagonal, mm per axis',d,'min gap',round(min(margins),4))
    if not d:
        assert min(margins) > .4
