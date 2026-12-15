"""Windows-only integration test. Uses a disposable stub instead of launching Aurum."""
import io, os, subprocess, time, zipfile, tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
(root/'.qa').mkdir(exist_ok=True)
script=(root/'src-tauri/src/portable-update.ps1').read_text(encoding='utf-8')
ps='powershell.exe'
test=Path(tempfile.mkdtemp(prefix='portable case ',dir=root/'.qa'))
stub=test/'Aurum.exe'
code="""using System;
using System.IO;
using System.Threading;
public class Stub {
 public static void Main(string[] args) {
   if(args.Length>0){while(!File.Exists("exit"))Thread.Sleep(20);return;}
   if(File.ReadAllText("binaries/AurumTaskbar.exe")=="new" && File.Exists("fail"))return;
   File.WriteAllText("started",File.ReadAllText("binaries/AurumTaskbar.exe"));
   Thread.Sleep(5000);
 }
}"""
subprocess.run([ps,'-NoProfile','-Command',"Add-Type -TypeDefinition @'\n"+code+"\n'@ -OutputAssembly Aurum.exe -OutputType ConsoleApplication"],cwd=test,check=True,timeout=30)
for mode in ['success','rollback','invalid']:
 d=test/mode
 (d/'binaries').mkdir(parents=True)
 (d/'Aurum.exe').write_bytes(stub.read_bytes())
 (d/'binaries/AurumTaskbar.exe').write_text('old')
 (d/'LICENSE.txt').write_text('old')
 (d/'user').write_text('unchanged')
 if mode=='rollback': (d/'fail').touch()
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w') as z:
  prefix='Aurum-1.0.2-Windows-x64-Portable/'
  if mode!='invalid': z.writestr(prefix+'Aurum.exe',stub.read_bytes())
  z.writestr(prefix+'binaries/AurumTaskbar.exe','new')
  z.writestr(prefix+'LICENSE.txt','new')
  z.writestr('../user','evil')
 parent=subprocess.Popen([d/'Aurum.exe','wait'],cwd=d)
 try:
  helper=subprocess.Popen([ps,'-NoProfile','-NonInteractive','-Command',script],cwd=d,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=dict(os.environ,AURUM_PARENT_PID=str(parent.pid),AURUM_TARGET='1.0.2'))
  helper.stdin.write(buf.getvalue());helper.stdin.close()
  line=helper.stdout.readline().strip()
  (d/'exit').touch()
  parent.wait(5)
  status=helper.wait(timeout=18)
  if mode=='invalid':
   assert line!=b'READY' and status!=0 and (d/'LICENSE.txt').read_text()=='old'
  else:
   if line!=b'READY' or status!=0: raise RuntimeError((line,helper.stderr.read()[:600]))
   time.sleep(.5)
   expected='new' if mode=='success' else 'old'
   assert (d/'started').read_text()==expected and (d/'LICENSE.txt').read_text()==expected
  assert (d/'user').read_text()=='unchanged'
  print(mode,'passed')
 finally:
  (d/'exit').touch()
