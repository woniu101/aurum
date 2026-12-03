import { useEffect, useRef, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { ArrowUpRight, X, Clock3, Info, ChevronUp, ChevronDown } from 'lucide-react'
import { ReminderBell } from './ReminderIndicator'
export interface DesktopNotice { id:string;eventId:string|null;title:string;message:string;bank:string;side:string;price:number;target:number;direction:string;test:boolean }
const TEST_NOTICE_TITLE='Aurum · 桌面提醒测试'
export function DesktopNoticeCard({notice,onClose,onOpen,onCollapse}:{notice:DesktopNotice;onClose:()=>void;onOpen:()=>void;onCollapse?:()=>void}) {
  return <article className="desktop-notice-card" aria-label={notice.test?'桌面提醒测试':notice.title}>
    <header><span className="desktop-notice-symbol"><ReminderBell size={21} unread={!notice.test}/></span><strong>{notice.test?TEST_NOTICE_TITLE:'Aurum · 价格提醒'}</strong><span className="desktop-notice-tag">{notice.test?'演示数据':'已触发'}</span><button className="icon-button" aria-label="关闭这条桌面提醒" onClick={onClose}><X size={17}/></button></header>
    <div className="desktop-notice-bank">{notice.bank}<span>{notice.side==='sell'?'赎回价':'买入价'}</span></div>
    <div className="desktop-notice-target"><span>{notice.direction==='below'?'低于或等于':'高于或等于'}</span><strong>{notice.target.toFixed(2)}<small>元/克</small></strong></div>
    <div className="desktop-notice-current"><span>当前报价 <b>{notice.price.toFixed(2)}</b></span><span>{notice.test?'非真实触发':'已达到目标'}</span></div>
    {notice.test&&<p className="desktop-notice-test"><Info size={13}/>仅测试展示，不新增提醒记录</p>}
    <footer>{onCollapse?<button onClick={onCollapse}><ChevronUp size={14}/>收起详情</button>:<span><Clock3 size={13}/>自动收起 · 悬停暂停</span>}<button onClick={onOpen}>提醒中心<ArrowUpRight size={14}/></button></footer>
  </article>
}
export function DesktopNoticeBanner({notice,onClose,onOpen,onExpand}:{notice:DesktopNotice;onClose:()=>void;onOpen:()=>void;onExpand:()=>void}){
  return <article className="desktop-notice-card desktop-notice-banner" aria-label={notice.test?'桌面提醒测试':notice.title}>
    <span className="desktop-notice-symbol"><ReminderBell size={23} unread={!notice.test}/></span>
    <div className="desktop-notice-summary"><strong>{notice.test?TEST_NOTICE_TITLE:`${notice.bank}${notice.side==='sell'?'赎回价':'买入价'}已达到目标`}</strong><p>{notice.test?'演示数据 · ':''}当前 {notice.price.toFixed(2)} · 目标 {notice.direction==='below'?'≤':'≥'} {notice.target.toFixed(2)} 元/克</p></div>
    <button className="icon-button" aria-label="关闭这条桌面提醒" onClick={onClose}><X size={17}/></button>
    <div className="desktop-notice-banner-actions"><button onClick={onExpand}>查看详情<ChevronDown size={13}/></button><button onClick={onOpen}>提醒中心<ArrowUpRight size={13}/></button></div>
  </article>
}
export function TimedNotice({notice,onClose,onOpen}:{notice:DesktopNotice;onClose:()=>void;onOpen:()=>void}){
  const remaining=useRef(10000),[hovered,setHovered]=useState(false),[focused,setFocused]=useState(false),[expanded,setExpanded]=useState(false)
  const close=useRef(onClose);close.current=onClose
  useEffect(()=>{if(hovered||focused)return;const started=performance.now();const timer=setTimeout(()=>close.current(),remaining.current);return()=>{clearTimeout(timer);remaining.current=Math.max(0,remaining.current-(performance.now()-started))}},[notice.id,hovered,focused])
  return <div onMouseEnter={()=>setHovered(true)} onMouseLeave={()=>setHovered(false)} onFocus={()=>setFocused(true)} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node))setFocused(false)}}>{expanded?<DesktopNoticeCard notice={notice} onClose={onClose} onOpen={onOpen} onCollapse={()=>setExpanded(false)}/>:<DesktopNoticeBanner notice={notice} onClose={onClose} onOpen={onOpen} onExpand={()=>setExpanded(true)}/>}</div>
}
export default function DesktopNoticeWindow(){
  const [notices,setNotices]=useState<DesktopNotice[]>([])
  const root=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    let alive=true,updates=0
    const update=(data:{notices:DesktopNotice[];theme:string})=>{if(!alive)return;document.documentElement.dataset.theme=data.theme;setNotices(data.notices)}
    const listener=listen<{notices:DesktopNotice[];theme:string}>('desktop-notices',e=>{updates++;update(e.payload)})
    void listener.then(async()=>{const before=updates;const snapshot=await invoke<{notices:DesktopNotice[];theme:string}>('notice_snapshot');if(before===updates)update(snapshot)}).catch(console.error)
    return()=>{alive=false;void listener.then(off=>off()).catch(console.error)}
  },[])
  useEffect(()=>{
    if(!root.current||!notices.length)return
    let active=true,frame=0
    const ids=notices.map(n=>n.id)
    // Hidden WebViews can suspend animation frames; layout must also work before showing.
    const fit=()=>{clearTimeout(frame);frame=window.setTimeout(()=>{
      if(!active||!root.current)return
      const height=Math.ceil(root.current.getBoundingClientRect().height)
      // An empty or transient layout must never reopen the transparent native window.
      if(!Number.isFinite(height)||height<80||height>1100)return
      void invoke<boolean>('notice_fit',{height,ids}).then(visible=>{
        if(active&&visible)return invoke('notice_rendered',{ids})
      }).catch(console.error)
    })}
    const observer=new ResizeObserver(fit);observer.observe(root.current);fit()
    return()=>{active=false;clearTimeout(frame);observer.disconnect()}
  },[notices])
  const command=(name:string,id:string)=>void invoke(name,{id}).catch(console.error)
  if(!notices.length)return null
  return <div ref={root} className="desktop-notice-stack" aria-live="polite">{notices.map(notice=><TimedNotice key={notice.id} notice={notice} onClose={()=>command('notice_dismiss',notice.id)} onOpen={()=>command('notice_open',notice.id)}/>)}</div>
}
