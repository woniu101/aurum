"""Fusion assembly study. Keep the C1.1 board as reference for the Y449 and J3."""
from pathlib import Path
import runpy
here=Path(__file__).resolve().parent

def build(kind='youxin'):
    assert kind in ('rear','side','youxin')
    return runpy.run_path(str(here.parent/'c1'/'fit.py'),
        init_globals={'revision':runpy.run_path(str(here.parent/'c11'/'flex.py')),
                      'output_folder':str(here),'variant':kind})

def run(context):
    for kind in ('youxin','rear','side'):
        check=build(kind)['make_stack']
        for pose in [(.8,0,0,False,True),(.8,0,0,False,2),(-.8,-.53,.25,True,False),
                     (0,0,.15,True,False),(.8,.53,0,False,False)]:
            assert not check(kind!='side',*pose), (kind,pose)
