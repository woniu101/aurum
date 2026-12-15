import { useState } from 'react'
import { invoke } from '@tauri-apps/api/core'
import { Globe, RefreshCw } from 'lucide-react'
import { useMarket } from '../market'
import { Button, Select } from './ui'

const choices = [
  {value:'direct',label:'本机直连',hint:'使用本机网络获取京东公开行情。'},
  {value:'service',label:'自定义服务',hint:'报价、分时和历史行情都由指定服务提供。'},
  {value:'auto',label:'智能切换',hint:'优先直连。关注银行连续 3 次网络故障后启用备用服务，直连稳定后自动恢复。'}
]
type Source = {mode:string;url:string}
export function MarketSource() {
  const market=useMarket()
  const saved=(market.settings.marketSource as Source|undefined)??{mode:'direct',url:''}
  const [mode,setMode]=useState(saved.mode)
  const [url,setUrl]=useState(saved.url)
  const [busy,setBusy]=useState(false)
  const [report,setReport]=useState<{ok:boolean;message:string}>()
  const source={mode,url:mode==='direct'?'':url.trim()}
  const dirty=mode!==saved.mode || source.url!==saved.url
  const active=market.remote ? saved.mode==='auto'?'备用服务':'自定义服务' : '本机直连'
  const bank=String(market.settings.bank??'cgb')
  const quote=market.quotes[bank]
  const status=market.errors[bank]?'暂不可用':!quote?'连接中':Date.now()-quote.timestamp>120000?'旧报价':'已连接'
  async function submit(save:boolean) {
    if(busy)return
    setBusy(true);setReport(undefined)
    try {
      const message=save?await invoke<void>('set_setting',{key:'marketSource',value:source}).then(()=>'设置已保存')
        :await invoke<string>('test_source',{source})
      if(save)setUrl(source.url?new URL(source.url).origin:'')
      setReport({ok:true,message})
    } catch (error) {setReport({ok:false,message:String(error)})}
    finally {setBusy(false)}
  }
  return <div className="source-editor">
    <div className="source-row"><span>数据获取方式</span><Select label="数据获取方式" value={mode}
        options={choices} onChange={value=>{if(!busy){setMode(value);setReport(undefined)}}}/></div>
    <p>{choices.find(c=>c.value===mode)?.hint}</p>
    {mode!=='direct'&&<label>{mode==='auto'?'备用服务':'行情服务'}根地址
      <input type="url" size={1} value={url} disabled={busy} onChange={e=>{setUrl(e.target.value);setReport(undefined)}}
        placeholder="https://api.example.com" spellCheck={false}/></label>}
    <div className="source-row">
      <span className="source-route"><Globe size={15}/>{active} · {status}</span>
      <div><Button disabled={busy} onClick={()=>void submit(false)}><RefreshCw size={14}/>{busy?'处理中':mode==='auto'?'测试备用':'测试连接'}</Button>
      {dirty&&<Button disabled={busy} variant="primary" onClick={()=>void submit(true)}>保存</Button>}</div>
    </div>
    {report&&<div className="connection-report" role="status" data-kind={report.ok?'success':'error'}>{report.message}</div>}
  </div>
}
