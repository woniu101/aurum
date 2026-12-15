import { useCallback, useEffect, useRef, useState } from 'react'
import { createPortal } from 'react-dom'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { ArrowRight, ArrowUpRight, Check, Download, RefreshCw, ShieldCheck, TriangleAlert, X } from 'lucide-react'
import { Button, Modal, Switch } from './ui'
import { usePreference } from '../market'
import { VERSION } from '../version'

type Phase = 'idle'|'checking'|'available'|'downloading'|'ready'|'installing'|'current'|'error'
type Release = {installed:boolean;published:boolean;version:string|null;notes:string|null}
export function Updates({visible}:{visible:boolean}) {
  const [auto,setAuto]=usePreference('updateAutoCheck',true), [lastCheck,setLastCheck]=usePreference('updateLastCheck',0), [skipped,setSkipped]=usePreference('updateSkipVersion','')
  const [phase,setPhase]=useState<Phase>('idle'), [release,setRelease]=useState<Release|null>(null), [error,setError]=useState('')
  const [open,setOpen]=useState(false), [nudge,setNudge]=useState(false), [slot,setSlot]=useState<HTMLElement|null>(null)
  const [progress,setProgress]=useState({received:0,total:0})
  const busy=useRef(false), lastCheckRef=useRef(lastCheck)
  lastCheckRef.current=lastCheck
  const work=phase==='checking'||phase==='downloading'||phase==='installing'
  const check=useCallback(async(manual:boolean)=>{
    if(busy.current||phase==='ready')return
    busy.current=true;try{localStorage.setItem('aurum:attempt',String(Date.now()))}catch{/* optional retry backoff */}setNudge(false);setPhase('checking');setError('');if(manual)setOpen(true)
    try {
      const found=await invoke<Release>('update_check');setRelease(found);setLastCheck(Date.now())
      setPhase(found.version?'available':'current')
      if(found.version&&found.version!==skipped&&!manual)setNudge(true)
    }catch(e){setRelease(null);setError(String(e));setPhase('error')}
    finally{busy.current=false}
  },[skipped,setLastCheck,phase])
  const checkRef=useRef(check);checkRef.current=check
  useEffect(()=>{setSlot(visible?document.getElementById('update-settings-slot'):null)},[visible])
  useEffect(()=>{
    let disposed=false,unlisten:(()=>void)|undefined
    void listen<{received:number;total:number|null}>('update-progress',e=>{if(!disposed)setProgress({received:e.payload.received,total:e.payload.total||0})}).then(fn=>{if(disposed)fn();else unlisten=fn})
    return()=>{disposed=true;unlisten?.()}
  },[])
  useEffect(()=>{
    if(!auto||phase==='ready'||phase==='installing')return
    const daily=()=>{
      let attempt=0
      try { attempt=Number(localStorage.getItem('aurum:attempt'))||0 } catch { /* daily checks still work */ }
      if(!busy.current&&Date.now()-lastCheckRef.current>=86400000&&Date.now()-attempt>=3600000)void checkRef.current(false)
    }
    const timer=setTimeout(daily,12000), interval=setInterval(daily,3600000)
    return()=>{clearTimeout(timer);clearInterval(interval)}
  },[auto,phase==='ready'||phase==='installing'])
  const download=async()=>{
    if(busy.current)return;busy.current=true;setError('');setPhase('downloading');setProgress({received:0,total:0})
    try{await invoke('update_download');setPhase('ready')}
    catch(e){if(String(e)==='下载已取消')setPhase('available');else {setError(String(e));setPhase('error')}}
    finally{busy.current=false}
  }
  const install=async()=>{
    if(busy.current)return;busy.current=true;setError('');setPhase('installing')
    try{await invoke('update_install')}
    catch(e){setError(String(e));setPhase('ready')}
    finally{busy.current=false}
  }
  const openDownload=async()=>{try{await invoke('update_open_download')}catch(e){setError(String(e))}}
  const percent=progress.total?Math.min(100,Math.round(progress.received/progress.total*100)):null
  const available=Boolean(release?.version), title=phase==='checking'?'检查新版本':phase==='ready'?'更新已准备好':phase==='installing'?'正在启动安装':available?'发现新版本':'Aurum 更新'
  const status=phase==='checking'?'正在连接更新服务…':phase==='current'?(release?.published?'当前已是最新正式版本':'尚无新的正式发行版本'):available?`新版本 ${release!.version}`:'自动检查正式发行版本'
  return <>
    {slot&&createPortal(<section className="updates-settings"><div className="update-entry"><span className="update-entry-icon"><Download size={20}/></span><div><strong>版本与更新</strong><p>当前版本 {VERSION}</p></div><Button disabled={work} onClick={()=>{if(available){setOpen(true);setNudge(false)}else void check(true)}}>{work?<RefreshCw size={15} className="is-spinning"/>:<RefreshCw size={15}/>} {available?'查看更新':'检查更新'}</Button></div><div className="update-auto"><div><span>自动检查更新</span><p>每天检查一次，安装前由你确认</p></div><Switch label="自动检查更新" checked={auto} onChange={setAuto}/></div><p className="update-last">{lastCheck?`上次成功检查 ${new Date(lastCheck).toLocaleString('zh-CN',{hour12:false})}`:'仅接收正式发行版本'}</p></section>,slot)}
    {nudge&&!open&&<div className="update-nudge" role="status"><Download size={20}/><button onClick={()=>{setOpen(true);setNudge(false)}}><strong>Aurum {release?.version} 可用</strong><span>查看更新说明 <ArrowRight size={13}/></span></button><button className="icon-button" aria-label="稍后提醒" onClick={()=>setNudge(false)}><X size={16}/></button></div>}
    <Modal open={open} onOpenChange={v=>{if(phase!=='installing')setOpen(v)}} title={title} description="让金价，留在视线里。">
      <div className="update-hero"><img src="./favicon.svg" alt="" width="52" height="52"/><div><strong>Aurum</strong><div className="update-version"><span>{VERSION}</span>{available&&<><ArrowRight size={15}/><b>{release!.version}</b></>}</div></div><span className="update-channel">正式版</span></div>
      <div className="update-status" role="status">{phase==='checking'||phase==='downloading'||phase==='installing'?<RefreshCw size={19} className="is-spinning"/>:phase==='current'||phase==='ready'?<Check size={19}/>:<Download size={19}/>}<span>{phase==='ready'?'更新包已下载，签名校验通过':phase==='installing'?'正在备份数据并退出任务栏程序…':phase==='downloading'?'正在下载并校验更新包…':status}</span></div>
      {available&&<div className="update-notes"><h3>本次更新</h3><div>{release!.notes?.trim()||'体验改进与问题修复。'}</div></div>}
      {phase==='downloading'&&<div className="update-progress"><div role="progressbar" aria-label="更新下载进度" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent??undefined}><i className={percent===null?'indeterminate':''} style={{width:percent===null?'35%':percent+'%'}}/></div><span>{percent===null?'下载中':percent+'%'} · {(progress.received/1048576).toFixed(1)} MB{progress.total>0&&' / '+(progress.total/1048576).toFixed(1)+' MB'}</span></div>}
      {error&&<div className="update-error" role="alert"><TriangleAlert size={17}/><span>{error}</span></div>}
      {available&&<p className="update-assurance"><ShieldCheck size={16}/>{release!.installed?'安装前备份本机数据，保留行情、规则与偏好。':'便携版将在备份数据后替换程序文件，启动失败时尝试恢复原版。'}</p>}
      <div className="modal-footer update-footer">{phase==='downloading'&&<Button onClick={()=>void invoke('update_cancel')}>取消下载</Button>}{available&&!work&&phase!=='ready'&&<button className="update-skip" onClick={()=>{setSkipped(release!.version!);setOpen(false);setNudge(false)}}>跳过此版本</button>}<Button variant="ghost" disabled={phase==='installing'} onClick={()=>setOpen(false)}>{work?'后台继续':'稍后'}</Button>{phase==='ready'?<Button variant="primary" onClick={()=>void install()}>重启并安装 <ArrowRight size={16}/></Button>:available&&!work?<Button variant="primary" onClick={()=>void download()}><Download size={16}/>{phase==='error'?'重试下载':'下载更新'}</Button>:!work&&<Button onClick={()=>void check(true)}><RefreshCw size={15}/>重新检查</Button>}</div>
      {error&&<button className="update-manual" onClick={()=>void openDownload()}>打开 GitHub 下载页 <ArrowUpRight size={14}/></button>}
    </Modal>
  </>
}

export function WebUpdate() {
  const [show,setShow]=useState(false)
  useEffect(()=>{
    if(import.meta.env.DEV)return
    let last=0,disposed=false
    const check=async()=>{
      if(document.hidden||Date.now()-last<600000)return
      last=Date.now()
      try{
        const response=await fetch(import.meta.env.BASE_URL+'version.json',{cache:'no-store'})
        if(!response.ok)return
        const {entry}=await response.json()
        const script=document.querySelector<HTMLScriptElement>('script[type=module][src]')
        if(!disposed&&script&&typeof entry==='string'&&entry.endsWith('.js')&&!script.src.endsWith('/'+entry))setShow(true)
      }catch{/* Offline pages stay usable. */}
    }
    const timer=setInterval(check,600000)
    document.addEventListener('visibilitychange',check)
    return()=>{disposed=true;clearInterval(timer);document.removeEventListener('visibilitychange',check)}
  },[])
  return show?<div className="update-nudge" role="status"><RefreshCw size={20}/><button onClick={()=>location.reload()}><strong>网页已更新</strong><span>刷新页面加载新版 <ArrowRight size={13}/></span></button><button className="icon-button" aria-label="稍后" onClick={()=>setShow(false)}><X size={16}/></button></div>:null
}
