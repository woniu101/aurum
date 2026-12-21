"""Bounded P9 USB test. The camera records only the panel crop, without audio."""
import argparse
import re
from pathlib import Path
import subprocess
import time
from serial.tools.list_ports import comports
from p3_wifi import open_board

def run(port, camera, crop, out, pages=False):
    dest=out
    ports = [p for p in comports() if p.device == port and p.vid == 0x303A
             and p.pid == 0x1001 and p.serial_number]
    if len(ports) != 1:
        raise SystemExit("Select the SuperMini USB Serial/JTAG port")
    dest.mkdir(parents=True, exist_ok=False)
    with open_board(port, ports[0].serial_number) as link, (dest/"trace.txt").open(
        "w", encoding="utf-8", buffering=1) as log, (dest/"camera.log").open("w") as err:
        start = time.monotonic()

        def capture_until(end, process=None):
            while time.monotonic() < end:
                if process and process.poll() is not None:
                    raise RuntimeError("Camera stopped")
                line = link.readline().decode("utf-8","ignore").strip()
                if any(k in line for k in ("p9: bench ", "p9: poll ", "p9: display=", "p4: FULL",
                        "p4: PART", "p4: SKIP", "p5: sku=", "refresh ready", "quote rejected",
                        "automatic updates paused", "panel error", "timeout, BUSY", "p7: boot slot=",
                        "p5: status mode=", "p4: idle:", "p6: supply transition",
                        "p4: action=", "p4: mode saved=", "p4: GPIO event=")):
                    print(f"{time.monotonic()-start:.3f} {line}", file=log)
                    if "panel error" in line or "p7: boot slot=" in line:
                        raise RuntimeError("Panel error or unexpected reboot")

        link.reset_input_buffer()
        link.write(b"\nSTATUS\n")
        capture_until(start+2)
        if "setup=0 ip=1 clock=1" not in (dest/"trace.txt").read_text(encoding="utf-8"):
            raise SystemExit("Need a connected desk with no active setup")
        if pages and "status mode=0 setup=0" not in (dest/"trace.txt").read_text(encoding="utf-8"):
            raise SystemExit("Page sequence starts and ends in overview, disable rotation first")
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow", "-rtbufsize",
               "64M", "-i", "video="+camera, "-t", "910", "-an", "-vf",
               "crop="+crop+",transpose=2,fps=12", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "15", "-pix_fmt", "yuv420p", "-g", "24", "-sc_threshold","0",
               "-f","segment","-segment_time","60","-reset_timestamps","1",str(dest/"cam%02d.mp4")]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=err) as rec:
            try:
                limit=time.monotonic()+12
                while not (dest/"cam00.mp4").exists() and time.monotonic()<limit:
                    capture_until(time.monotonic()+0.15,rec)
                if not (dest/"cam00.mp4").exists():
                    raise RuntimeError("Camera did not start")
                tick=time.monotonic()
                print(f"{tick-start:.3f} START",file=log)
                link.write(b"LIVE2\n")
                capture_until(tick+3,rec)
                if "bench poll=2 saved=5" not in (dest/"trace.txt").read_text(encoding="utf-8"):
                    raise RuntimeError("Could not verify temporary rate and saved 5s setting")
                if pages:
                    for offset,count in [(12,1),(16,1),(20,1),(24,1),(39,2),(43,2)]:
                        capture_until(tick+offset,rec)
                        for _ in range(count):
                            link.write(b"MODE\n")
                            time.sleep(.08)
                    capture_until(tick+47,rec)
                    link.write(b"STATUS\n")
                capture_until(tick+900,rec)
            finally:
                link.write(b"STOP2\nSTATUS\n")
                print(f"{time.monotonic()-start:.3f} STOP",file=log)
                if rec.poll() is None:
                    rec.stdin.write(b"q\n")
                    rec.stdin.flush()
                capture_until(time.monotonic()+3)
                if pages:
                    tail=(dest/"trace.txt").read_text(encoding="utf-8").split(" STOP\n")[-1]
                    status=re.search(r"status mode=(\d) setup=0",tail)
                    if not status:
                        raise RuntimeError("Could not verify final page")
                    if int(status[1]):
                        link.write(b"MODE\n"*(4-int(status[1]))+b"STATUS\n")
                        capture_until(time.monotonic()+4)
                        if "status mode=0 setup=0" not in (dest/"trace.txt").read_text(
                                encoding="utf-8").split(" STOP\n")[-1]:
                            raise RuntimeError("Overview restore failed")
        if "bench poll=5 saved=5" not in (dest/"trace.txt").read_text(encoding="utf-8"):
            raise RuntimeError("Check restored poll rate")
        print("Saved rate restored. Checking conservative display group.",flush=True)
        for _ in range(90):
            capture_until(time.monotonic()+1)
            tail=(dest/"trace.txt").read_text(encoding="utf-8").split(" STOP\n")[-1]
            if "automatic updates paused 180s" in tail:
                print("Rest period observed")
                return
        print("No rest yet. Continue observing with check_p9_rest.py.")

if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--port",required=True)
    ap.add_argument("--camera",required=True)
    ap.add_argument("--crop",required=True,help="width:height:x:y")
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--pages",action="store_true",help="test USB MODE with rotation disabled")
    run(**vars(ap.parse_args()))
