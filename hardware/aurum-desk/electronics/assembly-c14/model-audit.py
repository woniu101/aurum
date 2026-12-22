"""Run from electronics after model-review.py, STEP export and mesh extraction.
Near-plane projection is a model screen, not a solderability check.
"""

import sys
import json
import csv
import collections
from pathlib import Path

sys.path.insert(0, "build/dfm15")
sys.path.append("build/j1lib")
import numpy as np
from shapely import affinity
from shapely.geometry import Polygon, box
from shapely.ops import unary_union


def read(file):
    d = collections.defaultdict(list)
    for line in Path("build/q1check/" + file + ".jsonl").open():
        name, p, t = json.loads(line)
        d[name].append((np.array(p).reshape(-1, 3), np.array(t).reshape(-1, 3)))
    return d


def pcb(path):
    pads = collections.defaultdict(list)
    parts = {}
    attrs = collections.defaultdict(dict)
    for line in (
        next(Path(path).rglob("*.epcb2")).read_text(encoding="utf8").splitlines()
    ):
        h, b = map(json.loads, line.rstrip("|").split("||"))
        k = h["type"]
        if k == "DOCHEAD":
            uid = b["uuid"]
        if k == "COMPONENT":
            parts[h["id"]] = b
        if k == "ATTR" and b["parentId"]:
            attrs[b["parentId"]][b["key"]] = b["value"]
        if k == "PAD":
            a = b["defaultPad"]
            x, y, w, l = (
                np.array([b["centerX"], b["centerY"], a["width"] / 2, a["height"] / 2])
                * 0.0254
            )
            p = affinity.rotate(box(x - w, y - l, x + w, y + l), b["padAngle"])
            pads[uid].append((b["num"], p))
    result = {}
    for code, b in parts.items():
        ref = attrs[code]["Designator"]
        side = "F" if b["layerId"] == 1 else "B"

        def place(p):
            if side == "B":
                p = affinity.scale(p, 1, -1, origin=(0, 0))
            return affinity.translate(
                affinity.rotate(p, b["angle"], origin=(0, 0)),
                b["x"] * 0.0254,
                b["y"] * 0.0254,
            )

        result[ref] = (side, [(n, place(p)) for n, p in pads[attrs[code]["Footprint"]]])
    return result


def contact(bodies, side):
    faces = []
    for v, t in bodies:
        z = (v[:, 2] - 1.6 if side == "F" else -v[:, 2])[t]
        for tri in v[t[(abs(z).max(axis=1) < 0.04) & (np.ptp(z, axis=1) < 0.0001)], :2]:
            faces.append(Polygon(tri))
    p = unary_union(faces)
    return [g for g in getattr(p, "geoms", [p]) if g.area > 0.001]


def slab(bodies, side, limit=0.04):
    faces = []
    for v, t in bodies:
        z = v[:, 2] - 1.6 if side == "F" else -v[:, 2]
        for tri in t[z[t].min(axis=1) <= limit]:
            pts = []
            for i, j in zip(tri, tri[[1, 2, 0]]):
                if z[i] <= limit:
                    pts.append(v[i, :2])
                if (z[i] <= limit) != (z[j] <= limit):
                    pts.append(
                        v[i, :2]
                        + (v[j, :2] - v[i, :2]) * ((limit - z[i]) / (z[j] - z[i]))
                    )
            if len(pts) > 2:
                g = Polygon(pts)
                if g.area > 1e-10:
                    faces.append(g)
    return unary_union(faces)


def diode_end(bodies, pads):
    # D1–3 have a raised band. D4 has two grooves in the otherwise flat top.
    v = bodies[0][0]
    centers = np.array([p.centroid.coords[0] for _, p in pads])
    axis = centers[0] - centers[1]
    axis /= np.linalg.norm(axis)
    top = v[v[:, 2] > v[:, 2].max() - 0.0002, :2]
    return np.mean((top - centers.mean(0)) @ axis)


def audit():
    with open(
        "assembly-c14/model-audit.csv", "w", encoding="utf-8-sig", newline=""
    ) as f:
        out = csv.writer(f)
        out.writerow(
            ["装配", "位号", "板面", "有近板投影的焊盘数", "总焊盘数", "复核说明"]
        )
        for kind in ("Rear", "Side"):
            path = Path("assembly-c14") / kind / "Desk-C1.4-ETA"
            board = pcb(path)
            models = read("fit" + kind)
            with (path / "assembly.csv").open(encoding="utf-8-sig") as stream:
                expected = {
                    row["Ref"] for row in csv.DictReader(stream) if row[kind] == "FIT"
                }
            assert expected - set(models) == {"RT1"} and not set(models) - expected
            for ref in sorted(models):
                side, pads = board[ref]
                bodies = models[ref]
                # MSK case tabs sit on the board, leads start 0.05 mm above it.
                near = slab(bodies, side, 0.06 if ref == "SW4" else 0.04)
                misses = [n for n, q in pads if q.intersection(near).area < 0.0001]
                assert not misses, (ref, misses)
                note = "近板投影有交叠，未判定极性或焊接质量"
                if ref.startswith("Q"):
                    feet = [g for g in near.geoms if g.area > 0.001]
                    assert len(feet) == len(pads)
                    assert all(sum(q.covers(g) for g in feet) == 1 for _, q in pads)
                    note = "独立引脚近板投影均在对应焊盘内"
                    if ref == "Q1":
                        note += "，已去除模型附加旋转"
                        print(
                            kind,
                            "Q1 flat contact areas",
                            [round(q.intersection(near).area, 4) for _, q in pads],
                        )
                if ref in ("D1", "D2", "D3", "D4"):
                    assert diode_end(bodies, pads) > 0.2
                    note = "已修正模型，顶部条纹朝 1 脚 K"
                if ref == "U2":
                    ep = max(contact(bodies, side), key=lambda g: g.area)
                    dx = ep.centroid.x - pads[-1][1].centroid.x
                    print(kind, "U2 EP offset", round(dx, 4))
                    assert ep.centroid.distance(pads[-1][1].centroid) < 0.001
                    assert ep.difference(pads[-1][1].buffer(0.001)).is_empty
                    note = "八脚有交叠，底片居中，9 号盘未接网，核实库存版本后再启充"
                if ref == "J1":
                    pins = [slab([b], side) for b in bodies]
                    hits = [
                        [
                            i
                            for i, p in enumerate(pins)
                            if q.intersection(p).area > 0.01 and p.area < 2
                        ]
                        for _, q in pads[:24]
                    ]
                    assert (
                        all(len(h) == 1 for h in hits)
                        and len({h[0] for h in hits}) == 24
                    )
                    note = "HW05200A 近似模型，24 脚逐一有交叠，优信下接实物需试插"
                if ref in ("SW1", "SW2"):
                    note = "TS24CA 带柱模型，固定片和信号脚均有交叠"
                if ref == "SW4":
                    note = "MSK 固定片贴板，三电气脚距板约 0.05 mm，按 0.06 mm 检查"
                if ref in ("J2", "SW3"):
                    note = "有交叠，库件与库存规格仍需核对"
                if ref == "J4":
                    note = "16 个信号孔和四个槽中心已核，鱼叉端部需试插，未修改焊环"
                if ref == "J3":
                    note = "侧出库模型，仅近板投影，孔槽另见 C1.4 专项记录"
                out.writerow(
                    [kind, ref, side, len(pads) - len(misses), len(pads), note]
                )
            print(kind, len(models), "models verified")


if __name__ == "__main__":
    audit()
