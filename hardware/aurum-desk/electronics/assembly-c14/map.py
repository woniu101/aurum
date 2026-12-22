from pathlib import Path
import csv,sys,html
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent))
import c1
import runpy
m=runpy.run_path(str(here/'build.py'))['switches'](c1.layout(True,True))
bom={r['Ref']:r for r in csv.DictReader(open(here/'Rear/Desk-C1.4-ETA/assembly.csv',encoding='utf-8-sig'))}
s="""<!doctype html><meta charset="utf-8"><title>Aurum Desk C1.4 · 装配位号</title>
<style>body{margin:3vw auto;background:#f8f6ef;color:#162e30;max-width:1200px;font:16px system-ui}svg{width:100%}button{font:inherit;padding:6px 14px}g text{fill:white;text-anchor:middle;dominant-baseline:central;font-weight:bold}g:hover rect{fill:#c87e25}.Rear .rDNP,.Side .sDNP{opacity:.35} .rPAD{fill:#b58b3c}a{color:#855e17}</style>
<style>.NONE .refR37{opacity:1}.NONE :is(.refRT1,.refR3,.refR4,.refR5,.refR8,.refU3),.USB :is(.refRT1,.refJ2){opacity:.25}</style>
<body class="Rear"><select onchange="document.documentElement.className=this.value"><option value="">带 NTC</option><option value="NONE">无温检评审</option><option value="USB">纯 USB</option></select><h1>Aurum Desk　C1.4</h1><button onclick="document.body.className='Rear'">背出 J4</button> <button onclick="document.body.className='Side'">侧出 J3</button>　淡色为空焊，金色为测试点。悬停查看型号。<p>J2 的 1 脚接 BAT+，2 脚接 GND。K 为阴极，1 为一脚。JP1 断开。<a href="../Aurum-A1-BOM.html">切换采购配置</a> · <a href="README.md">装配说明</a>。</p>"""
board=runpy.run_path(str(here/'model-audit.py'))['pcb'](here/'Rear')
pins={(row['Ref'],row['Pin']):row for row in csv.DictReader(open(here/'Rear/Desk-C1.4-ETA/pins.csv',encoding='utf-8-sig'))}
s+="""<style>.pads{display:none}.show .pads{display:block}.show .bodies{opacity:.34}.pads polygon{stroke:#113933;stroke-width:.04}.pads polygon:hover{fill:white}.pads text{pointer-events:none;fill:#142e32}</style>
<button onclick="document.documentElement.classList.toggle('show')">显示或隐藏焊盘方向</button>　橙色为 1 脚或 A1，二极管和 LED 标 K，电池标正负。悬停查看针号和网络。焊盘按外接矩形显示，孔槽以 PCB 为准。
<p>背出装 J4、R40、R41。侧出装 J3、R38、R39。<a href="fit-notes.md">查看极性和装配风险</a></p>"""
for side in 'FB':
    s+='<h2>'+('屏幕侧' if side=='F' else '电池侧 · 翻面观察')+'</h2><svg viewBox="-30 -38 72 36">'
    k=1 if side=='F' else -1
    offset=0 if k==1 else 12
    s+=f'<path transform="translate({offset},0) scale({k},-1)" fill="#124341" d="M-27 4H26V6.7H31V7.2H38.9V18.25H31V31H16V35H-27Z"/>'
    s+='<g class="bodies">'
    for r,b in bom.items():
        face,x,z,angle=m.POS[r]
        if face!=side:continue
        w,h,_,off=m.LIB[m.pkg(r)][0]
        dx,dz=m.rotate(0,off,face,angle)
        size=min(w/(len(r)*.72),h*.73,1)
        col='#397570' if w<3 else '#256260'
        s+=f"""<g class="ref{r} r{b['Rear']} s{b['Side']}" transform="translate({(x+dx)*k+offset},{-z-dz}) rotate({(-angle+90)%180-90})" fill="{col}"><title>{r} · {html.escape(b['Part'])}</title><rect x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" stroke="#91b8a8" stroke-width=".05"/><text font-size="{size}">{r}</text></g>"""
    s+='</g><g class="pads">'
    for r,(face,items) in board.items():
        if face!=side or not r.startswith(('U','J','D','Q','LED','SW','RT')):continue
        b=bom[r]
        s+=f"""<g class="r{b['Rear']} s{b['Side']}">"""
        for n,p in items:
            info=pins.get((r,n),{})
            tip=f"{r}.{n}  {info.get('Function','')}  {info.get('Net','')}"
            highlight=n in ('1','A1') and r not in ('D5','RT1','JP1','SW1','SW2','SW3')
            tag=('K' if r[0] in 'DL' else n) if highlight else ''
            if r=='J2':tag={'1':'+','2':'−'}.get(n,'')
            xy=' '.join(f'{k*x+offset:.4f},{-y:.4f}' for x,y in p.exterior.coords)
            color='#ff8858' if highlight else '#f4d497'
            s+=f'<polygon points="{xy}" fill="{color}"><title>{html.escape(tip)}</title></polygon>'
            if tag:s+=f'<text x="{k*p.centroid.x+offset}" y="{-p.centroid.y}" font-size=".31">{tag}</text>'
        s+='</g>'
    s+='</g></svg>'
assert s.count('<polygon ')>150
(here/'index.html').write_text(s,encoding='utf8')
