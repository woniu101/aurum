from pathlib import Path
import json
import adsk.core as c

app = c.Application.get()
im = app.importManager
root = Path(__file__).resolve().parents[1]


def mesh(rel, output):
    doc = im.importToNewDocument(
        im.createSTEPImportOptions(str(root / rel / "board.step"))
    )
    try:
        with (root / "build/q1check" / output).open("w") as fp:

            def collect(o, ref):
                for b in o.bRepBodies:
                    calc = b.meshManager.createMeshCalculator()
                    calc.surfaceTolerance = 0.0005
                    m = calc.calculate()
                    fp.write(
                        json.dumps(
                            [
                                ref,
                                [round(v * 10, 6) for v in m.nodeCoordinatesAsDouble],
                                list(m.nodeIndices),
                            ]
                        )
                        + "\n"
                    )
                for sub in o.childOccurrences:
                    collect(sub, ref)

            for o in app.activeProduct.rootComponent.occurrences:
                n = o.name.split("~")[0]
                if "Silkscreen" not in n and n != "Board":
                    collect(o, n)
    finally:
        doc.close(False)


def run(context):
    (root/'build/q1check').mkdir(exist_ok=True, parents=True)
    for kind in ("Rear", "Side"):
        mesh("assembly-c14/" + kind, "fit" + kind + ".jsonl")
