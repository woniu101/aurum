import { useRef, useState } from 'react'
import { Bell, CheckCircle2, CircleAlert, LoaderCircle } from 'lucide-react'
import { testNotification } from '../market'
import { Button } from './ui'

export function NotificationTest({ sound }: { sound: boolean }) {
  const guard = useRef(false)
  const [busy,setBusy]=useState(false), [result,setResult]=useState<{message:string;ok:boolean}>()
  const send = async () => {
    if (guard.current) return
    guard.current=true;setBusy(true);setResult(undefined)
    try { setResult({message:await testNotification(sound),ok:true}) }
    catch (error) { setResult({message:String(error),ok:false}) }
    finally { guard.current=false;setBusy(false) }
  }
  return <div className="notification-test-block">
    <div className="setting-row notification-test-row"><div><strong>通知测试</strong><p>发送一次测试消息{sound?'与提示音':''}，不计入价格提醒。</p></div><Button disabled={busy} aria-busy={busy} onClick={()=>void send()}>{busy?<LoaderCircle size={16} className="is-spinning"/>:<Bell size={16}/>} {busy?'正在发送':'发送测试'}</Button></div>
    {result && <div className="notification-test-result" data-kind={result.ok?'success':'error'} role={result.ok?'status':'alert'}>{result.ok?<CheckCircle2 size={16}/>:<CircleAlert size={16}/>}<span>{result.message}</span></div>}
  </div>
}
