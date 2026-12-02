import { Bell, CheckCircle2, CircleAlert, Info, TriangleAlert, X } from 'lucide-react'
export type Notice = { message: string; kind: 'info'|'success'|'warning'|'error'|'price' }
export function Toast({ notice, onClose }: { notice: Notice; onClose: () => void }) {
  const Icon={info:Info,success:CheckCircle2,warning:TriangleAlert,error:CircleAlert,price:Bell}[notice.kind]
  return <div className="toast" data-kind={notice.kind} role={notice.kind==='error'||notice.kind==='warning'?'alert':'status'}><Icon size={19}/><span>{notice.message}</span><button className="icon-button" aria-label="关闭提示" onClick={onClose}><X size={15}/></button></div>
}
