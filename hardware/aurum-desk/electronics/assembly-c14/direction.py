"""Check pad order from the real .epcb2 and plot the board as seen from each soldering side."""

import json, runpy
from pathlib import Path

here = Path(__file__).resolve().parent
audit = runpy.run_path(str(here / "model-audit.py"))
from shapely.geometry import Point, LineString

# Pin 1 and functions by package top view, fixed against the part numbers in the BOM.
rules = {
    "U1": "GND GND MCU_3V3 - EPD_CS_N USB_IN_N - EN - - GND KEY_MODE KEY_SYNC GND - EPD_RST_N - BAT_ADC BAT_SENSE_EN EPD_SCLK EPD_MOSI STRAP8 BOOT_N - - USB_DM USB_DP - - RXD0 TXD0 - - - -"
    + " GND" * 18,
    "U2": "TEMP PROG GND IN5 BAT STDBY CHRG CE -",
    "U3": "CE GND TEMP T_REF IN5",
    "U4": "BUCK_EN GND LX SYS FB",
    "U5": "USB_M GND USB_P USB_P VBUS USB_M",
    "Q1": "GDR RESE SW_EPD",
    "Q2": "IN5 SYS BAT",
    "Q3": "SENSE_G BAT DIV_IN",
    "Q4": "GND BAT_SENSE_EN - GND GND SENSE_G",
    "Q5": "SENSE_B GND USB_IN_N",
    "D1": "PUMP PREVGL",
    "D2": "GND PUMP",
    "D3": "PREVGH SW_EPD",
    "D4": "SYS IN5",
    "D5": "VBUS GND",
    "LED1": "CHRG LED_A",
    "J2": "BAT GND",
    "J1": "- GDR RESE - VSH2 - - GND EPD_BUSY EPD_RST_N EPD_DC EPD_CS_N EPD_SCLK EPD_MOSI EPD_3V3 EPD_3V3 GND EPD_VDD - VSH1 PREVGH VSL PREVGL VCOM",
    "SW1": "GND GND KEY_MODE GND",
    "SW2": "GND GND KEY_SYNC GND",
    "SW3": "BOOT_N GND",
    "SW4": "GND BUCK_EN SYS GND",
    "RT1": "NTC_PAD GND",
    "JP1": "IN5 CE_PULL",
}
expected = {r: dict(zip(map(str, range(1, 62)), s.split())) for r, s in rules.items()}
for r, prefix in [("J3", "SIDE"), ("J4", "REAR")]:
    expected[r] = {
        a + str(i): net
        for a in "AB"
        for i, net in zip(
            (1, 4, 5, 6, 7, 8, 9, 12),
            (
                "GND",
                "VBUS",
                "CC" + ("1" if a == "A" else "2"),
                prefix + "_P",
                prefix + "_M",
                "-",
                "VBUS",
                "GND",
            ),
        )
    }


def check(kind):
    folder = here / kind / "Desk-C1.4-ETA"
    board = audit["pcb"](folder)
    data = [
        tuple(map(json.loads, l.rstrip("|").split("||")))
        for l in next(folder.rglob("*.epcb2")).read_text(encoding="utf8").splitlines()
    ]
    ids = {
        b["parentId"]: b["value"]
        for h, b in data
        if h["type"] == "ATTR" and b["key"] == "Designator" and b["parentId"]
    }
    nets = {}
    for h, b in data:
        if h["type"] == "PAD_NET":
            _, cid, pin, _ = json.loads(h["id"])
            nets[ids[cid], pin] = b["padNet"] or "-"
    for r, pins in expected.items():
        for n, net in pins.items():
            assert nets[r, n] == net, (r, n, net, nets[r, n])
    marks = [
        (b["text"], b["layerId"], Point(b["x"] * 0.0254, b["y"] * 0.0254))
        for h, b in data
        if h["type"] == "STRING" and b["text"] in ("1", "+", "-", "K")
    ]
    used = set()
    for r in [
        "Q1",
        "Q2",
        "Q3",
        "Q4",
        "Q5",
        "U1",
        "U2",
        "U3",
        "U4",
        "U5",
        "J1",
        "D1",
        "D2",
        "D3",
        "D4",
        "LED1",
        "J2",
    ]:
        side, pads = board[r]
        for n, ch in (
            [("1", "+"), ("2", "-")]
            if r == "J2"
            else [("1", "K" if r[0] in "DL" else "1")]
        ):
            q = dict(pads)[n]
            dist, i = min(
                (q.centroid.distance(pt), i)
                for i, (m, l, pt) in enumerate(marks)
                if m == ch and l == (3 if side == "F" else 4)
            )
            assert i not in used and dist < 1.95, (r, n, dist)
            used.add(i)
            assert all(
                p.centroid.distance(marks[i][2]) > dist for pn, p in pads if pn != n
            ), (r, n)
    assert len(used) == len(marks) == 18
    models = audit["read"]("fit" + kind)
    for r in ("U2", "U3", "U4", "U5", "Q4"):
        v = models[r][0][0]
        xy = v[v[:, 2] > v[:, 2].max() - 0.015, :2].mean(0)
        ps = dict(board[r][1])
        c = ps["1"].centroid
        # The moulded dot is recessed from the leads but must occupy pin 1's quadrant.
        cx, cy = next(
            (b["x"] * 0.0254, b["y"] * 0.0254)
            for h, b in data
            if h["type"] == "COMPONENT" and ids[h["id"]] == r
        )
        assert (xy[0] - cx) * (c.x - cx) > 0 and (xy[1] - cy) * (c.y - cy) > 0, r
    for r, dx, y, diameter in [
        ("SW1", 2, 33.4, 0.75),
        ("SW2", 11, 33.4, 0.75),
        ("SW4", -11, 32.95, 0.85),
    ]:
        pegs = audit["slab"](models[r], "B", -0.002)
        assert len(pegs.geoms) == 2
        gap = 1.5 if r == "SW4" else 0.85
        for i, g in zip((-1, 1), sorted(pegs.geoms, key=lambda a: a.centroid.x)):
            assert g.within(Point(dx + i * gap, y).buffer(diameter / 2)), r
    if kind == "Rear":
        pins = audit["slab"](models["J4"], "B", -0.002)
        assert len(pins.geoms) == 20
        for n, q in board["J4"][1]:
            x, y = q.centroid.coords[0]
            a = min(pins.geoms, key=lambda g: q.centroid.distance(g.centroid))
            assert a.centroid.distance(q.centroid) < 0.001, n
            axis = (
                LineString([(x - 0.55, y), (x + 0.55, y)])
                if n.isdecimal()
                else q.centroid
            )
            margin = 0.25 - max(axis.distance(Point(pt)) for pt in a.exterior.coords)
            if not n.isdecimal():
                assert margin > 0.069
            if n in ("17", "A1"):
                print("J4", n, "nominal projected clearance mm", round(margin, 5))
    print(
        kind,
        "pin map",
        sum(map(len, expected.values())),
        "silk",
        len(used),
        "switch posts 6 OK",
    )
    return board


if __name__ == "__main__":
    board = check("Rear")
    assert board == check("Side")
