"""Run in a native compiler shell with cmake, ninja and python available."""
from pathlib import Path
import subprocess
import sys

def run(*args):
    subprocess.run(args,check=True)

for name, enabled in (("mini","OFF"),("lv","ON")):
    path = Path("build", "pc-"+name)
    print(name, flush=True)
    run("cmake","-G","Ninja","-S",".","-B",path,"-DDESK_HOST=ON",
        "-DDESK_LVGL="+enabled,"-DCMAKE_BUILD_TYPE=Release")
    run("cmake","--build",path,"-j","12")
    run(path/"main"/("preview.exe" if sys.platform=="win32" else "preview"),"build/"+name+".raw")
run(sys.executable,"tools/preview.py")
