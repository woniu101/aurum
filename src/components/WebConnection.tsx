import { useEffect, useState } from 'react'
import { Globe, RefreshCw } from 'lucide-react'
import { useMarket, usePreference, refreshQuotes } from '../market'
import { Button } from './ui'
export function WebConnection() {
  const market=useMarket(), [saved,setSaved]=usePreference('apiUrl',String(import.meta.env.VITE_MARKET_API_URL??'')), [url,setUrl]=useState(saved)
  useEffect(()=>setUrl(saved),[saved])
  return <section className="panel web-connection"><div className="panel-heading"><h2>网页行情服务</h2><Globe size={18}/></div><p>连接独立行情服务。偏好、规则和缓存保存在当前浏览器，页面关闭或进入后台后不持续监控。</p><label className="field-label" htmlFor="api-url">服务根地址</label><input id="api-url" type="url" value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://aurum-market-api.example.workers.dev"/><div className="web-connection-actions"><Button variant="primary" onClick={()=>setSaved(url.trim())}>保存并连接</Button><Button onClick={()=>void refreshQuotes()}><RefreshCw size={15}/>重试</Button></div><div className="info-strip" role="status">{market.errors.gateway??(market.updatedAt?'已连接；行情时间以来源标注为准':'等待连接行情服务')}</div></section>
}
