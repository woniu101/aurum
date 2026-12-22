"""Create an offline check sheet with actual pad flashes, outline and drills. No user data."""
from pathlib import Path
import zipfile,re,math,html
root=Path(__file__).resolve().parents[1]
z=zipfile.ZipFile(next((root/'01-PCB').glob('*.zip')))
def layer(ext):
    return z.read(next(n for n in z.namelist() if n.endswith(ext))).decode()
def view(side):
    s=layer(side)
    shapes={a:(b,list(map(float,c.split('X')))) for a,b,c in re.findall(r'%ADD(\d+)(\w+),([.\dX]+)\*%',s)}
    xy=[(int(x)/1e5,int(y)/1e5) for x,y in re.findall(r'G01X(-?\d+)Y(-?\d+)D0[12]',layer('GKO'))]
    transform='translate(28,36) scale(1,-1)' if side=='GTL' else 'translate(39.9,36) scale(-1,-1)'
    parts=[f'<svg viewBox="0 0 67.9 33" width="67.9mm" height="33mm"><g transform="{transform}">']
    parts.append('<polygon points="'+' '.join(f'{x},{y}' for x,y in xy)+'" stroke="#142f31" stroke-width=".1" fill="white"/>')
    count=0
    for l in s.split('G04 Pad Start')[1].split('G04 Pad End')[0].splitlines():
        if l.startswith('G54D'):shape,dim=shapes[l[4:-1]]
        if not l.endswith('D03*'):continue
        count+=1
        x,y=[int(q)/1e5 for q in re.findall(r'[XY](-?\d+)',l)]
        w=dim[0];h=dim[1] if len(dim)>1 else w
        a=dim[2] if shape=='Rect' else 0
        r=min(w,h)/2 if shape in ('C','O') else 0
        parts.append(f'<rect transform="translate({x},{y}) rotate({a})" x="{-w/2}" y="{-h/2}" width="{w}" height="{h}" rx="{r}" fill="#64757e"/>')
    assert count==(259 if side=='GTL' else 122)
    for n in ('Drill_PTH_Through.DRL','Drill_NPTH_Through.DRL'):
        for l in z.read(n).decode().splitlines():
            if l.startswith('T') and 'C' in l:continue
            if l.startswith('T'):d={'T01':.75,'T02':.85}[l] if 'NPTH' in n else {'T01':.30,'T02':.50,'T03':.60}[l]
            if not l.startswith('X') or d==.30:continue
            nums=list(map(float,re.findall(r'[XY](-?[\d.]+)',l)))
            x,y=nums[:2];u,v=nums[-2:]
            for c,w in [('#243c40',d+.05),('#ffffff',d-.05)]:
                parts.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{c}" stroke-linecap="round" stroke-width="{w}"/>')
    return ''.join(parts)+'</g></svg>'
