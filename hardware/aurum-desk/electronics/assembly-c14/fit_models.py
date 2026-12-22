"""C1.4 official component fit corrections. Input is the C1.4 build, never C1.3."""

from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
changes = {
    "Q1": ("80.70866,82.67717,0,90,0,0,0,0.0,0", "82.67717,80.70866,0,0,0,0,0,0.0,0"),
    **{
        ref: (
            "141.73228,64.96063,0,180,0,0,0,0.0,0",
            "141.73228,64.96063,0,0,0,0,0,0.0,0",
        )
        for ref in ("D1", "D2", "D3")
    },
    "D4": (
        "208.66142,110.23622,0,180,0,0,0,0.0,0",
        "208.66142,110.23622,0,0,0,0,0,0.0,0",
    ),
}
# Use native scale. Offsets are measured relative to each model's lower bounding plane.
sw = ("sw-smd_2p-ts24ca", "5b9b6b5fc7524e749b82519a2104bdeb", 0, 0.335, -0.36)
models = {
    "SW1": sw,
    "SW2": sw,
    "SW4": (
        "sw-smd_msk12c02g15-b",
        "e944aadac5d742988fd222a76ba1f576",
        180,
        0.25,
        -0.48,
    ),
    "U2": (
        "esop-8_l4.9-w3.9-p1.27-ls6.0-br-ep3.3",
        "f021853bf58e4dc7a473d26afc5d80ba",
        0,
        0,
        0,
    ),
    "J1": (
        "fpc-smd_24p-p0.50_hw05200a-241r",
        "087c205c237e4d808a54dcb47b0dd9d9",
        0,
        -0.475,
        0,
    ),
    "J4": (
        "usb-c-th_hc-type-c-16p-vs10.0-3a-y-02",
        "b36f20f37ee046628be7b3653f249758",
        0,
        0,
        -1.90,
    ),
}


def mil(x):
    return round(x / 0.0254, 5)


def update(s):
    lines = s.splitlines()
    data = [tuple(map(json.loads, l.rstrip("|").split("||"))) for l in lines]
    refs = {
        b["parentId"]: b["value"]
        for h, b in data
        if h["type"] == "ATTR" and b["key"] == "Designator" and b["parentId"]
    }

    def encode(h, b):
        return (
            "||".join(
                json.dumps(o, ensure_ascii=False, separators=(",", ":")) for o in (h, b)
            )
            + "|"
        )

    seen = set()
    title = ""
    for i, (h, b) in enumerate(data):
        t = h["type"]
        if t == "META":
            title = b["title"]
        if t == "COMPONENT":
            r = refs[h["id"]]
            a = b["attrs"]
            if r in changes:
                old, new = changes[r]
                assert a["3D Model Transform"] in (old, new), r
                a["3D Model Transform"] = new
            elif r in models and a.get("3D Model"):
                name, uid, rot, y, z = models[r]
                a.update(
                    {
                        "3D Model": uid,
                        "3D Model Title": name,
                        "3D Model Transform": f"0,0,0,{rot},0,0,0,{mil(y)},{mil(z)}",
                    }
                )
            else:
                continue
            seen.add(r)
        elif b.get("layerId") == 4 and (
            t == "STRING" or (t == "ATTR" and b.get("valueVisible"))
        ):
            # LCEDA Pro already reflects bottom-side text in the GBO export.
            b["mirror"] = False
        elif t == "PAD" and title == "SO8-EP-VERIFY" and b["num"] == "9":
            b["defaultPad"].update(width=mil(3.30), height=mil(2.41))
            seen.add("EP")
        elif h.get("id") == "silk1932":
            assert b["text"] == "1"
            b.update(x=mil(-15.46), y=mil(16.14))
            marker = b.copy()
        elif h.get("id") == "silk1934":
            assert b["text"] == "1"
            b.update(x=mil(0.68), y=mil(22.24), fontSize=mil(0.47))
        else:
            continue
        lines[i] = encode(h, b)
    assert seen - {"J4"} == set(changes) | set(models) - {"J4"} | {"EP"}, seen
    if not any(h.get("id") == "silkU1" for h, b in data):
        ticket = max(h.get("ticket", 0) for h, b in data) + 1
        marker.update(x=mil(30.31), y=mil(29.4), layerId=4, mirror=False, zIndex=ticket)
        lines.append(encode(dict(type="STRING", ticket=ticket, id="silkU1"), marker))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    import shutil

    for kind in ("Rear", "Side"):
        dst = HERE.parent / "build/fitcheck" / kind / "Desk-C1.4-ETA"
        shutil.copytree(HERE / kind / dst.name, dst, dirs_exist_ok=True)
        (f,) = dst.rglob("*.epcb2")
        f.write_bytes(update(f.read_text(encoding="utf8")).encode("utf8"))
