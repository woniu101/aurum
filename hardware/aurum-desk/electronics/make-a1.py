"""Rebuild the A1 review schematic in an empty directory. Python 3.9+."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('output', nargs='?', type=Path)
parser.add_argument('--eta', action='store_true', help='build independent ETA3409S2F trial')
parser.add_argument('--c1',action='store_true',help='C1 dual footprint ETA review')
parser.add_argument('--side12',action='store_true')
parser.add_argument('--c12',action='store_true')
parser.add_argument('--c11',action='store_true')
args = parser.parse_args()
side_only = args.side12
c12 = args.c12 or side_only
c11 = args.c11 or c12
c1 = args.c1 or c11
if c1: args.eta=True
eta = args.eta
NAME = 'Aurum-Desk-A1-ETA' if eta else 'Aurum-Desk-A1'
if c1: NAME='Desk-C1.2-Side-ETA' if side_only else 'Desk-C1.2-ETA' if c12 else 'Desk-C1.1-ETA' if c11 else 'Desk-C1-ETA'
TIME = 1797379200000
INDEX = dict(source='', version=str(TIME), updateTime=TIME)
BOM = {}
table = (ROOT / 'Aurum-A1-BOM.html').read_text(encoding='utf8')
for line in table.split('type="text/plain">')[1].split('</script>')[0].splitlines()[1:]:
    row = line.split('|')
    approved = c12 and not side_only
    # Keep legacy ETA netlists reproducible. C1.4 applies its charger ECO in assembly-c14/build.py.
    if eta and row[1]=='C17 C18 C19 C21 C22':
        row[1]='C17 C18 C19 C22'
        BOM['C21']=['CL10A475KA8NQNC','0603','C69335','1'] if approved else ['CL10A475KO8NNNC','0603','C19666','1']
    if len(row) == 12 and row[11] not in ('A', '36', 'ETA' if eta else 'FP', 'Side',
                                         'NTC10' if approved else 'NTC20', 'ETA25' if approved else ''):
        continue
    if row[1] in ('Q5','R37'): continue  # C1 adds these separately.
    for ref in row[1].split():
        if ref in ('R35','R36','R38','R39'): continue
        assert ref not in BOM
        BOM[ref] = row[2:6]


if c1:
    import c1 as revision
    BOM.update(revision.EXTRA)
    if side_only:
        for ref in revision.OMIT_SIDE: del BOM[ref]
        BOM['J3']=(*BOM['J3'][:3],'1')
    elif c12:BOM['J4']=(revision.YX_PART,revision.YX,'VERIFY','1')

def uid(key):
    return hashlib.sha256((NAME + '/' + key).encode()).hexdigest()[:16]


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(',', ':'))


board, sch = uid('board'), uid('schematic')
sheets, pins, parts = {}, {}, {}
font = dict(rotation=0, color=None, fillColor=None, fontFamily=None, fontSize=10,
            strikeout=False, underline=False, italic=False, fontWeight=False,
            align='LEFT_MIDDLE')
style = dict(strokeColor=None, strokeStyle='SOLID', fillColor=None,
             strokeWidth=1, fillStyle='NONE')


class Doc:
    def __init__(self, kind, key, **meta):
        head = dict(docType=kind, client=uid('client'), uuid=key, updateTime=TIME,
                    version=str(TIME), editVersion='2.3.0', user={})
        self.lines = ['{"type":"DOCHEAD"}||' + dump(head) + '|']
        self.key = key
        self.part = ''
        self.add('META', 'META', source='', **meta)

    def add(self, kind, ident='', **fields):
        n = len(self.lines)
        ident = ident or uid(self.key + str(n))
        if self.part:
            fields.update(partId=self.part, groupId='', locked=False)
        if kind not in ('META', 'PART', 'CANVAS', 'LINE'):
            fields['zIndex'] = n
        self.lines.append(dump(dict(type=kind, ticket=n, id=ident)) + '||' + dump(fields) + '|')
        return ident

    def attr(self, parent, key, value, x=None, y=None, align='LEFT_MIDDLE', size=10):
        self.add('ATTR', parentId=parent, key=key, value=value, keyVisible=False,
                 valueVisible=x is not None, x=x, y=y,
                 **dict(font, align=align, fontSize=size))

    def text(self, x, y, s, size=13, color='#175874'):
        self.add('TEXT', x=x, y=y, value=s, locked=False,
                 **dict(font, fontSize=size, color=color, fontWeight=size >= 15))

    def poly(self, *points):
        self.add('POLY', points=[dict(x=x, y=y) for x, y in points], closed=False, **style)

    def rect(self, x, y, w, h):
        self.add('RECT', locked=False, dotX1=x, dotY1=y, dotX2=x+w, dotY2=y+h, radiusX=0,
                 radiusY=0, rotation=0, **style)


class Page(Doc):
    def __init__(self, name, title, warning):
        n = len(sheets)+1
        title_id = f'{n:02d}-{name}'
        key = uid(title_id)
        sheets[key] = dict(uuid=key, title=title_id, schematic_uuid=sch, zIndex=n, **INDEX)
        super().__init__('SCH_PAGE', key, title=title_id, schematic=sch, zIndex=n)
        self.add('CANVAS', 'CANVAS', originX=0, originY=0)
        self.title = title_id
        self.lib = []
        self.rect(10, 10, 1380, 880)
        version = 'C1.2 SIDE' if side_only else 'C1.2 ETA' if c12 else 'C1.1 ETA' if c11 else 'C1 ETA' if c1 else ('A1 ETA' if eta else 'A1')
        self.text(40, 45, f'AURUM   /   DESK     •     {version}       {n:02d}    {title}', 23)
        self.text(1110, 45, 'REVIEW ONLY     /     0' + str(n) + ('   of   07' if c1 else '   of   06'), 15, '#AC4622')
        self.text(40, 850, warning, 14, '#AC4622')
        self.text(1160, 850, '2026.12   /   DRAFT', 13)

    def connect(self, x, y, net, direction):
        wid = self.add('WIRE')
        end = x + 40*direction
        self.add('LINE', startX=x, startY=y, endX=end, endY=y, lineGroup=wid, **style)
        self.attr(wid, 'NET', net, end, y, 'LEFT_MIDDLE' if direction > 0 else 'RIGHT_MIDDLE')

    def place(self, ref, x, y, value, rows, width=180, step=30, shape='block'):
        """rows in pin order. Each entry is name/net or number/name/net."""
        assert ref not in parts, ref
        mpn, package, code, qty = BOM[ref] if not ref.startswith('TP') else ('Test pad', 'TBD', '', '0')
        parts[ref] = self.title
        prefix = ref.rstrip('0123456789') + '?'
        # Keep terminals and wire ends on the native 10-unit grid.
        x, y = round(x/10)*10, round(y/10)*10
        unconnected = []
        sid, did = uid('symbol/'+ref), uid('device/'+ref)
        symbol = Doc('SYMBOL', sid, title=ref+' '+value, description='', tags=[], docType=2)
        symbol.add('CANVAS', 'CANVAS', originX=0, originY=0)
        pid = 'pid'+uid(ref)[:14]
        data = [s.split('/') for s in rows.split()]
        count = (len(data)+1)//2
        grid = 20 if count % 2 == 0 else 10
        step = grid * round(step/grid)
        w = width//2 if shape == 'block' else 10
        h = (count-1)*step//2 + 20 if shape == 'block' else 8
        symbol.add('PART', pid, BBOX=[-w, -h, w, h], title='')
        symbol.part = pid
        poly = symbol.poly
        if shape == 'C':
            for a in (-1, 1):
                poly((a*10, 0), (a*3, 0))
                poly((a*3, -9), (a*3, 9))
        elif shape in ('D', 'LED'):
            # pin 1 K, pin 2 A. K at left, A at right.
            poly((-10, 0), (-7, 0))
            poly((-7, -8), (-7, 8))
            poly((-7, 0), (7, 8), (7, -8), (-7, 0))
            poly((7, 0), (10, 0))
            if shape == 'LED':
                for a in (-2, 4):
                    poly((a, -7), (a-5, -12), (a-2, -11))
        elif shape in ('SW', 'JP'):
            poly((-10, 0), (-7, 0), (6, 7)) if shape == 'SW' else poly((-10, 0), (-5, 0))
            poly((7, 0), (10, 0))
        elif shape == 'L':
            poly((-10, 0), (-7, 6), (-4, 0), (0, 6), (4, 0), (7, 6), (10, 0))
        elif shape == 'TP':
            symbol.rect(-10, -4, 8, 8)
        else:
            symbol.rect(-w, -h, 2*w, 2*h)
            if shape == 'F':
                poly((-10, 0), (10, 0))
        for index, fields in enumerate(data):
            num = fields[0] if len(fields) == 3 else str(index+1)
            name, net = fields[-2:]
            side = -1 if index < count else 1
            px = side*(w+10)
            py = 20-h+(index % count)*step if shape == 'block' else 0
            p = symbol.add('PIN', display=True, x=px, y=py, length=10,
                           rotation=0 if side < 0 else 180, color=None, pinShape='NONE')
            symbol.attr(p, 'Pin Name', name)
            symbol.attr(p, 'Pin Number', num)
            symbol.attr(p, 'Pin Type', 'Undefined')
            if shape == 'block':
                label = f'{num}   {name}' if side < 0 else f'{name}   {num}'
                symbol.add('TEXT', x=side*(w-7), y=py, value=label,
                           **dict(font, align='LEFT_MIDDLE' if side < 0 else 'RIGHT_MIDDLE'))
            assert (ref, num) not in pins
            pins[ref, num] = (net, name)
            if net == '-':
                unconnected.append((p, x+px, y+py))
            else:
                self.connect(x+px, y+py, net, side)
        symbol.attr('', 'Designator', prefix)
        symbol.attr('', 'Name', value)
        attrs = {'Symbol': sid, 'Name': value, 'Designator': prefix, 'Manufacturer Part': mpn,
                 'Package candidate': package, 'Add into BOM': 'no' if qty == '0' or (c1 and not side_only and ref=='J3') else 'yes',
                 'Convert to PCB': 'yes', 'Assembly': revision.STATUS[ref] if c1 and ref in revision.STATUS else 'DNP' if ref in ('C23','C24','C25') else
                 'OPEN' if ref == 'JP1' else 'Review'}
        if re.fullmatch('C[0-9]+', code):
            attrs['Candidate LCSC'] = code
        dev = Doc('DEVICE', did, title=ref+' '+value, attributes=attrs, tags=[], images=[])
        self.lib.extend([symbol, dev])
        cid = self.add('COMPONENT', partId=pid, x=x, y=y, rotation=0, isMirror=False,
                       attrs=dict(Footprints='[]', Devices='[]', Symbols='[]', pinClass={},
                                  differentialPairClass={}))
        for pin, xp, yp in unconnected:
            self.attr(cid+'-'+pin, 'NO_CONNECT', 'yes', xp, yp, 'LEFT_BOTTOM')
        self.attr(cid, 'Symbol', sid)
        self.attr(cid, 'Device', did)
        self.attr(cid, 'Unique ID', 'gge'+uid(ref))
        self.attr(cid, 'Designator', ref, x, y-h-13, 'CENTER_MIDDLE', 12)
        self.attr(cid, 'Name', value, x, y+h+13, 'CENTER_MIDDLE', 11)

    def bank(self, x, y, items, spacing=85):
        for i, item in enumerate(items):
            ref, val, a, b = item.split()
            shape = ref.rstrip('0123456789')
            if ref == 'D5':
                self.place(ref, x, y+i*spacing, val, 'IO/'+a+' IO/'+b, 140)
                continue
            pair = 'K/'+b+' A/'+a if shape in ('D', 'LED') else '1/'+a+' 2/'+b
            self.place(ref, x, y+i*spacing, val, pair, shape=shape)

    def save(self):
        path = out / 'sch' / 'Desk' / (self.title+'.esch2')
        lines = [l for doc in self.lib+[self] for l in doc.lines]
        path.write_bytes(('\n'.join(lines)+'\n').encode('utf8'))


out = args.output or ROOT / 'build' / NAME
(out / 'sch' / 'Desk').mkdir(parents=True, exist_ok=False)

p = Page('Core', '主控与启动   /   ESP32-C3', '下载时保持 IO8 高、IO9 低并复位。外接 UART 前拆 R32、R33。请勿按此稿投板。')
p.text(50, 100, '01    板载天线模组   /   A', 16)
p.text(635, 100, '02    启动与复位', 16)
p.text(1010, 100, '03    分路测流与串口隔离', 16)
u1 = ['GND/GND' if i in (1, 2, 11, 14) or i >= 36 else 'NC/-' for i in range(1, 54)]
for num, entry in {
    3:'3V3/MCU_3V3', 5:'IO2/EPD_CS_N', 6:'IO3/USB_IN_N' if c1 else 'IO3/KEY_PAIR', 8:'EN/EN',
    12:'IO0/KEY_MODE', 13:'IO1/KEY_SYNC', 16:'IO10/EPD_RST_N',
    18:'IO4/BAT_ADC', 19:'IO5/BAT_SENSE_EN', 20:'IO6/EPD_SCLK',
    21:'IO7/EPD_MOSI', 22:'IO8/STRAP8', 23:'IO9/BOOT_N', 26:'IO18/USB_DM',
    27:'IO19/USB_DP', 30:'IO20_RX/RXD0', 31:'IO21_TX/TXD0'
}.items():
    u1[num-1] = entry
p.place('U1', 300, 470, BOM['U1'][0], ' '.join(u1), 240, 20)
p.bank(795, 180, ['R9 10k MCU_3V3 EN', 'C20 1u EN GND', 'R10 10k MCU_3V3 EPD_CS_N',
                  'R11 10k MCU_3V3 STRAP8', 'R12 10k MCU_3V3 BOOT_N',
                  'R16 10k MCU_3V3 EPD_RST_N'], 100)
p.bank(1180, 180, ['R30 0R 3V3 MCU_3V3', 'R31 0R 3V3 EPD_3V3', 'C13 100n MCU_3V3 GND',
                   'C17 10u MCU_3V3 GND', 'R32 0R RXD0 EPD_BUSY', 'R33 0R TXD0 EPD_DC'], 100)
p.text(640, 780, 'IO2 是绑带脚。检查启动日志期间 CS 保持高电平，避免误写屏幕。')
p.save()

p = Page('USB', 'USB-C 下载与保护   /   USB Serial-JTAG', 'J3 按 USB-C 逻辑脚位绘制。需核实焊盘合并、外壳固定脚和实际封装。电脑 USB 调试时保持 JP1 断开。')
p.text(50, 110, '01    USB 2.0   /   受电端', 16)
p.text(570, 110, '02    数据线防护与终端', 16)
p.text(1030, 110, '03    供电与 CC', 16)
usb_pins = ('A1/GND/GND A4/VBUS/VBUS A5/CC1/CC1 A6/DP/USB_P A7/DM/USB_M '
        'A8/SBU1/- A9/VBUS/VBUS A12/GND/GND B1/GND/GND B4/VBUS/VBUS B5/CC2/CC2 B6/DP/USB_P '
        'B7/DM/USB_M B8/SBU2/- B9/VBUS/VBUS B12/GND/GND')
p.place('J3',270,380,'Type-C 16P',usb_pins.replace('USB_', 'SIDE_') if c1 and not side_only else usb_pins,220,40)
p.place('U5', 750, 260, 'USBLC6-2SC6', 'IO1/USB_M GND/GND IO2/USB_P IO2/USB_P VBUS/VBUS IO1/USB_M')
p.bank(750, 430, ['R28 22R USB_M USB_DM', 'R29 22R USB_P USB_DP',
                  'C23 DNP USB_DM GND', 'C24 DNP USB_DP GND'], 100)
p.bank(1180, 215, ['F1 PTC_1.1A VBUS IN5', 'D5 PESD5V0S1BA VBUS GND',
                   'R25 5.1k CC1 GND', 'R26 5.1k CC2 GND'], 135)
p.text(65, 670, 'IO18   /   USB_DM     →     D−')
p.text(65, 705, 'IO19   /   USB_DP      →     D+')
p.text(65,755,'侧出 J3 与背出 J4 二选一，见 07。' if c1 and not side_only else 'U5、D5 靠 J3。R28、R29 靠 U1。')
p.save()

p = Page('Charge', '充电与温度监测   /   AP5056', 'JP1 默认断开。电池规格、充电上限、U2 背焊盘和故障停充均待实测核验。未放行充电。')
p.text(50, 105, '01    充电与状态', 16)
p.text(560, 105, '02    外贴探头与硬件禁充', 16)
p.text(1030, 105, '03    使能与指示', 16)
p.place('U2', 270, 255, 'AP5056   /   EP TBD', 'TEMP/TEMP PROG/PROG GND/GND VCC/IN5 '
        'BAT/BAT STDBY/STDBY CHRG/CHRG CE/CE', 200, 35)
p.bank(270, 440, ['R6 10k PROG GND', 'C21 4.7u_25V IN5 GND' if approved else 'C21 4.7u IN5 GND', 'C18 10u BAT GND',
                  'R3 6.98k IN5 TEMP' if approved else 'R3 14k IN5 TEMP',
                  'R4 220R TEMP NTC_PAD' if approved else 'R4 470R TEMP NTC_PAD'], 82)
p.place('U3', 735, 255, 'TLV7041DBVR   /   OD', 'OUT/CE GND/GND IN+/TEMP IN-/T_REF VCC/IN5', 180, 35)
p.bank(735, 440, ['C14 100n IN5 GND', 'R5 33k IN5 T_REF', 'R8 10k T_REF GND',
                  'RT1 MF55_10k_B3950 NTC_PAD GND' if approved else 'RT1 MF55_20k_B3950 NTC_PAD GND'], 82)
p.text(580, 765, 'RT1 紧贴电芯，独立两焊点。')
p.bank(1180, 210, ['JP1 OPEN IN5 CE_PULL', 'R7 10k CE_PULL CE', 'R18 100k CE GND',
                   'R27 5.1k IN5 LED_A', 'LED1 RED LED_A CHRG'], 110)
p.text(1030, 755, 'TEMP 低于参考时 U3 拉低 CE。')
p.save()

p = Page('Power', '电源切换与降压   /   SYS → 3V3', 'J2 极性与 SW4 公共脚待核。SW4 只控制稳压器。验证 USB 拔插、反灌、压降和无线发射峰值。')
p.text(50, 105, '01    两线保护包与供电切换', 16)
p.text(570, 105, '02    稳压与使能', 16)
p.text(1030, 105, '03    滤波与反馈', 16)
p.place('J2', 270, 205, '1.25 mm   /   2P', 'BAT+/BAT BAT-/GND')
p.text(112, 290, 'BT1   /   KXW 602535   ·   1S 保护包')
p.bank(270, 380, ['D4 SS14 IN5 SYS', 'R17 10k IN5 GND'], 110)
p.place('Q2', 270, 660, 'AO3401A   /   PMOS', 'G/IN5 S/SYS D/BAT')
p.text(105, 770, '体二极管从 BAT 指向 SYS。')
p.place('U4', 750, 240, BOM['U4'][0], 'EN/BUCK_EN GND/GND LX/LX VIN/SYS FB/FB')
p.bank(750, 410, ['L2 2.2uH LX 3V3', 'R19 300k BUCK_EN GND' if eta else 'R19 100k BUCK_EN GND'], 110)
p.place('SW4', 750, 690, 'SPDT   /   EN', 'OFF/GND COM/BUCK_EN ON/SYS CASE/GND')
if eta:
    p.bank(1170, 180, ['C22 10u SYS GND', 'C15 100n SYS GND', 'C19 10u 3V3 GND',
                       'C25 10u_DNP 3V3 GND', 'R22 100k 3V3 FB', 'R20 22k FB GND',
                       'C26 22p_C0G 3V3 FB'], 100)
    p.text(570, 790, 'ETA 1 MHz 试验版，核启动、纹波、待机及温升。')
else:
    p.bank(1170, 205, ['C22 4.7u SYS GND', 'C15 100n SYS GND', 'C19 10u 3V3 GND',
                       'C25 10u_DNP 3V3 GND', 'R22 453k 3V3 FB', 'R20 100k FB GND'], 110)
p.save()

p = Page('Display', '墨水屏与升压   /   GDEY0213B74',
         '佳显 V1.0 第 7～9、29 页。正视屏幕，排线向左，1 脚在上。断电试插，起弯需试装。VDD 禁接 3V3。' if c11 else
         '佳显 V1.0 第 7～9、29 页。正视屏幕，排线向左，1 脚在上。断电试插，起弯位置待改。VDD 禁接 3V3。' if c1 else
         '按佳显 V1.0 第 29 页连接。插座左右顺序、排线方向和触点待核。VDD 为屏内节点，禁止直接接 3V3。')
p.text(50, 105, '01    24P   /   0.5 mm   /   4-wire SPI', 16)
p.text(580, 105, '02    开关与电荷泵', 16)
p.text(1040, 105, '03    屏端储能与滤波', 16)
p.place('J1', 280, 400, 'EP1   /   GDEY0213B74', 'NC/- GDR/GDR RESE/RESE NC/- VSH2/VSH2 TSCL/- '
        'TSDA/- BS/GND BUSY/EPD_BUSY RES#/EPD_RST_N DC/EPD_DC CS#/EPD_CS_N SCLK/EPD_SCLK '
        'SDI/EPD_MOSI VDDIO/EPD_3V3 VCI/EPD_3V3 VSS/GND VDD/EPD_VDD VPP/- VSH1/VSH1 '
        'VGH/PREVGH VSL/VSL VGL/PREVGL VCOM/VCOM', 200, 40)
p.place('Q1', 280, 750, 'SI1308EDL   /   NMOS', 'G/GDR S/RESE D/SW_EPD')
p.bank(750, 185, ['L1 47uH EPD_3V3 SW_EPD', 'R1 1M GDR GND', 'R2 2.2R RESE GND',
                  'C3 4.7u_50V SW_EPD PUMP', 'D1 MBR0530 PREVGL PUMP',
                  'D2 MBR0530 PUMP GND', 'D3 MBR0530 SW_EPD PREVGH'], 95)
p.bank(1170, 180, ['C4 4.7u_25V EPD_3V3 GND' if c1 else 'C4 4.7u_16V EPD_3V3 GND'] +
       [f'C{i} 1u_50V {net} GND' for i, net in zip((2,5,6,7,9,10,11,12),
        'VSH2 PREVGH EPD_3V3 EPD_VDD VSH1 VSL PREVGL VCOM'.split())], 75)
p.save()

p = Page('Controls', '按键、采样与测试   /   Service', '采样使能后等待至少 60 ms，再校准 ADC。关机反灌待测。测试点为逻辑预留，布局时复核可达性。')
p.text(50, 105, '01    按下接地', 16)
p.text(525, 105, '02    电池受控分压', 16)
p.text(990, 105, '03    测试点', 16)
for i, (key, label) in enumerate(zip(('KEY_MODE', 'KEY_SYNC', 'KEY_PAIR'), ('MODE', 'SYNC', 'PAIR'))):
    y=190+i*235
    if c1 and i==2:
        p.text(50,600,'03    隐藏 BOOT   /   R12 上拉',15)
        p.bank(220,690,['SW3 BOOT BOOT_N GND'])
        continue
    p.bank(220, y, [f'R{13+i} 10k MCU_3V3 {key}'])
    if i<2:
        p.place('SW'+str(i+1),220,y+85,'TS24CA / '+label,
                'CASE/GND CASE/GND NO/'+key+' COM/GND',160,30)
    else:
        p.bank(220,y+85,[f'SW3 {label} {key} GND'])
p.place('Q3', 670, 200, 'AO3401A   /   PMOS', 'G/SENSE_G S/BAT D/DIV_IN')
p.place('Q4', 670, 385, '2N7002DW   /   NMOS x2', 'S2/GND G2/BAT_SENSE_EN D1/- S1/GND G1/GND D2/SENSE_G')
p.bank(670, 510, ['R34 100k BAT SENSE_G', 'R21 100k BAT_SENSE_EN GND',
                  'R23 300k DIV_IN BAT_ADC', 'R24 150k BAT_ADC GND', 'C16 100n BAT_ADC GND'], 70)
for i, net in enumerate('GND IN5 BAT SYS 3V3 CE TEMP STDBY EN BOOT_N RXD0 TXD0 BAT_ADC EPD_BUSY'.split()):
    p.place(f'TP{i+1}', 1100+200*(i//7), 190+95*(i%7), 'PAD', 'TP/'+net, shape='TP')
p.save()

if c1:
    revision.interface_sheet(Page,usb_pins,c12,side_only)

external = {'BT1','EP1','PCB1','PAD1','PAD2','CASE1','M1','M2'}
assert set(BOM)-set(parts) == external, set(BOM)-set(parts)
for net in set(n for n, _ in pins.values()) - {'-'}:
    assert sum(n == net for n, _ in pins.values()) >= 2, net

profile = dict(boards={board: dict(uuid=board, title='Desk', zIndex=1)},
               schematics={sch: dict(uuid=sch, name='Desk', board=board, **INDEX)},
               sheets=sheets, pcbs={}, panels={}, blockSymbols={}, simSchematics={}, simulations={})
project = dict(name=NAME, format='folder', profile=profile, config={})
(out / (NAME+'.eprj3')).write_text(json.dumps(project, indent=2)+'\n', encoding='utf8')
with (out / 'pins.csv').open('w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow(['Sheet', 'Ref', 'Pin', 'Function', 'Net'])
    for (ref, num), (net, name) in pins.items():
        w.writerow([parts[ref], ref, num, name, net])
print(len(sheets), 'pages,', len(parts), 'parts,', len(pins), 'pins')
