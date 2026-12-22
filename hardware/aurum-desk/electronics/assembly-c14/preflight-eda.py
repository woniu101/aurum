"""Rebuild both copper pours in disposable project copies. Run on Windows with LCEDA Pro."""
from pathlib import Path
import json, runpy, shutil, sys, tempfile

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
cli = runpy.run_path(str(here.parent / "check-layout.py"))["cli"]
for variant in ("Rear", "Side"):
    with tempfile.TemporaryDirectory(dir=here.parent / 'build') as tmp:
        src = here / variant / "Desk-C1.4-ETA"
        project = next(shutil.copytree(src, Path(tmp) / src.name).glob("*.eprj3"))
        pcb, = json.loads(project.read_text(encoding="utf8"))["profile"]["pcbs"]
        sid = cli('open', '--headless', '--path', str(project))["sessionId"]
        try:
            def js(s):
                return cli("invoke", "--session", sid, "--code", s.replace("\n", " "))
            board = js("""
            for(let n=0;n<40;n++){
                if((await eda.dmt_Schematic.getAllSchematicsInfo())?.[0]?.page?.length===7) break;
                await new Promise(f=>setTimeout(f,300));
            }
            await eda.dmt_EditorControl.openDocument('""" + pcb + """');
            await new Promise(f=>setTimeout(f,1100));
            await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
            const dr=await eda.pcb_Drc.check(false,false,true);
            const parts=await eda.pcb_PrimitiveComponent.getAll();
            const ch=parts.find(c=>c.getState_Designator()==='U2');
            return {traces:(await eda.pcb_PrimitiveLine.getAll()).length,
                    vias:(await eda.pcb_PrimitiveVia.getAll()).length,
                    pours:(await eda.pcb_PrimitivePour.getAll()).length,
                    U2:ch.getState_Pads().map(p=>[p.padNumber,p.net]),
                    errors:dr.map(x=>[x.name,x.count])};""")
            schematic = js("""
            const pages=(await eda.dmt_Schematic.getAllSchematicsInfo())[0].page;
            for(const p of pages) await eda.dmt_EditorControl.openDocument(p.uuid);
            const ds=await eda.sch_Drc.check(false,false,true);
            return {pages:pages.length,errors:ds.map(x=>[x.name,x.count])};""")
            print(variant, board, schematic, flush=True)
            assert (board["traces"], board["vias"], board["pours"]) == (925,124,2)
            assert schematic["pages"] == 7 and not board["errors"] and not schematic["errors"]
        finally:
            cli("session","close","--session",sid)
