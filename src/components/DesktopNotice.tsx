import { useEffect, useRef, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { ArrowUpRight, X, Clock3, Info } from 'lucide-react'
import { ReminderBell } from './ReminderIndicator'
export interface DesktopNotice { id:string;eventId:string|null;title:string;message:string;bank:string;side:string;price:number;target:number;direction:string;test:boolean }
export function DesktopNoticeCard({notice,onClose,onOpen}:{notice:DesktopNotice;onClose:()=>void;onOpen:()=>void}) {
  return <article className="desktop-notice-card" aria-label={notice.test?'桌面提醒测试':notice.title}>
    <header><span className="desktop-notice-symbol"><ReminderBell size={21} unread={!notice.test}/></span><strong>{notice.test?'Aurum · 通知测试':'Aurum · 价格提醒'}</strong><span className="desktop-notice-tag">{notice.test?'演示数据':'已触发'}</span><button className="icon-button" aria-label="关闭这条桌面提醒" onClick={onClose}><X size={17}/></button></header>
    <div className="desktop-notice-bank">{notice.bank}<span>{notice.side==='sell'?'赎回价':'买入价'}</span></div>
    <div className="desktop-notice-target"><span>{notice.direction==='below'?'低于或等于':'高于或等于'}</span><strong>{notice.target.toFixed(2)}<small>元/克</small></strong></div>
    <div className="desktop-notice-current"><span>当前报价 <b>{notice.price.toFixed(2)}</b></span><span>{notice.test?'非真实触发':'已达到目标'}</span></div>
    {notice.test&&<p className="desktop-notice-test"><Info size={13}/>仅测试展示，不新增提醒记录</p>}
    <footer><span><Clock3 size={13}/>自动收起 · 悬停暂停</span><button onClick={onOpen}>查看提醒<ArrowUpRight size={14}/></button></footer>
  </article>
}
export function TimedNotice({notice,onClose,onOpen}:{notice:DesktopNotice;onClose:()=>void;onOpen:()=>void}){
  const remaining=useRef(10000),[hovered,setHovered]=useState(false),[focused,setFocused]=useState(false)
  const close=useRef(onClose);close.current=onClose
  useEffect(()=>{if(hovered||focused)return;const started=performance.now();const timer=setTimeout(()=>close.current(),remaining.current);return()=>{clearTimeout(timer);remaining.current=Math.max(0,remaining.current-(performance.now()-started))}},[notice.id,hovered,focused])
  return <div onMouseEnter={()=>setHovered(true)} onMouseLeave={()=>setHovered(false)} onFocus={()=>setFocused(true)} onBlur={e=>{if(!e.currentTarget.contains(e.relatedTarget as Node))setFocused(false)}}><DesktopNoticeCard notice={notice} onClose={onClose} onOpen={onOpen}/></div>
}
export default function DesktopNoticeWindow(){
  const [notices,setNotices]=useState<DesktopNotice[]>([]),[error,setError]=useState('')
  const root=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    let alive=true
    const update=(data:{notices:DesktopNotice[];theme:string})=>{if(!alive)return;document.documentElement.dataset.theme=data.theme;setNotices(data.notices);setError('')}
    const listener=listen<{notices:DesktopNotice[];theme:string}>('desktop-notices',e=>update(e.payload))
    void listener.then(()=>invoke<{notices:DesktopNotice[];theme:string}>('notice_snapshot')).then(update).catch(e=>setError(String(e)))
    return()=>{alive=false;void listener.then(off=>off())}
  },[])
  useEffect(()=>{
    if(!root.current||!notices.length)return
    const fit=()=>void invoke('notice_fit',{height:Math.ceil(root.current!.getBoundingClientRect().height)}).catch(e=>setError(String(e)))
    const observer=new ResizeObserver(fit);observer.observe(root.current);fit();return()=>observer.disconnect()
  },[notices.length])
  useEffect(()=>{if(notices.length)void invoke('notice_rendered',{ids:notices.map(n=>n.id)}).catch(e=>setError(String(e)))},[notices])
  const command=(name:string,id:string)=>void invoke(name,{id}).catch(e=>setError(String(e)))
  return <div ref={root} className="desktop-notice-stack" aria-live="polite">{notices.map(notice=><TimedNotice key={notice.id} notice={notice} onClose={()=>command('notice_dismiss',notice.id)} onOpen={()=>command('notice_open',notice.id)}/>)}{error&&<p role="alert">{error}</p>}</div>
}
