"""Extract the verified LVGL 9.6.0 EIM archive into ignored build storage."""
import hashlib
import os
from pathlib import Path
import sys
import zipfile

if len(sys.argv)>1:
    archive = Path(sys.argv[1])
else:
    tools = Path(os.environ.get("IDF_TOOLS_PATH",Path.home()/".espressif"))
    archive = tools/"components/lvgl/lvgl/9.6.0/lvgl__lvgl-v9.6.0.zip"
if not archive.exists():
    sys.exit("Run in the EIM environment or supply the LVGL 9.6.0 archive path")
if hashlib.sha256(archive.read_bytes()).hexdigest() != "a4650c0e1729e3c43f2ef15c20b82ca94b7c44e0f7efb2a6fecfcc347b1be54b":
    sys.exit("Unexpected LVGL archive checksum")
with zipfile.ZipFile(archive) as z:
    for name in z.namelist():
        if "/" not in name or name.startswith(("src/","include/")):
            z.extract(name,"build/lvgl")
print("LVGL 9.6.0 ready")
