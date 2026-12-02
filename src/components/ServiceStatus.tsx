import { RefreshCw, Settings2, WifiOff } from 'lucide-react'
export function ServiceStatus({error,onRetry,onSettings}:{error:string;onRetry:()=>void;onSettings:()=>void}) {
  return <div className="service-status-banner" role="status"><WifiOff size={18}/><div><strong>暂未取得最新行情</strong><p>{error}</p></div><div className="service-status-actions"><button onClick={onRetry}><RefreshCw size={15}/>重试</button><button onClick={onSettings}><Settings2 size={15}/>检测连接</button></div></div>
}
