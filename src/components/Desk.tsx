import { useEffect, useState } from 'react'
import { Channel, invoke } from '@tauri-apps/api/core'
import { Monitor, RefreshCw } from 'lucide-react'
import { Button, Modal, Select } from './ui'
import './desk.css'

type Unit = { id: string; ip: string }
type Info = {version:string;build:string;slot:string;rev:string;rssi:number;uptime:number;mv:number;percent:number;power:number;quote:number;source:number;mode:number;ready:boolean;panel?:number[]|null}
type Settings = { rev: string; values: number[]; build: string; slot: string }
const labels = ['显示模式','报价银行','主价格','取价间隔','自动轮换','供电策略','每次休眠']
const choices = [
  ['总览','大字','双价','走势'],
  ['中信银行','工商银行','广发银行','浙商银行','兴业银行','民生银行'],
  ['买入价','卖出价'],['2 秒','5 秒','10 秒','30 秒','1 分钟','5 分钟'],
  ['关闭','3 分钟','5 分钟','10 分钟'],['USB 常在线','电池节能','C1 自动切换'],
  ['1 分钟','5 分钟','15 分钟','30 分钟']
]
const numbers = [[0,1,2,3],[0,1,2,3,4,5],[0,1],[2,5,10,30,60,300],[0,180,300,600],[0,1,2],[60,300,900,1800]]
const nameOf = (d: Unit) => 'Desk · '+d.id.slice(-6).toUpperCase()

type Focus={bank:string;side:'buy'|'sell'}
const deskBanks=['cncb','icbc','cgb','czb','cib','cmbc']
const stages=['等待首帧','保持显示','正在刷新','保护休息','屏幕异常']
const prices=(cents:number)=>cents>0?'¥'+(cents/100).toFixed(2):'—'
const stamp=(ms:number)=>ms>0?new Date(ms).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false}):'—'
function ScreenStatus({data,quote}:{data:number[];quote:number}){
  const [bank,side,price,shownBank,shownSide,page,buy,sell,source,live,phase,left,streak,kind,ms,status,poll]=data
  return <>
    <div><span>{quote===5?'最近获取':'非实时'} · {choices[1][bank]} {choices[2][side]}</span><strong>{prices(price)}</strong></div>
    {kind>0&&<div><span>屏显 · {choices[1][shownBank]} {choices[0][page]}{page===2?'': ' '+choices[2][shownSide]}</span>
      <strong>{page===2?prices(buy)+' / '+prices(sell):prices(shownSide?sell:buy)}</strong></div>}
    <div><span>{kind>0&&(status===5?'屏显来源时间 ':'屏显非实时报价 ')+stamp(source)}</span><span>{stages[phase]}{left>0?' · 剩余约 '+left+' 秒':''}</span></div>
    <p>{live?'实时':'日常或节能'} · 取价设置 {poll} 秒 · 连续局刷 {streak} 次 · {['暂无刷新','全刷','局刷','快刷'][kind]} {ms} ms</p>
  </>
}

export function Desk(focus:Focus) {
  const [open,setOpen] = useState(false)
  const [locked,lock]=useState(false)
  return <>
    <Button variant="ghost" onClick={()=>setOpen(true)}><Monitor size={16}/> 管理 Aurum Desk</Button>
    <Modal open={open} onOpenChange={v=>{if(!locked)setOpen(v)}} title="Aurum Desk" description="在同一局域网内管理墨水屏桌摆">
      {open && <Editor lock={lock} {...focus}/>}
    </Modal>
  </>
}

