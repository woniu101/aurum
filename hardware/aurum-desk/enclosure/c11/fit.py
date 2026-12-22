"""Run in Autodesk Fusion. Reuse C1 shell tooling, feed the C1.1 board and ribbon."""
from pathlib import Path
import runpy
here=Path(__file__).resolve().parent
def run(context):
    common=runpy.run_path(str(here.parent/'c1'/'fit.py'),
                          init_globals={'revision':runpy.run_path(str(here/'flex.py')),
                                        'output_folder':str(here)})
    common['run'](context)

