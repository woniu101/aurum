"""Round-trip a disposable copy through LCEDA Pro. No user project is opened."""
import csv
import json
import shutil
import subprocess
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'Aurum-Desk-A1'


def cli(*args):
    run = subprocess.run(['lceda-pro', *args], capture_output=True, encoding='utf-8',
                         timeout=90, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    if run.returncode or not run.stdout.strip():
        raise RuntimeError(run.stderr or 'LCEDA CLI returned no JSON')
    reply = json.loads(run.stdout)
    if not reply['ok']:
        raise RuntimeError(reply['error'])
    return reply['value']


def check(path):
    for page in sorted(path.glob('sch/Desk/*.esch2')):
        result = cli('format', 'validate', '--file', str(page))
        assert result['ok'] and not result['summary']['warning'], result['problems']
    with (path / 'pins.csv').open(encoding='utf-8-sig') as stream:
        wanted = {(r['Ref'], r['Pin']): (r['Function'], r['Net']) for r in csv.DictReader(stream)}
    eta = path.name.endswith('-ETA')
    sid = cli('open', '--headless', '--path', str(path / (path.name+'.eprj3')))['sessionId']
    try:
        data = cli('invoke', '--session', sid, '--code', """
            let info;
            for (let n=0;n<40;n++) {
                info = await eda.dmt_Schematic.getAllSchematicsInfo();
                if (info?.[0]?.page?.length === 6) break;
                await new Promise(resolve=>setTimeout(resolve,250));
            }
            if (!info?.[0]) throw Error("Schematic not ready");
            const pages = info[0].page;
            for (const p of pages) await eda.dmt_EditorControl.openDocument(p.uuid);
            const f = await eda.sch_ManufactureData.getNetlistFile();
            const items = Object.values(JSON.parse(await f.text()).components);
            const drc = await eda.sch_Drc.check(false, false, true);
            return {pages:pages.length, rules:drc.map(e=>e.rule),
                parts:items.map(c=>[c.props.Designator,
                    Object.values(c.pinInfoMap).map(p=>[p.number,p.name,p.net])])};
        """.replace('\n',' '))
    finally:
        cli('session', 'close', '--session', sid)

    pins = {(r, str(i)): (name, net or '-') for r, rows in data['parts'] for i, name, net in rows}
    assert len(data['parts']) == 98 + eta and data['pages'] == 6 and len(pins) == 298 + 2*eta
    assert (('C26','1') in pins) == eta
    assert pins == wanted, set(pins.items()) ^ set(wanted.items())
    nets = Counter(v[1] for v in pins.values())
    assert nets.pop('-') == 22 and len(nets) == 55 and min(nets.values()) >= 2
    # Independent checks on polarity, power separation, inhibit and SPI.
    for net, nodes in {
        'FB': 'R22.2 R20.1 U4.5' + (' C26.2' if eta else ''),
        '3V3': 'L2.2 R22.1 C19.1' + (' C26.1' if eta else ''),
        'BUCK_EN': 'SW4.2 R19.1 U4.1',
        'KEY_MODE': 'SW1.3 U1.12',
        'KEY_SYNC': 'SW2.3 U1.13',
        'IN5': 'U2.4 U3.5 JP1.1 Q2.1 D4.2 F1.2',
        'SYS': 'D4.1 Q2.2 U4.4 SW4.3',
        'BAT': 'J2.1 Q2.3 Q3.2 U2.5 R34.1',
        'TEMP': 'U2.1 U3.3 R3.2 R4.1',
        'T_REF': 'U3.4 R5.2 R8.1',
        'CE': 'U2.8 U3.1 R7.2 R18.1',
        'CE_PULL': 'JP1.2 R7.1',
        'GND': 'R18.2 RT1.2 U3.2 U2.3 J2.2 J1.8 J1.17 D2.1 SW1.1 SW1.2 SW1.4 SW2.1 SW2.2 SW2.4 SW4.4',
        'USB_DM': 'U1.26 R28.2', 'USB_DP': 'U1.27 R29.2',
        'USB_M': 'J3.A7 J3.B7 U5.1 U5.6 R28.1',
        'USB_P': 'J3.A6 J3.B6 U5.3 U5.4 R29.1',
        'EPD_CS_N': 'U1.5 J1.12', 'EPD_SCLK': 'U1.20 J1.13',
        'EPD_MOSI': 'U1.21 J1.14', 'EPD_VDD': 'J1.18 C7.1',
        'EPD_3V3': 'J1.15 J1.16 R31.2 L1.1',
        'SW_EPD': 'Q1.3 L1.2 D3.2 C3.1', 'PUMP': 'C3.2 D1.1 D2.2',
        'PREVGH': 'J1.21 D3.1', 'PREVGL': 'J1.23 D1.2',
        'BAT_ADC': 'U1.18 R23.2 R24.1 C16.1',
    }.items():
        for node in nodes.split():
            assert pins[tuple(node.split('.'))][1] == net, (net, node)
    print(path.name, len(data['parts']), 'symbols,', len(pins), 'pins, 55 nets. Connectivity matches.')
    print('DRC (review schematic only):', dict(Counter(data['rules'])))
    assert not set(data['rules']) - {'MISSFOOTPRINT'}, data['rules']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Run without -O to enable checks')
    (ROOT / 'build').mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=ROOT / 'build') as temp:
        for source in (SOURCE, ROOT / 'Aurum-Desk-A1-ETA'):
            check(shutil.copytree(source, Path(temp) / source.name))
