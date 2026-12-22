"""LCEDA Pro headless. Operate only on disposable copies, never order online."""
from pathlib import Path
import sys, json, tempfile, shutil, runpy, zipfile
root=Path(__file__).resolve().parents[1]
eda=root.parent/'electronics'
sys.path.insert(0,str(eda))
cli=runpy.run_path(str(eda/'check-layout.py'))['cli']
out=eda/'build/c19-preflight'
out.mkdir(exist_ok=True)
for kind in ('Rear','Side'):
    src=eda/'assembly-c14'/kind/'Desk-C1.4-ETA'
    with tempfile.TemporaryDirectory(dir=eda/'build') as temp:
        p=next(shutil.copytree(src,Path(temp)/src.name).glob('*.eprj3'))
        pcb,=json.loads(p.read_text(encoding='utf8'))['profile']['pcbs']
        sid=cli('open','--headless','--path',str(p))['sessionId']
        def js(code):
            return cli('invoke','--session',sid,'--code',code.replace('\n',' '))
        try:
            file=Path(temp)/'C14.zip'
            board=js("""
            for(let i=0;i<45;i++){
              if((await eda.dmt_Schematic.getAllSchematicsInfo())?.[0]?.page?.length===7)break;
              await new Promise(r=>setTimeout(r,300));
            }
            await eda.dmt_EditorControl.openDocument('"""+pcb+"""');
            await new Promise(r=>setTimeout(r,1300));
            await eda.pcb_PrimitivePour.rebuildAllCopperRegions();
            const errors=await eda.pcb_Drc.check(false,false,true);
            const parts=await eda.pcb_PrimitiveComponent.getAll();
            const selected=parts.filter(c=>['U2','JP1','RT1','J1','J3','J4','SW1','SW2','SW3','SW4','J2','U1'].includes(c.getState_Designator()));
            const report={traces:(await eda.pcb_PrimitiveLine.getAll()).length,
             vias:(await eda.pcb_PrimitiveVia.getAll()).length,pours:(await eda.pcb_PrimitivePour.getAll()).length,
             pads:Object.fromEntries(selected.map(c=>[c.getState_Designator(),c.getState_Pads().map(p=>[p.padNumber,p.net])])),
             errors:errors.map(e=>[e.name,e.count])};
            const file=await eda.pcb_ManufactureData.getGerberFile('Aurum-C14');
            report.size=file?.size;
            if(file) report.saved=await eda.sys_FileSystem.saveFileToFileSystem('"""+file.as_posix()+"""',file);
            return report;""")
            sch=js("""
            const pages=(await eda.dmt_Schematic.getAllSchematicsInfo())[0].page;
            for(const p of pages)await eda.dmt_EditorControl.openDocument(p.uuid);
            const drc=await eda.sch_Drc.check(false,false,true);
            return {pages:pages.length,errors:drc.map(e=>[e.name,e.count])};""")
            print(kind,{k:v for k,v in board.items() if k!='pads'},sch,flush=True)
            assert (board['traces'],board['vias'],board['pours'])==(925,124,2)
            assert sch['pages']==7 and not sch['errors'] and not board['errors']
            assert file.stat().st_size==board['size']
            with zipfile.ZipFile(file) as z:
                assert z.testzip() is None
                print(z.namelist(),flush=True)
            shutil.copyfile(file,out/(kind+'.zip'))
            (out/(kind+'.json')).write_text(json.dumps(dict(board=board,schematic=sch),indent=2),encoding='utf8')
        finally:cli('session','close','--session',sid)
