from pathlib import Path
import csv,sys,html
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import c1
m=c1.layout(True,True)
bom={r['Ref']:r for r in csv.DictReader(open(here/'Rear/Desk-C1.3-ETA/assembly.csv',encoding='utf-8-sig'))}
s="""<!doctype html><meta charset="utf-8"><title>Aurum Desk C1.3 · 装配位号</title>
<style>body{margin:3vw auto;background:#f8f6ef;color:#162e30;max-width:1200px;font:16px system-ui}svg{width:100%}button{font:inherit;padding:6px 14px}g text{fill:white;text-anchor:middle;dominant-baseline:central;font-weight:bold}g:hover rect{fill:#c87e25}.Rear .rDNP,.Side .sDNP{opacity:.35} .rPAD{fill:#b58b3c}a{color:#855e17}</style>
<style>.NONE .refR37{opacity:1}.NONE :is(.refRT1,.refR3,.refR4,.refR5,.refR8,.refU3),.USB :is(.refRT1,.refJ2){opacity:.25}</style>
<body class="Rear"><select onchange="document.documentElement.className=this.value"><option value="">带 NTC</option><option value="NONE">无温检评审</option><option value="USB">纯 USB</option></select><h1>Aurum Desk　C1.3</h1><button onclick="document.body.className='Rear'">背出 J4</button> <button onclick="document.body.className='Side'">侧出 J3</button>　淡色为空焊，金色为测试点。悬停查看型号。<p>J2 的 1 脚接 BAT+，2 脚接 GND。K 为阴极，1 为一脚。JP1 断开。<a href="../Aurum-A1-BOM.html">切换采购配置</a> · <a href="README.md">装配说明</a>。</p>"""
for side in 'FB':
    s+='<h2>'+('屏幕侧' if side=='F' else '电池侧 · 翻面观察')+'</h2><svg viewBox="-30 -38 72 36">'
    k=1 if side=='F' else -1
    offset=0 if k==1 else 12
    s+=f'<path transform="translate({offset},0) scale({k},-1)" fill="#124341" d="M-27 4H26V6.7H31V7.2H38.9V18.25H31V31H16V35H-27Z"/>'
    for r,b in bom.items():
        face,x,z,angle=m.POS[r]
        if face!=side:continue
        w,h,_,off=m.LIB[m.pkg(r)][0]
        dx,dz=m.rotate(0,off,face,angle)
        size=min(w/(len(r)*.72),h*.73,1)
        col='#397570' if w<3 else '#256260'
        s+=f"""<g class="ref{r} r{b['Rear']} s{b['Side']}" transform="translate({(x+dx)*k+offset},{-z-dz}) rotate({(-angle+90)%180-90})" fill="{col}"><title>{r} · {html.escape(b['Part'])}</title><rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" stroke="#91b8a8" stroke-width=".05"/><text font-size="{size}">{r}</text></g>"""
    s+='</svg>'
assert s.count('<title>')==109
(here/'index.html').write_text(s,encoding='utf8')
