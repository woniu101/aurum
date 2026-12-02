import { useEffect, useRef, useState } from 'react'
import { Globe, RefreshCw, WifiOff } from 'lucide-react'
import { useMarket, usePreference, refreshQuotes, diagnoseService } from '../market'
import { quoteClock } from '../data'
import { Button } from './ui'
import { RETIRED_OFFICIAL_SERVICES } from '../platform/serviceEndpoints'
export function WebConnection() {
  const market=useMarket(), defaultUrl=String(import.meta.env.VITE_MARKET_API_URL??'')
  const [saved,setSaved]=usePreference('apiUrl',defaultUrl), [url,setUrl]=useState(saved)
  const [testing,setTesting]=useState(false), [report,setReport]=useState<{message:string;ok:boolean}>(), guard=useRef(false)
  useEffect(()=>setUrl(RETIRED_OFFICIAL_SERVICES.includes(saved)&&defaultUrl?defaultUrl:saved),[saved,defaultUrl])
  const diagnose=async()=>{
    if(guard.current)return
    guard.current=true;setTesting(true);setReport(undefined)
    try{setReport({message:await diagnoseService(),ok:true});void refreshQuotes()}
    catch(error){setReport({message:error instanceof Error?error.message:String(error),ok:false})}
    finally{guard.current=false;setTesting(false)}
  }
  const error=market.errors.gateway, endpoint=market.connection?.endpoint
  return <section className="panel web-connection">
    <div className="panel-heading"><h2>行情连接</h2><Globe size={18}/></div>
    <p>连接 Aurum 官方行情服务。规则和缓存保存在当前浏览器，网页进入后台后暂停监控。</p>
    <div className="connection-status" data-state={error?'error':market.updatedAt?'connected':'waiting'} role="status">{error?<WifiOff size={18}/>:<Globe size={18}/>}<div><strong>{error?'连接暂不可用':market.updatedAt?'行情已连接':'正在连接行情'}</strong><span>{error??(market.updatedAt?`最近更新 ${quoteClock(market.updatedAt)}`:'首次连接可能需要几秒，请稍候。')}</span>{endpoint&&<small title={endpoint}>{new URL(endpoint).hostname}</small>}</div></div>
    <div className="web-connection-actions"><Button variant="primary" disabled={testing} onClick={()=>void diagnose()}><RefreshCw size={15} className={testing?'is-spinning':undefined}/>{testing?'正在检测':'检测连接'}</Button><Button onClick={()=>void refreshQuotes()}>重新获取行情</Button></div>
    {report&&<div className="connection-report" role={report.ok?'status':'alert'} data-kind={report.ok?'success':'error'}>{report.message}</div>}
    <details className="connection-advanced"><summary>高级：自定义行情服务</summary><label className="field-label" htmlFor="api-url">HTTPS 服务根地址</label><input id="api-url" type="url" size={1} value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://aurum-api.pages.dev" autoCapitalize="off" autoCorrect="off" spellCheck={false}/><div className="web-connection-actions"><Button onClick={()=>{setSaved(url.trim());setReport(undefined)}}>保存并连接</Button>{defaultUrl&&<Button onClick={()=>{setUrl(defaultUrl);setSaved(defaultUrl);setReport(undefined)}}>恢复官方入口</Button>}</div><p>旧官方地址自动跟随新版入口；自定义地址仅连接指定服务。</p></details>
  </section>
}