items=[
('投板前 · J1','屏尾与下接座','优信二代 24P，间距 0.50，扣上高度约 2.0。量屏尾宽 12.50、厚 0.30±0.03、座净宽 12.52±0.05。比对两端脚和固定片。','尾宽 / 厚 / 座宽'),
('投板前 · J1','实际插深与接触','断电开锁，金手指朝 PCB，核 1 脚，轻插至止挡再锁。量尾端到座口的长度、触指长约 3.66、外伸 14.30±0.30。2.10 为模型值。','插深 / 触指 / 外伸 / 锁扣'),
('投板前 · U2','AP5056 散热片','量底部裸片，板盘 3.30 × 2.41。EP 按 ChatX 接地，核 3 脚、底盘焊接及温升。JP1 断开，先测 USB 冷插。','裸片长宽 / 焊接'),
('投板前 · J4','背出立插 USB-C','安装面至口沿 10.00。两排间距 1.40，16 脚截面约 0.28 × 0.25。鱼叉四槽中心距 4.00 × 3.86，槽 1.60 × 0.50，量叉脚宽厚及圆角。','高度 / 叉宽厚 / 中心距'),
('投板前 · SW1/2','两个侧按','柱径 0.50，柱距 1.70，孔径 0.75。按柄宽 2.00、厚 0.90、凸出 1.30，估计行程 0.25。对纸样看定位柱与触点。','柱距 / 柄宽厚 / 凸出 / 行程'),
('投板前 · SW4','电源拨动','两档 7 脚，柱距 3.00，孔径 0.85，柄宽 1.30、伸出 1.50、两档中心距约 1.70。断电确认公共脚。','柱距 / 柄宽 / 高 / 行程'),
('投板前 · SW3/J2','隐藏按键与电池座','SW3 按 3 × 4、总高 2.0 双脚，焊盘中心距 4.10。J2 卧贴 2P，间距 1.25，含插头比较占位，核实下方 1 脚 BAT+。','SW3 高 / J2 配合与极性'),
('送印前 · 屏','玻璃与排线','玻璃 59.20 × 29.20 × 1.00。排线距上边 8.15±0.30。玻璃边至起弯直段 1.0–1.5。不可为迁就模型少插或折硬弯。','长宽厚 / 尾偏位'),
('送印前 · USB','常用数据线','插头包胶按 13.5 × 8.0、圆角 2.75。量金属头前伸长度，插到底看包胶与母座口面关系，正反均需到位。','包胶宽高 / 前伸 / 间隙'),
('送印前 · BT1','成品电池','带保护板和胶带最大包络按 36 × 25 × 6，核引线出口、插头和胶厚。壳内名义后隙 0.60，禁止压紧软包。','长宽厚 / 胶厚 / 出线'),
('送印前 · RT1','薄膜 NTC','10 kΩ B3950，探头占位 5 × 11.8，含胶厚 0.70，软线外径 0.50，焊点高 0.80。量可弯引线及实际薄膜长度。','长宽厚 / 线径 / 可弯长度'),
('送印前 · M2','两螺母两螺丝','螺母对边约 4、厚 1.60，测对角。螺丝头下 8，头径 3.8、头高 2。成品槽高须大于对边、小于对角。','对边 / 对角 / 厚 / 头下长'),
('到件后 · 空壳','装配与手感','测槽高 4.24、轴向槽宽 1.95，试防转、防脱和螺丝顶底。核 U 槽宽 2.80、深 0.60、拨叉开口 2.10，测回弹及两档通断。','槽高 / 槽宽 / 按键与拨动')]
head="""<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>Aurum · 首样测量单</title>
<style>@page{size:A4;margin:11mm}*{box-sizing:border-box}body{max-width:188mm;margin:16px auto;color:#1d343a;font:14px/1.5 "Microsoft Yahei",sans-serif}h1{font-size:24px;margin:0}h1 span,b{color:#906029}p{margin:6px 0}.views{display:flex;justify-content:space-around;text-align:center;font-weight:bold;margin:10px 0}.views svg{display:block;margin:4px auto}.scale{display:flex;align-items:center;gap:10px}table{width:100%;border-collapse:collapse;margin-top:9px}th,td{padding:6px 5px;border-bottom:1px solid #bfc9ca;text-align:left}tr{break-inside:avoid}th{background:#eaf0ef}td:first-child{width:22%}td:last-child{width:27%}small{display:block;color:#86612c}textarea{font:inherit;resize:vertical;width:100%;min-height:44px;border:1px solid #b9c9c9}button{padding:6px 12px;cursor:pointer}output{display:none;white-space:pre-wrap;overflow-wrap:anywhere}@media print{body{margin:0;font-size:9pt;line-height:1.27}h1{font-size:15pt}button,textarea{display:none}output{display:block;min-height:7mm}th,td{padding:1.3mm 1mm}.views{margin:3mm 0}}</style>
<h1><span>AURUM / DESK　</span>首样测量单　C1.4 + C1.9</h1>
<p>单位 mm。尺寸是核对基准，请填写实测值。A4 纵向、实际大小 100%、关闭页眉页脚，先量标尺。纸样供比对焊盘和孔位，不能验证插接公差。页面不联网，请打印或另存记录。</p>
<div class="scale"><svg width="52mm" height="5mm" viewBox="0 0 52 5"><path d="M1 0V5M1 2.5H51M51 0V5" stroke="black" stroke-width=".15"/></svg>50.00 mm　两端线中心距　<button onclick="print()">打印测量单</button></div>"""
body=head+'<div class="views"><div>屏幕侧 · J1 在左'+view('GTL')+'</div><div>电池侧 · J4 在左'+view('GBL')+'</div></div><table><tr><th>阶段和位号</th><th>名义尺寸与检查方法</th><th>实测值或结论</th></tr>'
for a,b,c,d in items:
    body+=f'<tr><td><small>{a}</small>{b}</td><td>{c}</td><td><textarea aria-label="{b}" rows="2" placeholder="{d}" oninput="this.nextElementSibling.textContent=this.value"></textarea><output></output></td></tr>'
(root/'measure.html').write_text(body+'</table><p>仅作内部检查，勿作为生产文件上传。焊盘和板框取自本次 Gerber，省略走线、过孔和丝印。</p></html>',encoding='utf8')
