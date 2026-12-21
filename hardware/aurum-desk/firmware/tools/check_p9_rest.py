"""Observe one complete daily protection interval after check_p9_live.py.

Run with the same arguments (without --pages) during or after the live test.
Wait for STOP2 and release of the serial port. Never change device settings.
"""
import argparse
from pathlib import Path
import re
import subprocess
import time

from serial import SerialException
from serial.tools.list_ports import comports
from p3_wifi import open_board


def observe(port, camera, crop, out):
    trace = out / "trace.txt"
    daily = out / "daily.txt"
    deadline = time.monotonic() + 1030
    while time.monotonic() < deadline:
        tail = trace.read_text(encoding="utf-8").partition(" STOP\n")[2]
        if "bench poll=5 saved=5" in tail:
            break
        time.sleep(1)
    else:
        raise RuntimeError("No confirmed return to 5 seconds")

    ports = [p for p in comports() if p.device == port and p.vid == 0x303A
             and p.pid == 0x1001 and p.serial_number]
    if len(ports) != 1:
        raise RuntimeError("SuperMini USB port unavailable")
    deadline = time.monotonic() + 105
    while True:
        try:
            link = open_board(port, ports[0].serial_number)
            break
        except SerialException:
            if time.monotonic() >= deadline:
                raise
            time.sleep(.5)

    with link, daily.open("x", encoding="utf-8", buffering=1) as log:
        tail = trace.read_text(encoding="utf-8").partition(" STOP\n")[2]
        pause = re.search(r"I \((\d+)\) p4: automatic updates paused 180s", tail)
        paused = int(pause[1]) if pause else None
        print("Prior pause tick", paused, file=log)
        cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-f", "dshow",
               "-rtbufsize", "64M", "-i", "video="+camera, "-t", "330", "-an",
               "-vf", "crop="+crop+",transpose=2,fps=12", "-c:v", "libx264",
               "-preset", "veryfast", "-crf", "15", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", "-n", str(out/"daily.mp4")]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as rec:
            start = time.monotonic()
            end = start + 320
            link.write(b"\nSTATUS\n")
            try:
                while time.monotonic() < end:
                    if rec.poll() is not None:
                        raise RuntimeError("Camera stopped")
                    line = link.readline().decode("utf-8","ignore").strip()
                    event = re.match(r"I \((\d+)\)", line)
                    if not any(k in line for k in ("p4: automatic updates", "p4: idle:",
                               "p4: PART", "p4: FULL", "p9: display=", "p5: status mode=",
                               "p5: sku=", "panel error", "timeout, BUSY", "p7: boot slot=")):
                        continue
                    print(f"{time.monotonic()-start:.3f} {line}",file=log)
                    if any(k in line for k in ("panel error", "timeout, BUSY", "p7: boot slot=")):
                        raise RuntimeError("Unexpected reboot or panel error")
                    if event and "automatic updates paused" in line:
                        paused = int(event[1])
                    if event and paused and ("p4: PART" in line or "p4: FULL" in line):
                        elapsed = int(event[1])-paused
                        duration = int(re.search(r" ms=(\d+)", line)[1])
                        print("Daily wait before update (ms)", elapsed-duration,flush=True)
                        if elapsed-duration < 179990:
                            raise RuntimeError("Display updated during protection")
                        time.sleep(4)
                        break
                else:
                    raise RuntimeError("No completed daily rest/wake in observer window")
            finally:
                if rec.poll() is None:
                    rec.stdin.write(b"q\n")
                    rec.stdin.flush()
        if rec.returncode:
            raise RuntimeError("Recording failed")
        text = daily.read_text(encoding="utf-8")
        if "status mode=0 setup=0 ip=1 clock=1" not in text:
            raise RuntimeError("Check daily profile and network")
        print("Restored overview, wake partial observed:",
              bool(re.search(r"display=PART .*live=0 resume=1 ", text)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True)
    parser.add_argument("--camera", required=True)
    parser.add_argument("--crop", required=True)
    parser.add_argument("--out", type=Path, required=True)
    observe(**vars(parser.parse_args()))
