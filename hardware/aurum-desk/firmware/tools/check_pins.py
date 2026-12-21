"""Compare GPIO macros with both C1.4 exported schematics and routed PCB pad nets."""
from pathlib import Path
import csv
import json
import re

fw = Path(__file__).resolve().parents[1]
gpio = {name: int(n) for name, n in re.findall(r"^#define EPD_(\w+)\s+(\d+)$",
        (fw / "main/panel.h").read_text(), re.M)}
signals = [
    ("BUSY", 9, 30, "EPD_BUSY", "R32", "RXD0"),
    ("RST", 10, 16, "EPD_RST_N", None, None),
    ("DC", 11, 31, "EPD_DC", "R33", "TXD0"),
    ("CS", 12, 5, "EPD_CS_N", None, None),
    ("SCLK", 13, 20, "EPD_SCLK", None, None),
    ("MOSI", 14, 21, "EPD_MOSI", None, None),
]
assert len(set(gpio.values())) == 6 and not set(gpio.values()) & {18, 19}
for variant in ("Rear", "Side"):
    root = fw.parent / "electronics/assembly-c14" / variant / "Desk-C1.4-ETA"
    def table(name):
        with (root / name).open(encoding="utf-8-sig", newline="") as f:
            return list(csv.reader(f))
    pins = {(r[1], r[2]): r[3:5] for r in table("pins.csv")}
    bom = {r[0]: r for r in table("assembly.csv")}
    parts, pads = {}, {}
    for line in next(root.rglob("*.epcb2")).read_text(encoding="utf-8-sig").splitlines():
        h, b = map(json.loads, line.rstrip("|").split("||"))
        if h["type"] == "ATTR" and b.get("key") == "Designator":
            parts[b["value"]] = b["parentId"]
        if h["type"] == "PAD_NET":
            _, parent, pin, _ = json.loads(h["id"])
            pads[parent, pin] = b["padNet"]
    def check(ref, num, expected):
        logical = pins[ref, str(num)][1]
        copper = pads[parts[ref], str(num)]
        assert expected == logical == copper, (variant, ref, num, expected, logical, copper)
    for name, fpc, u, net, jumper, uart in signals:
        assert pins["U1", str(u)][0].split("_")[0] == f"IO{gpio[name]}"
        check("U1", u, uart or net)
        check("J1", fpc, net)
        if jumper:
            assert bom[jumper][3:5] == ["FIT", "FIT"] and "0000" in bom[jumper][1]
            check(jumper, 1, uart)
            check(jumper, 2, net)
    for ref, net in [("R10", "EPD_CS_N"), ("R16", "EPD_RST_N")]:
        check(ref, 1, "MCU_3V3")
        check(ref, 2, net)
        assert "1002" in bom[ref][1] and bom[ref][3:5] == ["FIT", "FIT"]
    for num, net in [(8, "GND"), (15, "EPD_3V3"), (16, "EPD_3V3"), (17, "GND")]:
        check("J1", num, net)
    check("U1", 26, "USB_DM")
    check("U1", 27, "USB_DP")
    keys = dict(re.findall(r"^#define BTN_(\w+)\s+(\d+)$",
                           (fw / "p4/main/controls.h").read_text(), re.M))
    for key, u, sw, pin, net in (("MODE",12,"SW1",3,"KEY_MODE"),
                                 ("SYNC",13,"SW2",3,"KEY_SYNC"),
                                 ("BOOT",23,"SW3",1,"BOOT_N")):
        assert pins["U1", str(u)][0] == "IO" + keys[key]
        check("U1", u, net)
        check(sw, pin, net)
        check(sw, pin + 1, "GND")
    # P9-C1 only. SuperMini deliberately leaves the sense pins untouched.
    telemetry = (fw / "p9/main/telemetry.c").read_text(encoding="utf-8")
    for pad, io, net, expression in (
        (6, 3, "USB_IN_N", "gpio_get_level(GPIO_NUM_3)"),
        (18, 4, "BAT_ADC", "adc_oneshot_read(adc,ADC_CHANNEL_4,"),
        (19, 5, "BAT_SENSE_EN", "gpio_set_level(GPIO_NUM_5,1)"),
    ):
        assert pins["U1", str(pad)][0] == f"IO{io}" and expression in telemetry
        check("U1", pad, net)
    for ref, nets in {
        "Q5": ("SENSE_B", "GND", "USB_IN_N"), "R15": ("MCU_3V3", "USB_IN_N"),
        "R35": ("IN5", "SENSE_B"), "R36": ("SENSE_B", "GND"),
        "Q3": ("SENSE_G", "BAT", "DIV_IN"), "R34": ("BAT", "SENSE_G"),
        "R21": ("BAT_SENSE_EN", "GND"), "R23": ("DIV_IN", "BAT_ADC"),
        "R24": ("BAT_ADC", "GND"), "C16": ("BAT_ADC", "GND"),
    }.items():
        assert bom[ref][3:5] == ["FIT", "FIT"]
        for pin, net in enumerate(nets, 1):
            check(ref, pin, net)
    check("Q4", 1, "GND")
    check("Q4", 2, "BAT_SENSE_EN")
    check("Q4", 6, "SENSE_G")
    assert bom["Q4"][3:5] == ["FIT", "FIT"]
    assert "3003" in bom["R23"][1] and "1503" in bom["R24"][1]
    assert "104" in bom["C16"][1] and "sum*3" in telemetry
    print(variant, "schematic + PCB + firmware OK", gpio, "P9-C1 USB/BAT GPIO 3/4/5")