function Editor({lock,bank,side}:Focus & {lock:(v:boolean)=>void}){
  const index=deskBanks.indexOf(bank)
  const direction=side==='sell'?1:0
  const [busy,setBusy]=useState(false)
  const [target,setTarget]=useState('')
  const [devices,setDevices]=useState<Unit[]>([])
  const [unit,setUnit]=useState<Unit>()
  const [state,setState]=useState<Settings>()
  const [draft,setDraft]=useState<number[]>([])
  const [code,setCode]=useState('')
  const [note,setNote]=useState('首次使用请在桌摆热点设置页的「无线网络」查看管理码，再退出热点。')
  const [info,setInfo]=useState<Info>()
  const [misses,setMisses]=useState(0)
  const [legacy,setLegacy]=useState(false)
  const [last,setLast]=useState('')
  const [file,setFile]=useState<File>()
  const [usb,setUsb]=useState(false)
  const [progress,setProgress]=useState<number>()
  useEffect(()=>{
    if(!unit || !state || busy)return
    const d=unit
    let cancelled=false, timer:number
    async function check(){
      if(!document.hidden){
        try{
          const reply=await invoke<Info>('desk_info',d)
          if(cancelled)return
          setInfo(reply);setMisses(0);setLegacy(false);setLast(new Date().toLocaleTimeString('zh-CN',{hour12:false}))
        }catch{
          if(cancelled)return
          setMisses(n=>n+1)
          if(!info){
            try{await invoke('desk_read',{...d,code:''});if(!cancelled)setLegacy(true)}
            catch{if(!cancelled)setLegacy(false)}
          }
        }
      }
      if(!cancelled)timer=window.setTimeout(check,6000)
    }
    void check()
    return ()=>{cancelled=true;window.clearTimeout(timer)}
  },[unit,state,busy,!!info])
  const online=!!info&&misses===0
  const changed=online&&info.rev!==state?.rev
  const dirty=!!state&&!draft.every((v,i)=>v===state.values[i])
  function install(d:Unit,pkg:File){
    void run('正在检查固件并申请升级授权…',async()=>{
      lock(true)
      try{
        if(!pkg.name.toLowerCase().endsWith('.bin')||pkg.size>0x1d0000||pkg.size<8192||pkg.size%4096)throw '请选择签名的应用 .bin 文件。'
        const channel=new Channel<number>()
        channel.onmessage=value=>{
          setProgress(value)
          setNote(value===101?'签名通过，等待桌摆重启自检…':value===100?'正在校验固件，请保持供电…':'正在上传固件 · '+value+'%')
        }
        setProgress(0)
        const result=await invoke<Info>('desk_upgrade',{...d,image:Array.from(new Uint8Array(await pkg.arrayBuffer())),progress:channel})
        setInfo(result);setMisses(0)
        load(await invoke<Settings>('desk_read',{...d,code:''}))
        setNote('升级成功，已核对新分区和构建号 · '+result.version+' · '+result.build)
      }finally{setProgress(undefined);setUsb(false);setFile(undefined);lock(false)}
    })
  }
  async function run(message:string, job:()=>Promise<void>){
    if(busy)return
    setBusy(true)
    setNote(message)
    try { await job() }
    catch(e){ setNote(typeof e==='string'?e:'操作未确认，请检查网络后重新读取。') }
    finally{ setBusy(false) }
  }
  function search(){
    void run('搜索桌摆中…',async()=>{
      setDevices([])
      const list=await invoke<Unit[]>('desk_discover',{target:target.trim()})
      setDevices(list)
      setNote(list.length?'选择一台桌摆读取当前参数。':'未发现设备，请检查供电、网络隔离或输入 IP 再试。')
    })
  }
  function load(data:Settings){
    setState(data)
    setDraft(data.values)
    setCode('')
    setNote('已同步桌摆设置。修改仅在保存后生效。')
  }
  function connect(d:Unit){
    setUnit(d)
    void run('读取桌摆中…',async()=>{
      load(await invoke<Settings>('desk_read',{...d,code:code.replace(/\s/g,'').toLowerCase()}))
    })
  }
  function reset(){
    setInfo(undefined);setFile(undefined);setUsb(false);setMisses(0);setLegacy(false)
    setState(undefined);setUnit(undefined);setCode('');setNote('请选择设备或重新搜索。')
  }
  function apply(d:Unit,s:Settings,values=draft){
    void run('正在写入…',async()=>{
      const res=await invoke<string>('desk_write',{...d,rev:s.rev,values})
      if(res==='same'){setNote('设置未变化。');return}
      setNote('已写入，正在核对参数…')
      if(!info?.panel)await new Promise(resolve=>setTimeout(resolve,8500))
      const data=await invoke<Settings>('desk_read',{...d,code:''})
      load(data)
      setInfo(undefined)
      setNote(data.values.every((v,i)=>v===values[i])?'已核对全部参数，屏幕会在刷新完成后更新。':'设备参数已变化，请重新核对。')
    })
  }
  return <div className="desk-editor">
    <div className="desk-note" role="status">{note}</div>
    <fieldset disabled={busy}>
      {!unit ? <>
        <form onSubmit={e=>{e.preventDefault();search()}}>
          <input aria-label="桌摆 IP 地址" placeholder="留空自动搜索，或输入局域网 IP" value={target} maxLength={15} onChange={e=>setTarget(e.target.value)}/>
          <Button type="submit"><RefreshCw size={15}/>搜索桌摆</Button>
        </form>
        {devices.map(d=><button key={d.id} className="desk-device" onClick={()=>connect(d)}><Monitor size={17}/><strong>{nameOf(d)}</strong><span>{d.ip}</span></button>)}
      </> : <>
        <div className="desk-device"><strong>{nameOf(unit)}</strong><span>{unit.ip}</span><Button variant="ghost" onClick={reset}>切换</Button></div>
        {!state ? <>
          <p>双键长按 4 秒，扫码进入「无线网络」查看管理码。退出热点并恢复原网络后配对。验证成功后保存在 Windows 凭据管理器。</p>
          <form onSubmit={e=>{e.preventDefault();connect(unit)}}>
            <input aria-label="管理码" placeholder="24 位管理码" type="password" autoComplete="off" maxLength={32} value={code} onChange={e=>setCode(e.target.value)}/>
            <Button type="submit">配对并读取</Button>
          </form>
        </> : <>
          <section className="desk-telemetry">
            <div><strong>{legacy?'需用热点升级至 P9':misses>=2?'暂时离线 · 可能休眠或断网':misses?'正在重连':info?'已连接':'正在读取状态…'}</strong>
              <span>{info?.version??''} · {(info?.slot??state.slot)==='ota_0'?'A':'B'} 分区 · {info?.build??state.build}</span></div>
            {info&&<>
              {!online&&<p>最后响应 {last}，以下为上次读数</p>}
              <div><span>{['USB 模式','节能模式','外电供电','电池供电'][info.power]}</span><span>电量 {info.power<2?'未接采样':info.mv<0?'无有效读数':(info.percent>=0?'约 '+info.percent+'% · ':'')+info.mv+' mV'}</span></div>
              <div><span>Wi-Fi {info.rssi<0?info.rssi+' dBm':'未知'}</span><span>已运行 {Math.floor(info.uptime/3600)} 小时 {Math.floor(info.uptime/60)%60} 分</span></div>
              <div><span>{['等待联网','校时中','获取失败','离线旧报价','报价过期','已获取报价'][info.quote]} {info.source>0&&new Date(info.source).toLocaleString('zh-CN',{timeZone:'Asia/Shanghai',hour12:false})}</span><span>{choices[0][info.mode]}</span></div>
              {info.panel&&<ScreenStatus data={info.panel} quote={info.quote}/>}
            </>}
            {changed&&<p>另一端已修改设置，请重新读取。</p>}
          </section>
          {online&&info?.panel&&index>=0&&<div className="desk-actions">
            <span>当前关注 · {choices[1][index]} {choices[2][direction]}</span>
            <Button disabled={dirty||changed||state.values[1]===index&&state.values[2]===direction}
              onClick={()=>apply(unit,state,state.values.map((v,i)=>i===1?index:i===2?direction:v))}>
              {state.values[1]===index&&state.values[2]===direction?'与桌摆一致':'投送到桌摆'}</Button>
          </div>}
          {progress!==undefined&&<progress aria-label="固件上传" value={Math.min(100,progress)} max={100}/>}
          {online&&info&&<details className="desk-firmware">
            <summary>升级桌摆固件</summary>
            {!info.ready||dirty||changed?<p>{dirty||changed?'升级前请先保存或重新读取。':'请接入 USB 并确认供电模式。'}</p>:<>
              <p>选择签名的应用包。安装时保持设备供电，完成后将自动核对新分区和构建号。</p>
              <label className="desk-file">{file?.name??'选择签名固件 .bin'}<input aria-label="选择签名固件" type="file" accept=".bin" onChange={e=>{setFile(e.target.files?.[0]);setUsb(false)}}/></label>
              {file&&<div className="desk-actions"><label><input type="checkbox" checked={usb} onChange={e=>setUsb(e.target.checked)}/>已接 USB，允许重启</label><Button disabled={!usb} onClick={()=>install(unit,file)}>验证并安装</Button></div>}
            </>}
          </details>}
          <div className="desk-fields">
            {labels.map((label,i)=>i===6&&!draft[5]?null:
              <div key={label}><span>{label}</span><Select label={label} value={String(draft[i])}
                options={choices[i].map((title,j)=>({label:i===3&&info?.panel?(j?'日常 · ':'实时 · ')+title:title,value:String(numbers[i][j])}))
                  .filter(o=>i!==5||o.value!=='2'||!info||info.version.endsWith('-C1'))}
                onChange={value=>setDraft(old=>old.map((n,j)=>i===j?Number(value):n))}/></div>)}
          </div>
          <p>{info?.panel?'投送只同步银行和买卖方向。实时模式适合短时插电观察，日常模式保留 180 秒保护。':'旧固件保存后会重启。'}深睡期间无法连接。</p>
          <div className="desk-actions">
            <Button variant="ghost" onClick={()=>void run('正在清除授权…',async()=>{await invoke('desk_forget',{id:unit.id});reset()})}>本机忘记</Button>
            <Button variant="ghost" onClick={()=>connect(unit)}>重新读取</Button>
            <Button disabled={!dirty||changed||(!online&&!legacy)} onClick={()=>apply(unit,state)}>{info?.panel?'保存设置':'保存并重启'}</Button>
          </div>
        </>}
      </>}
    </fieldset>
  </div>
}
