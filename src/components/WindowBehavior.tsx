import { useEffect, useRef, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { PanelBottom, Power, Check, CircleAlert } from 'lucide-react'
import { Button, Modal, Select } from './ui'
import { usePreference } from '../market'
export function WindowBehaviorSetting(){
  const [behavior,setBehavior]=usePreference('closeBehavior','ask')
  return <><div className="setting-row"><div><strong>关闭主窗口时</strong><p>隐藏到托盘继续监控，退出程序则停止提醒</p></div><Select label="关闭主窗口时的行为" value={behavior} onChange={setBehavior} options={[{value:'ask',label:'每次询问'},{value:'tray',label:'隐藏到托盘'},{value:'quit',label:'退出程序'}]}/></div><p className="window-memory-hint"><Check size={15}/>自动记住主窗口位置、大小和最大化状态，以及悬浮窗位置。</p></>
}
export function ClosePrompt({open,onOpenChange,onChoose,remember,onRemember,busy=false,error=''}:{open:boolean;onOpenChange:(value:boolean)=>void;onChoose:(action:'tray'|'quit')=>void;remember:boolean;onRemember:(value:boolean)=>void;busy?:boolean;error?:string}){
  return <Modal className="close-dialog" open={open} onOpenChange={v=>{if(!busy)onOpenChange(v)}} title="关闭 Aurum" description="隐藏到托盘可继续监控金价，退出则停止提醒。"><div className="close-prompt"><label className="close-remember"><input type="checkbox" checked={remember} disabled={busy} onChange={e=>onRemember(e.target.checked)}/><span>记住本次选择<small>下次不再询问，可在偏好设置中修改</small></span></label>{error&&<p className="close-error" role="alert"><CircleAlert size={16}/>{error}</p>}<div className="close-prompt-actions"><Button disabled={busy} onClick={()=>onChoose('quit')}><Power size={16}/>退出程序</Button><Button autoFocus variant="primary" disabled={busy} onClick={()=>onChoose('tray')}><PanelBottom size={16}/>隐藏到托盘</Button></div></div></Modal>
}
export function WindowBehavior(){
  const [open,setOpen]=useState(false),[remember,setRemember]=useState(false),[busy,setBusy]=useState(false),[error,setError]=useState('')
  const guard=useRef(false)
  useEffect(()=>{let alive=true;const listener=listen('close-requested',()=>{if(alive){setRemember(false);setError('');setOpen(true)}});void listener.then(()=>invoke<boolean>('close_pending')).then(pending=>{if(alive&&pending)setOpen(true)});return()=>{alive=false;void listener.then(off=>off())}},[])
  const choose=async(action:'tray'|'quit')=>{if(guard.current)return;guard.current=true;setBusy(true);try{await invoke('resolve_close',{action,remember});setOpen(false)}catch(e){setError(String(e))}finally{guard.current=false;setBusy(false)}}
  return <ClosePrompt open={open} onOpenChange={v=>{setOpen(v);if(!v)void invoke('resolve_close',{action:'cancel',remember:false}).catch(e=>setError(String(e)))}} onChoose={action=>void choose(action)} remember={remember} onRemember={setRemember} busy={busy} error={error}/>
}
