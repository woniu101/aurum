import { modes, type FloatMode } from '../floatModes'
import { useEffect, useRef, useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { listen } from '@tauri-apps/api/event'
import { ArrowUpRight, Columns2, CreditCard, createLucideIcon, Check, LockKeyhole, LockKeyholeOpen, Settings2, ChartNoAxesCombined, Bell, X, PanelBottom, LayoutPanelTop, Power } from 'lucide-react'
const PriceCapsule = createLucideIcon('PriceCapsule', [
  ['rect', { x: '2', y: '6', width: '20', height: '12', rx: '6', key: 'outline' }],
  ['path', { d: 'M8 12h.01M12 12h4', key: 'quote' }],
])
const modeIcons: Record<FloatMode, typeof Check> = {
  micro: ArrowUpRight, price: CreditCard, dual: Columns2, chart: ChartNoAxesCombined, capsule: PriceCapsule,
}

type Context = { source: 'floating'|'taskbar'|'tray'; theme:string; mode:string; locked:boolean; floating:boolean; taskbar:boolean }
export default function NativeMenu() {
  const [error,setError]=useState(''), [context,setContext]=useState<Context>(), menu=useRef<HTMLDivElement>(null)
  useEffect(()=>{
    let live=true;const receive=(value:Context)=>{if(live){document.documentElement.dataset.theme=value.theme;setError('');setContext(value);requestAnimationFrame(()=>menu.current?.querySelector<HTMLButtonElement>('[aria-checked="true"],button')?.focus())}}
    const subscription=listen<Context>('menu-context',e=>receive(e.payload));void invoke<Context>('menu_context').then(receive)
    return()=>{live=false;void subscription.then(fn=>fn())}
  },[])
  if(!context)return null
  const action=(id:string)=>void invoke('menu_action',{action:id}).catch(error=>setError(String(error)))
  const item=(id:string,text:string,Icon:typeof Check,checked?:boolean)=> <button key={id} role={checked===undefined?'menuitem':'menuitemradio'} aria-checked={checked} onClick={()=>action(id)}><Icon size={17}/><span>{text}</span>{checked&&<Check size={16} className="menu-check"/>}</button>
  return <div className="native-menu-card" ref={menu} role="menu" aria-label="Aurum 操作菜单" onKeyDown={e=>{
    const buttons=[...menu.current!.querySelectorAll<HTMLButtonElement>('button')], index=buttons.indexOf(document.activeElement as HTMLButtonElement)
    if(e.key==='Escape'){e.preventDefault();action('dismiss')}
    if(['ArrowDown','ArrowUp','Home','End','Tab'].includes(e.key)){e.preventDefault();const next=e.key==='Home'?0:e.key==='End'?buttons.length-1:(index+(e.key==='ArrowUp'||e.shiftKey?-1:1)+buttons.length)%buttons.length;buttons[next]?.focus()}
  }}><div className="menu-caption">AURUM <span>{context.source==='floating'?'金价速览':context.source==='taskbar'?'任务栏报价':'工作台'}</span></div>{error&&<div className="menu-error" role="alert">{error}</div>}
    {context.source==='floating'&&<><div className="menu-group-label">显示模式</div>{modes.map(({id:mode,label})=>item(mode,mode==='micro'?'极简 · 仅买入价':label,modeIcons[mode],context.mode===mode))}<div className="menu-separator"/>{item('lock',context.locked?'位置已锁定':'允许拖动',context.locked?LockKeyhole:LockKeyholeOpen,context.locked)}</>}
    {context.source!=='floating'&&<>{item('overview','打开 Aurum',ChartNoAxesCombined)}{item('floating','桌面悬浮窗',LayoutPanelTop,context.floating)}{item('taskbar','任务栏报价',PanelBottom,context.taskbar)}</>}
    {item('settings',context.source==='taskbar'?'任务栏设置':'悬浮窗设置',Settings2)}{item('alerts','提醒中心',Bell)}<div className="menu-separator"/>{context.source==='floating'?item('close-floating','关闭金价速览',X):item('quit','退出 Aurum',Power)}
  </div>
}
