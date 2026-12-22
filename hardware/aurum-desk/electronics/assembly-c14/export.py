import runpy,json,shutil
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
cli=runpy.run_path('check-layout.py')['cli']
import sys
dst=Path(sys.argv[1])/'Desk-C1.4-ETA'

src=next(dst.glob('*.eprj3'))
pcb=next(iter(json.loads(src.read_text(encoding='utf8'))['profile']['pcbs']))
sid=cli('open','--headless','--path',str(src.resolve()))['sessionId']
try:
 res=(cli('invoke','--session',sid,'--code',f"""
 for(let i=0;i<35;i++){{if((await eda.dmt_Schematic.getAllSchematicsInfo())?.[0]?.page?.length===7)break;await new Promise(f=>setTimeout(f,300))}}
 await eda.dmt_EditorControl.openDocument('{pcb}');
 await new Promise(f=>setTimeout(f,950));
 const cs=await eda.pcb_PrimitiveComponent.getAll();
 const refs=cs.map(c=>[c.getState_Designator(),c.getState_Model3D()]);
 let file;
 try{{file=await eda.pcb_ManufactureData.get3DFile('Desk','step',['Component Model'],'Parts',false)}}catch(e){{return [refs,String(e)]}}
 return [refs,file?.size,await eda.sys_FileSystem.saveFileToFileSystem('{(dst.parent/'board.step').resolve().as_posix()}',file)];""".replace('\n',' ')))
finally:cli('session','close','--session',sid)
Path(dst.parent/'models.json').write_text(json.dumps(res[0]))
print(len([r for r in res[0] if r[1] and r[1].get('uuid')]),res[0][:2],res[1:])

