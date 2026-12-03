// Isolated, headless screenshot capture. Requires root Vite on 127.0.0.1:4174.
import {spawn} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
const pause=ms=>new Promise(r=>setTimeout(r,ms));
const profile=resolve('.qa/readme-browser-'+Date.now());mkdirSync(profile,{recursive:true});mkdirSync('docs/images',{recursive:true});
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--disable-extensions','--disable-gpu','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
let ws,seq=0;const pending=new Map(),errors=[];
const send=(method,params={})=>new Promise((resolve,reject)=>{const id=++seq;pending.set(id,{resolve,reject});ws.send(JSON.stringify({id,method,params}));});
const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(r.exceptionDetails.text+' '+JSON.stringify(r.exceptionDetails.exception));return r.result.value;};
const scenarios=[
 {name:'desktop',kind:'desktop',width:1360,height:780},
 {name:'modes',kind:'modes',width:1440,height:580},
 {name:'overview',page:'overview'},
 {name:'compare',page:'compare'},
 {name:'analysis',page:'analysis',hover:true},
 {name:'analysis-light',page:'analysis',theme:'light',hover:true},
 {name:'candles',page:'analysis',candles:true},
 {name:'calendar',page:'calendar',calendar:true,theme:'light',height:1260},
 {name:'history',page:'history',theme:'light'},
 {name:'alerts',page:'alerts'},
 {name:'desktop-reminders',kind:'notices',width:1100,height:560},
 {name:'close-window',kind:'close',width:800,height:540},
 {name:'settings',page:'settings'},
 {name:'updates',page:'settings',update:true},
 {name:'mobile-overview',page:'overview',web:true,width:390,height:900},
 {name:'mobile-analysis',page:'analysis',web:true,width:390,height:900},
];
try{
 let port;for(let i=0;i<100;i++){try{port=readFileSync(profile+'/DevToolsActivePort','utf8').split('\n')[0];if(/^\d+$/.test(port))break;}catch{}await pause(100);}
 if(!port)throw Error('Headless browser did not start');
 const target=await(await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();
 ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
 ws.onmessage=e=>{const v=JSON.parse(e.data);if(v.id){const p=pending.get(v.id);pending.delete(v.id);if(v.error)p?.reject(Error(v.error.message));else p?.resolve(v.result);}if(v.method==='Runtime.exceptionThrown')errors.push(v.params.exceptionDetails);};
 await send('Page.enable');await send('Runtime.enable');
 const report=[];
 for(const shot of scenarios.filter(s=>!process.env.AURUM_CAPTURE_ONLY||process.env.AURUM_CAPTURE_ONLY.split(',').includes(s.name))){
  const width=shot.width||1440,height=shot.height||1060;
  await send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:Boolean(shot.web)});
  const query=new URLSearchParams({kind:shot.kind||'app',theme:shot.theme||'dark',...(shot.web?{web:'true'}:{})});
  await send('Page.navigate',{url:'http://127.0.0.1:4174/promo/screenshots/index.html?'+query+'#'+(shot.page||'overview')});
  let ready=false;
  for(let i=0;i<100;i++){if(await evaluate(`Boolean(window.readmeReady&&document.querySelector('.app-shell,.doc-gallery,.doc-float,[role=dialog]'))`)){ready=true;break;}await pause(150);}
  if(!ready)throw Error('Fixture failed '+shot.name+': '+JSON.stringify(errors));
  if(shot.kind==='modes')for(let i=0;i<60;i++){if(await evaluate(`[...document.querySelectorAll('iframe')].length===4&&[...document.querySelectorAll('iframe')].every(f=>f.contentDocument?.querySelector('.gold-peek'))`))break;await pause(150);}
  await pause(900);
  await evaluate(`document.fonts.ready.then(()=>{document.querySelectorAll('.demo-card strong').forEach(e=>e.textContent='演示行情');return true})`);
  if(shot.calendar){await evaluate(`document.querySelector('button[aria-label="上个月"]')?.click()`);await pause(250);await evaluate(`[...document.querySelectorAll('.calendar-day')].find(b=>b.getAttribute('aria-label')?.startsWith('2026-11-25'))?.click()`);await pause(200);}
  if(shot.candles){await evaluate(`[...document.querySelectorAll('.chart-tabs button')].find(b=>b.textContent.includes('日')&&b.textContent.includes('K'))?.click()`);await pause(600);}
  if(shot.hover){const box=await evaluate(`(()=>{const r=document.querySelector('.chart-canvas').getBoundingClientRect();return{x:r.x+r.width*.68,y:r.y+r.height*.43}})()`);await send('Input.dispatchMouseEvent',{type:'mouseMoved',...box});await pause(250);}
  if(shot.update){await evaluate(`document.querySelector('.update-entry button')?.click()`);await pause(350);await evaluate(`document.querySelector('.update-footer .button-primary')?.click()`);await pause(350);}
  const state=await evaluate(`({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,title:document.querySelector('.page-heading h1')?.textContent,prices:[...document.querySelectorAll('.bank-card-value')].map(e=>e.textContent),stamp:document.querySelector('#docstamp')?.textContent,images:[...document.images].every(i=>i.complete&&i.naturalWidth>0),charts:document.querySelectorAll('.chart-canvas canvas').length})`);
  if(state.scrollWidth>width+1||!state.stamp||!state.images)throw Error('Screenshot integrity failed '+shot.name+JSON.stringify(state));
  if(shot.name==='overview'&&(state.prices.length!==6||state.prices.some(p=>!/[0-9]+\.[0-9]{2}/.test(p))))throw Error('Missing demo quotes');
  if(['analysis','analysis-light','candles','compare','mobile-analysis'].includes(shot.name)&&!state.charts)throw Error('Missing chart '+shot.name);
  if(shot.update&&!await evaluate(`document.querySelector('[role="dialog"]')?.textContent.includes('签名校验通过')`))throw Error('Update screenshot is not in verified mock state');
  const image=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});writeFileSync('docs/images/'+shot.name+'.png',Buffer.from(image.data,'base64'));
  report.push({name:shot.name,...state});console.log('Captured '+shot.name);
 }
 if(errors.length)throw Error('Browser exceptions: '+JSON.stringify(errors));
 writeFileSync('.qa/readme-capture-report.json',JSON.stringify(report,null,2));
}finally{if(ws?.readyState===1){try{await send('Browser.close');}catch{}}ws?.close();chrome.kill();}
