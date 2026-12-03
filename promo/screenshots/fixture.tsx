import React from 'react'
import {createRoot} from 'react-dom/client'
import {mockIPC} from '@tauri-apps/api/mocks'
import {emit} from '@tauri-apps/api/event'
import '../../src/styles.css'
import '../../src/floating.css'
import '../../src/desktop-v04.css'
import '../../src/desktop-v05.css'
import '../../src/desktop-v1.css'
import '../../src/mobile.css'
import '../../src/updates.css'
import '../../src/desktop-notices.css'

const params=new URLSearchParams(location.search),kind=params.get('kind')||'app',theme=params.get('theme')||'dark',web=params.get('web')==='true'
const NOW=Date.parse('2026-12-03T20:36:08+08:00'),RealDate=Date
// A fixed demo clock belongs only to this isolated screenshot fixture.
// @ts-ignore Date constructor overloads are forwarded unchanged.
globalThis.Date=class extends RealDate {constructor(...args:any[]){super(...(args.length?args:[NOW]) as [any])} static now(){return NOW}} as DateConstructor
const ids=['cgb','czb','cib','cmbc','cncb','icbc'],prices=[781.19,781.24,781.08,781.15,781.56,780.96],previous=[773.5,773.43,773.96,773.57,773.59,781.90]
const date=(v:number)=>new RealDate(v).toISOString().slice(0,10)
const day='2026-12-03'
const snapshot:any={quotes:{},trends:{},bars:{},errors:{},rules:[
 {id:'watch-cgb',bankId:'cgb',side:'buy',value:782,direction:'above',enabled:true,oneShot:false,desktop:true,sound:false},
 {id:'done-cgb',bankId:'cgb',side:'buy',value:781,direction:'above',enabled:false,triggered:true,oneShot:true,desktop:true,sound:false},
 {id:'watch-czb',bankId:'czb',side:'buy',value:779.8,direction:'below',enabled:true,oneShot:false,desktop:true,sound:false}
],events:[{id:'demo-1',ruleId:'done-cgb',bankId:'cgb',side:'buy',price:781.19,target:781,time:NOW-1800000,sourceTime:NOW-1800000,message:'广发银行买入价 ¥781.19，已高于或等于 ¥781.00',read:false,delivery:'演示触发记录'}],settings:{theme,bank:'cgb',side:'buy',floatMode:params.get('mode')||'chart',floating:true,taskbar:true,taskbarLayout:'compact',redUp:true,interval:'2',updateAutoCheck:false,notifyDesktop:false,notifySound:false,silent:true,opacity:96},updatedAt:NOW}
for(let b=0;b<ids.length;b++){
 const id=ids[b],offset=prices[b]-781.19
 snapshot.quotes[id]={bankId:id,buy:prices[b],sell:Number((prices[b]-3.5).toFixed(2)),previous:previous[b],sellPrevious:previous[b]-3.5,timestamp:NOW,receivedAt:NOW}
 const minutes=[...Array.from({length:120},(_,i)=>i),...Array.from({length:697},(_,i)=>540+i)]
 const base=minutes.map((minute,i)=>{const n=i/(minutes.length-1);let price=773.5+n*7.69+Math.sin(n*19)*1.22+Math.sin(n*86)*.24-Math.exp(-Math.pow((n-.29)/.09,2))*5.8; if(i===minutes.length-1)price=781.19;return {time:day+' '+String(Math.floor(minute/60)).padStart(2,'0')+':'+String(minute%60).padStart(2,'0')+':00',price:Number((price+offset).toFixed(2))}})
 snapshot.trends[id+':buy']=base
 snapshot.trends[id+':sell']=base.map(p=>({...p,price:Number((p.price-3.5).toFixed(2))}))
 snapshot.trends[id+':five']=Array.from({length:5},(_,j)=>base.filter((_,i)=>i%12===0).map(p=>({...p,time:date(RealDate.parse(day+'T00:00:00Z')-(4-j)*86400000)+p.time.slice(10),price:Number((p.price-(4-j)*1.13).toFixed(2))}))).flat()
 let prev=655
 snapshot.bars[id]=Array.from({length:365},(_,i)=>{const d=new RealDate(RealDate.parse(day+'T00:00:00Z')-(364-i)*86400000),weekend=d.getUTCDay()===0||d.getUTCDay()===6;let close=655+i*.34+Math.sin(i*.19)*7+Math.sin(i*.7)*1.7+offset;if(i===363)close=previous[b];if(i===364)close=prices[b];const open=prev+(weekend?0:.36*Math.sin(i)),row={date:date(d.getTime()),open:Number(open.toFixed(2)),close:Number(close.toFixed(2)),high:Number((Math.max(open,close)+2.1).toFixed(2)),low:Number((Math.min(open,close)-1.8).toFixed(2)),change:Number(((close/prev-1)*100).toFixed(2)),weekend};prev=close;return row})
}
if(!web){
 (window as any).isTauri=true
 mockIPC(async(cmd,args:any)=>{
  if(cmd==='snapshot')return snapshot
  if(cmd==='set_setting'){snapshot.settings[args.key]=args.value;await emit('market',{settings:{...snapshot.settings}});return}
  if(cmd==='set_rules'){snapshot.rules=args.rules;await emit('market',{rules:snapshot.rules});return}
  if(cmd==='taskbar_status')return {embedded:true,message:'已嵌入任务栏 · 跟随系统配色'}
  if(cmd==='update_check')return {installed:true,published:true,version:'1.1.0',notes:'演示更新说明，用于展示更新界面。\n\n优化图表交互与阅读体验。\n改善价格提醒与桌面显示。'}
  if(cmd==='update_download'){await emit('update-progress',{received:4500000,total:4500000});return}
  if(cmd==='acknowledge_alert'){snapshot.events=snapshot.events.map((e:any)=>({...e,read:true}));await emit('market',{events:snapshot.events});return}
 },{shouldMockEvents:true})
}else{
 snapshot.settings.apiUrl='https://aurum-api.pages.dev'
 const {save}=await import('../../src/platform/storage')
 await save('preferences',{settings:snapshot.settings,rules:snapshot.rules,events:snapshot.events})
 await save('market',snapshot)
 window.fetch=async(input:any)=>{
  const u=new URL(typeof input==='string'?input:input.url,location.origin),bank=u.searchParams.get('bank')||'cgb',side=u.searchParams.get('side')||'buy'
  const value=u.pathname==='/health'?{ok:true}:u.pathname.endsWith('/quotes')?{quotes:snapshot.quotes,errors:{}}:u.pathname.endsWith('/history')?{bars:snapshot.bars[bank]}:{points:snapshot.trends[bank+(u.pathname.endsWith('/five')?':five':':'+side)]}
  return new Response(JSON.stringify(value),{headers:{'Content-Type':'application/json'}})
 }
}
document.documentElement.dataset.theme=theme
document.documentElement.dataset.platform=web?'web':'desktop'
const {initialize}=await import('../../src/market')
await initialize()
const {default:App}=await import('../../src/App')
const {FloatingCard}=await import('../../src/components/Floating')
const {DesktopNoticeBanner,DesktopNoticeCard}=await import('../../src/components/DesktopNotice')
const {ClosePrompt}=await import('../../src/components/WindowBehavior')
const style=document.createElement('style');style.textContent=`#docstamp{position:fixed;right:16px;bottom:10px;z-index:100000;padding:6px 12px;border:1px solid #d6b47855;border-radius:6px;background:#181c23f2;color:#d6b478;font:12px 'Microsoft YaHei',sans-serif;pointer-events:none}.doc-gallery{max-width:1360px;margin:auto;padding:44px 38px;color:var(--text)}.doc-gallery h1{font-size:30px;margin:0 0 12px}.doc-gallery p{font-size:16px;color:var(--secondary)}.mode-grid{display:flex;justify-content:space-between;gap:16px;margin-top:30px}.mode-grid section{text-align:center}.mode-grid iframe{display:block;border:0;width:100%;height:368px}.mode-grid h2{font-size:22px;margin-top:10px}.native-row{display:flex;justify-content:center;align-items:center;gap:60px;margin-top:42px}.native-row figure{margin:0;padding:28px;background:#1f2e3f;border-radius:12px;border:1px solid var(--line)}.native-row figure:nth-child(2){background:#e6edf4}.native-row img{display:block;height:80px;width:auto}.native-row figcaption{margin-top:18px;font-size:16px;color:#d6b478}.doc-desktop{display:flex;gap:65px;align-items:center;justify-content:center;margin-top:35px}.doc-desktop>div:first-child{width:390px}.doc-desktop h2{font-size:25px;margin-bottom:18px}.doc-desktop p{line-height:1.9}.doc-desktop .gold-peek{box-shadow:var(--shadow)}.doc-float{height:100vh;display:flex;align-items:center;justify-content:center}body:has(.doc-float){min-width:0}`;document.head.append(style)
if(web){style.textContent+=`#docstamp{top:16px;bottom:auto;right:88px;padding:4px 7px;font-size:9px}` }
const stamp=<div id="docstamp">{web?'演示数据 · 功能截图':'演示数据 · 实际页面与组件截图'}</div>
const noop=()=>{}
let view:React.ReactNode=<App/>
if(kind==='notices'){
 const notice:any={id:'doc-notice',eventId:'demo-1',title:'Aurum 价格提醒',message:'广发银行买入价已达到目标',bank:'广发银行',side:'buy',price:781.19,target:781,direction:'above',test:false}
 view=<main className="doc-gallery"><h1>到价提醒，按需展开。</h1><p>同一条提醒的两种状态 · 简短横条 → 点击查看详情</p><div style={{display:'grid',gridTemplateColumns:'392px 42px 392px',gap:28,alignItems:'center',justifyContent:'center',marginTop:28}}><div><h2 style={{fontSize:18,margin:'0 0 18px'}}>01 · 简短提醒</h2><DesktopNoticeBanner notice={notice} onClose={noop} onOpen={noop} onExpand={noop}/></div><div style={{fontSize:30,color:'var(--gold)'}}>→</div><div><h2 style={{fontSize:18,margin:'0 0 18px'}}>02 · 展开详情</h2><DesktopNoticeCard notice={notice} onClose={noop} onOpen={noop} onCollapse={noop}/></div></div></main>
}
if(kind==='close')view=<ClosePrompt open onOpenChange={noop} onChoose={noop} remember={false} onRemember={noop}/>
if(kind==='floating')view=<div className="doc-float"><FloatingCard onSettings={noop} onExpand={noop}/></div>
if(kind==='modes')view=<main className="doc-gallery"><h1>四种速览，刚好适合你。</h1><p>极简 · 简洁 · 双价 · 走势</p><div className="mode-grid">{['micro','price','dual','chart'].map((mode,i)=><section key={mode} style={{width:[200,270,320,380][i]}}><iframe src={'/promo/screenshots/index.html?kind=floating&mode='+mode+'&theme='+theme}/><h2>{['极简','简洁','双价','走势'][i]}</h2></section>)}</div></main>
if(kind==='desktop')view=<main className="doc-gallery"><h1>在忙，也能瞄一眼。</h1><p>置顶金价速览与原生任务栏报价</p><div className="doc-desktop"><div><h2>让金价，留在视线里。</h2><p>解锁后拖动，锁定后固定位置。<br/>无需切换窗口，价格就在这里。</p><p>Windows 10 主屏标准水平任务栏</p></div><FloatingCard onSettings={noop} onExpand={noop}/></div><div className="native-row">{['dark','light'].map(t=><figure key={t}><img src={'/.qa/taskbar-b-native/taskbar-'+t+'-192-1.png'}/><figcaption>{t==='dark'?'深色任务栏':'浅色任务栏'} · 原生绘制输出</figcaption></figure>)}</div></main>
createRoot(document.getElementById('root')!).render(<>{view}{kind!=='floating'&&stamp}</>)
;(window as any).readmeReady=true
