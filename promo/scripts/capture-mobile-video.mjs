import {spawn} from 'node:child_process';
import {readFileSync,writeFileSync,mkdirSync} from 'node:fs';
import {resolve} from 'node:path';
const url='http://127.0.0.1:4174/promo/screenshots/index.html?kind=app&web=true&theme=dark';
const profile=resolve('.qa/film-mobile-browser-'+Date.now());mkdirSync(profile,{recursive:true});
const browser=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',['--headless=new','--mute-audio','--disable-extensions','--no-first-run','--no-default-browser-check','--remote-debugging-port=0','--user-data-dir='+profile,'about:blank'],{windowsHide:true,stdio:'ignore'});
const pause=ms=>new Promise(r=>setTimeout(r,ms));let ws,id=0;const pending=new Map(),errors=[];
const send=(method,params={})=>new Promise((resolve,reject)=>{const n=++id;pending.set(n,{resolve,reject});ws.send(JSON.stringify({id:n,method,params}));});
const evaluate=async expression=>{const r=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});if(r.exceptionDetails)throw Error(JSON.stringify(r.exceptionDetails));return r.result.value;};
try{
 let port;for(let i=0;i<100;i++){try{port=readFileSync(profile+'/DevToolsActivePort','utf8').split('\n')[0];if(/^\d+$/.test(port))break;}catch{}await pause(100);}
 const target=await(await fetch('http://127.0.0.1:'+port+'/json/new?about:blank',{method:'PUT'})).json();ws=new WebSocket(target.webSocketDebuggerUrl);await new Promise((r,j)=>{ws.onopen=r;ws.onerror=j;});
 ws.onmessage=e=>{const v=JSON.parse(e.data);if(v.id){const p=pending.get(v.id);pending.delete(v.id);if(v.error)p?.reject(Error(v.error.message));else p?.resolve(v.result);}if(v.method==='Runtime.exceptionThrown')errors.push(v.params.exceptionDetails);};

 await send('Page.enable');await send('Runtime.enable');await send('Page.bringToFront');
 const click=async selector=>{const b=await evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});const r=e.getBoundingClientRect();return {x:r.x+r.width/2,y:r.y+r.height/2}})()`);await send('Input.dispatchMouseEvent',{type:'mousePressed',...b,button:'left',clickCount:1});await send('Input.dispatchMouseEvent',{type:'mouseReleased',...b,button:'left',clickCount:1});await pause(120);};
 const load=async(kind,theme)=>{await send('Emulation.setDeviceMetricsOverride',{width:kind==='close'?1000:480,height:900,deviceScaleFactor:1,mobile:false});await send('Page.navigate',{url:url+'?kind='+kind+'&theme='+theme});let ready=false;for(let i=0;i<100;i++){if(await evaluate(`Boolean(document.querySelector(${JSON.stringify(kind==='close'?'[role=dialog]':'.desktop-notice-card')}))`)){ready=true;break;}await pause(100);}if(!ready)throw Error('Fixture did not load '+kind);await pause(350);};
 mkdirSync('promo/public',{recursive:true});
 const results=[];
 for(const name of ['mobile-overview','mobile-analysis','mobile-analysis-point']){
  await send('Emulation.setDeviceMetricsOverride',{width:390,height:900,deviceScaleFactor:1,mobile:true});
  await send('Emulation.setTouchEmulationEnabled',{enabled:true,maxTouchPoints:1});
  await send('Page.navigate',{url:url+'#'+(name==='mobile-overview'?'overview':'analysis')});
  let ready=false;for(let i=0;i<100;i++){if(await evaluate("Boolean(window.readmeReady&&document.querySelector('.app-shell'))")){ready=true;break}await pause(150)}
  if(!ready)throw Error('Mobile film fixture failed '+name);
  await pause(1000);await evaluate("document.fonts.ready.then(()=>{document.getElementById('docstamp')?.remove();return true})");
  if(name==='mobile-analysis-point'){
   const point=await evaluate(`(()=>{const r=document.querySelector('.chart-canvas').getBoundingClientRect();return{x:r.x+r.width*.73,y:r.y+r.height*.48}})()`);
   await send('Input.dispatchTouchEvent',{type:'touchStart',touchPoints:[{...point,radiusX:2,radiusY:2,force:1,id:1}]});
   await pause(80);await send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]});await pause(250);
   const readout=await evaluate("document.querySelector('.chart-point-readout')?.textContent||''");
   if(!/\d+\.\d{2}/.test(readout))throw Error('Actual mobile point readout missing: '+readout);
   await evaluate("document.activeElement?.blur()");
  }
  const state=await evaluate(`({width:innerWidth,scrollWidth:document.documentElement.scrollWidth,title:document.querySelector('h1')?.textContent,readout:document.querySelector('.chart-point-readout')?.textContent,columns:getComputedStyle(document.querySelector('.bank-grid')||document.body).gridTemplateColumns})`);
  if(state.scrollWidth>390)throw Error('Mobile screenshot overflows');
  const image=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:false});writeFileSync('promo/public/'+name+'.png',Buffer.from(image.data,'base64'));
  results.push({name,...state});console.log(JSON.stringify(results.at(-1)));
 }
 if(errors.length)throw Error(JSON.stringify(errors));writeFileSync('.qa/film-mobile-capture.json',JSON.stringify(results,null,2));
}finally{if(ws?.readyState===1){try{await send('Browser.close')}catch{}}ws?.close();browser.kill();}
