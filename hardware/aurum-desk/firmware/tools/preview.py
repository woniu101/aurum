"""Compare C renderer dumps and package them for offline inspection."""
import base64
from pathlib import Path
import struct
import zlib

def chunk(kind, payload):
    return (struct.pack(">I", len(payload)) + kind + payload +
            struct.pack(">I", zlib.crc32(kind + payload)))

def sheet(data, cases):
    lines = bytearray()
    for case in cases:
        for y in range(138):
            row = bytearray()
            for mode in range(4):
                offset = ((mode*7+case)*122+y-8)*32
                row.extend([48]*8)
                if 8 <= y < 130:
                    row.extend(20 if data[offset+x//8] & (128 >> (x%8)) else 240 for x in range(250))
                else:
                    row.extend([48]*250)
                row.extend([48]*8)
            lines.append(0)
            lines.extend(row)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b'IHDR',struct.pack(">2I5B",1064,len(cases)*138,8,0,0,0,0))
            + chunk(b'IDAT',zlib.compress(lines))+chunk(b'IEND',b''))

root = Path("build")
a,b = [(root/f"{name}.raw").read_bytes() for name in ("mini","lv")]
if len(a)!=28*3904 or len(a)!=len(b):
    raise ValueError("Expected 28 complete frames per renderer")
(root/"cases.png").write_bytes(sheet(a,range(7)))
(root/"layouts.png").write_bytes(sheet(a,[0]))
if a!=b:
    raise ValueError(f"{sum((x^y).bit_count() for x,y in zip(a,b))} pixels differ")
print("28 frames identical")
template = Path("tools/index.html").read_text(encoding="utf-8-sig")
(root/"Aurum-Desk.html").write_text(template.replace("@FRAMES@",base64.b64encode(a).decode()),encoding="utf8")
