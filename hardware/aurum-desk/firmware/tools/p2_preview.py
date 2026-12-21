"""Make an offline contact sheet from the mock controller's RAM at each activation."""
from pathlib import Path
import base64
import struct
import zlib

build = Path(__file__).resolve().parents[1] / 'build'
data = (build / 'p2.raw').read_bytes()
assert len(data) == 8 * 4000

def chunk(t, payload):
    return struct.pack('>I', len(payload)) + t + payload + struct.pack('>I', zlib.crc32(t+payload))

def screen(frame):
    raster = bytearray()
    for y in range(122):
        raster.append(0)
        for x in range(250):
            raster.append(255 if frame[(249-x)*16 + y//8] & (128 >> (y%8)) else 0)
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB',250,122,8,0,0,0,0))
           + chunk(b'IDAT', zlib.compress(raster)) + chunk(b'IEND', b''))
    return base64.b64encode(png).decode()

html = ["""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aurum Desk · P2 到货对照</title>
<style>
body{margin:32px auto;padding:0 16px;max-width:1100px;background:#141518;color:#f3f2ee;font:16px system-ui}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,410px),1fr));gap:18px}
figure{margin:0;padding:16px;background:#242628;border-radius:14px}
section{position:relative}img{width:100%;display:block;image-rendering:pixelated}
i{position:absolute;outline:2px solid #dd7100;background:#df800022}
body:has(input:not(:checked)) i{display:none}
b{color:#eac183}figcaption{margin-bottom:12px}p,label{color:#c4c6cb;line-height:1.65}
</style><h1>Aurum Desk · P2</h1>
<p>离线演示，图像来自模拟控制器像素。实际闪烁、耗时与残影需看实屏。
第 7 和 8 步内容相同，建议保持机位和光线不变，对照原来大数字的位置。</p>
<p><label><input type="checkbox" checked> 标出局刷窗口（橙色仅用于对照）</label></p><main>"""]
for i, title in enumerate(['全刷底图','相同画面 · 跳过','局刷 1','局刷 2','局刷 3','局刷 4','快刷 · 双价','全刷 · 同一双价']):
    frame = data[i*4000:(i+1)*4000]
    overlay = ''
    if 2 <= i <= 5:
        diff = [divmod(n,16) for n,(a,b) in enumerate(zip(frame,previous)) if a != b]
        rows, cols = zip(*diff)
        x,y = 249-max(rows),8*min(cols)
        w,h = max(rows)-min(rows)+1,min(122,8*(max(cols)+1))-y
        overlay = f'<i style="left:{x/250:.3%};top:{y/122:.3%};width:{w/250:.3%};height:{h/122:.3%}"></i>'
        title += f' · {w} × {h} px'
    if i in (1,7):
        assert frame == previous
    html.append(f'<figure><figcaption><b>0{i+1}</b>　{title}</figcaption><section><img alt="{title}" src="data:image/png;base64,{screen(frame)}">{overlay}</section></figure>')
    previous = frame
(build/'P2.html').write_text(''.join(html)+'</main></html>',encoding='utf8')

