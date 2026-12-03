import React,{useState} from 'react'
import {createRoot} from 'react-dom/client'
import DesktopNoticeWindow,{DesktopNoticeCard,TimedNotice} from '../../src/components/DesktopNotice'
import {mockIPC} from '@tauri-apps/api/mocks'
import {emit} from '@tauri-apps/api/event'
import type {DesktopNotice} from '../../src/components/DesktopNotice'
import {ClosePrompt} from '../../src/components/WindowBehavior'
import '../../src/styles.css'
import '../../src/desktop-v04.css'
import '../../src/desktop-v05.css'
import '../../src/desktop-v1.css'
import '../../src/desktop-notices.css'
const params=new URLSearchParams(location.search),kind=params.get('kind')||'notice'
document.documentElement.dataset.theme=params.get('theme')||'dark'
document.documentElement.dataset.platform='desktop'
const demo:DesktopNotice={id:'demo',eventId:null,title:'价格提醒',message:'固定演示数据，不代表真实触发',bank:'广发银行',side:'buy',price:781.19,target:781,direction:'above',test:true}
let nativeItems=[demo]
if(kind==='window'){
  document.documentElement.classList.add('native-notification')
  if(params.has('noFrames'))window.requestAnimationFrame=()=>0
  const qa={visible:false,fits:0,rejected:0}
  ;(window as any).__noticeQA=qa
  mockIPC(async(command,args:any)=>{
    if(command==='notice_snapshot')return {notices:nativeItems,theme:params.get('theme')||'dark'}
    if(command==='notice_fit'){
      qa.fits++
      if(!nativeItems.length||JSON.stringify(args.ids)!==JSON.stringify(nativeItems.map(n=>n.id))){qa.rejected++;if(!nativeItems.length)qa.visible=false;return false}
      if(!Number.isFinite(args.height)||args.height<80||args.height>1100)throw '提醒尺寸无效'
      if(params.has('fitError'))throw '模拟窗口适配失败'
      qa.visible=true;document.documentElement.dataset.fitted=String(args.height);return true
    }
    if(command==='notice_rendered'){document.documentElement.dataset.rendered=JSON.stringify(args.ids);return}
    if(command==='notice_dismiss'){nativeItems=[];qa.visible=false;await emit('desktop-notices',{notices:nativeItems,theme:params.get('theme')||'dark'});return}
  },{shouldMockEvents:true})
}
function Fixture(){
  const [items,setItems]=useState(kind==='timed'?[demo]:[demo,{...demo,id:'real',test:false,bank:'浙商银行',price:780.52,target:780.6,direction:'below'}])
  const [open,setOpen]=useState(true),[remember,setRemember]=useState(false)
  if(kind==='window')return <div style={{width:392,margin:'30px auto'}}><DesktopNoticeWindow/></div>
  if(kind==='close')return <ClosePrompt open={open} onOpenChange={setOpen} onChoose={action=>{document.documentElement.dataset.choice=action+':'+remember;setOpen(false)}} remember={remember} onRemember={setRemember}/>
  return <div style={{width:392,maxWidth:'calc(100% - 24px)',margin:'30px auto'}}><p style={{color:'var(--muted)',fontSize:13,marginBottom:15}}>Aurum · 桌面提醒展示 · 演示数据</p><div className="desktop-notice-stack">{items.map(notice=>{const Card=kind==='timed'?TimedNotice:DesktopNoticeCard;return <Card key={notice.id} notice={notice} onClose={()=>setItems(v=>v.filter(n=>n.id!==notice.id))} onOpen={()=>{document.documentElement.dataset.opened=notice.id}}/>})}</div></div>
}
createRoot(document.getElementById('root')!).render(<React.StrictMode><Fixture/></React.StrictMode>)
