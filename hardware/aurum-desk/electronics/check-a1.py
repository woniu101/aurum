"""Check A1 procurement inputs and TEMP first-order corner calculations."""
from decimal import Decimal
from itertools import product
from math import log
from pathlib import Path

root = Path(__file__).resolve().parent
html = (root / "Aurum-A1-BOM.html").read_text(encoding="utf-8")
table = html.split('type="text/plain">')[1].split('</script>')[0].splitlines()
doc = (root / "a1-design.md").read_text(encoding="utf-8")
for power, radio, length in product(("FP", "ETA"), "AB", ("36", "31")):
    totals = [Decimal(0)] * 5
    refs = set()
    capacitors = set()
    used_parts = set()
    for line in table[1:]:
        row = line.split("|")
        if len(row) == 12 and row[11] not in (radio, length, power):
            continue
        ids = row[1].split()
        qty, stock, price = int(row[5]), int(row[6]), Decimal(row[7])
        assert qty in (0, len(ids)) and not refs.intersection(ids), ids
        if qty:
            assert row[2] not in used_parts, ("merge same part before deducting stock", row[2])
            used_parts.add(row[2])
        for ref in ids:
            if ref[0] in "RC" and ref[1:].isdigit():
                assert row[3] == ("1206" if ref == "C3" else "0603"), ref
                if ref.startswith("C") and qty:
                    capacitors.add(ref)
            if ref == "C4":
                assert row[2] == "CL10A475KO8NNNC"
            if ref == "R2":
                assert row[2] == "0603WAF220KT5E"
        refs.update(ids)
        totals[0] += price * qty
        for i, copies in [(1, 1), (3, 5)]:
            need = 5 if ids == ["PCB1"] else copies * qty
            totals[i] += price * need
            totals[i+1] += price * max(0, need-stock)
    assert all("R"+str(n) in refs for n in range(1,35))
    assert ("ANT1" in refs) == (radio == "B")
    assert ("C26" in refs) == (power == "ETA")
    assert len(capacitors) == (21 if power == "ETA" else 20)
    row = ("| ETA " if power == "ETA" else "| ") + f"{radio} / " + ("602535" if length=="36" else "602530") + " | "
    row += " | ".join(f"{n:.2f}" for n in totals) + " |"
    print(row)
    assert row in doc

for name, thresholds in [("cold", (.80,.82)), ("hot", (.42,.45))]:
    temps = []
    for v, a, b, c, d in product(thresholds, *[(.99,1.01)]*4):
        rt = 14000*a*v/(1-v) - 470*b
        temps.append(1/(1/298.15 + log(rt/(20000*c))/(3950*d)) - 273.15)
    print(name, round(min(temps),2), round(max(temps),2))
    assert min(temps)>0 and max(temps)<45
    assert f"{min(temps):.2f}～{max(temps):.2f}" in doc
