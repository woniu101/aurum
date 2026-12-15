import { useState } from 'react'
import { Bell, Check, SlidersHorizontal, Trash2 } from 'lucide-react'
import { BANKS, money, sideLabel, quoteClock } from '../data'
import type { AlertRule } from '../data'
import { useMarket, removeEvents, acknowledgeAlert, desktop } from '../market'
import { alertState, alertDistance } from '../alertState'
import { Button, Switch, Modal, cn } from './ui'
import { ReminderBell } from './ReminderIndicator'

export function Alerts({ onQuote, rules, onChange, onEdit, onAdd, now }: { onQuote:(bank:string,side:string)=>void; rules: AlertRule[]; onChange: (rules: AlertRule[]) => void; onEdit: (rule: AlertRule) => void; onAdd: () => void; now: number }) {
  const { events } = useMarket(), unread = events.filter(e => !e.read)
  const [only,setOnly]=useState(false), [clear,setClear]=useState<string|null>(null)
  const shown=only?unread:events
  return <>
    <Modal open={clear!==null} onOpenChange={open=>{if(!open)setClear(null)}} title={clear?'删除这条记录？':'清空全部提醒记录？'} description="保留规则和监控状态，记录删除后无法恢复。"><div className="modal-footer"><Button onClick={()=>setClear(null)}>取消</Button><Button variant="primary" onClick={async()=>{await removeEvents(clear||undefined);setClear(null)}}>确认删除</Button></div></Modal>
    <div className="alerts-summary"><section className="panel"><strong>{rules.length}</strong><span>规则</span></section><section className="panel"><strong>{rules.filter(r => r.enabled).length}</strong><span>监控中</span></section><section className="panel"><strong>{unread.length}</strong><span>未读提醒</span></section></div>
    <section className="panel"><div className="panel-heading"><h2>我的价格提醒</h2><span className="muted-text">跨越触发 · 重复提醒冷却 60 秒</span></div><div className="alert-list">{rules.map(rule => {
      const bank = BANKS.find(b => b.id === rule.bankId)!, status = alertState(rule, events, now)
      return <div key={rule.id} className={cn('alert-row', !rule.enabled && 'disabled')}><span className="bank-mark" style={{ color: bank.tint }}>{bank.mark}</span><div className="alert-row-main"><strong>{bank.name}<span>{sideLabel(rule.side)} {rule.direction === 'below' ? '≤' : '≥'} <b>¥{money(rule.value)}</b></span></strong><p>{status === '等待有效行情' ? status : alertDistance(rule)} · {rule.oneShot ? '仅提醒一次' : '离开区间后重新监控'} · {rule.desktop !== false ? (desktop?'桌面提醒':'浏览器通知') : '仅记录'}{rule.sound !== false ? ' / 可选提示音' : ''}</p></div><span className={cn('rule-status', status === '冷却中' && 'triggered')}>{status}</span><Switch checked={rule.enabled} onChange={enabled => onChange(rules.map(r => r.id === rule.id ? { ...r, enabled, triggered: false } : r))} label={bank.name + money(rule.value) + '提醒开关'} /><button className="icon-button" aria-label={'编辑' + bank.short + '提醒'} onClick={() => onEdit(rule)}><SlidersHorizontal size={16} /></button><button className="icon-button" aria-label={'删除' + bank.short + money(rule.value) + '提醒'} onClick={() => onChange(rules.filter(r => r.id !== rule.id))}><Trash2 size={16} /></button></div>
    })}{!rules.length && <div className="empty-state"><Bell size={28} /><h3>把关心的价格交给提醒</h3><p>新建规则时可选择立即判断、单次或重复提醒。</p><Button variant="primary" onClick={onAdd}>添加提醒</Button></div>}</div></section>
    <section className="panel alert-events"><div className="panel-heading"><h2>触发记录 <span className="subtle-tag">{unread.length} 未读</span></h2><Button onClick={()=>setOnly(!only)}>{only?'查看全部':'只看未读'}</Button><Button disabled={!events.length} onClick={()=>setClear('')}>清空</Button><Button disabled={!unread.length} onClick={() => void acknowledgeAlert()}><Check size={15} />全部已读</Button></div>{shown.slice().reverse().map((event, i) => <article key={event.id ?? event.time + ':' + i} className={cn('alert-event', !event.read && 'unread')}><ReminderBell size={17} unread={!event.read}/><div>{event.bankId?<button className="text-action" onClick={()=>{if(event.id)void acknowledgeAlert(event.id);onQuote(event.bankId!,event.side??'buy')}}><strong>{event.message}</strong> ↗</button>:<strong>{event.message}</strong>}<p>{new Date(event.time).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai' })}{event.sourceTime && ' · 来源 ' + quoteClock(event.sourceTime)}</p><small>{event.delivery ?? '历史记录'}{event.read ? ' · 已读' : ' · 未读'}</small></div>{!event.read && event.id && <Button onClick={() => void acknowledgeAlert(event.id)}>标为已读</Button>}{event.id&&<button className="icon-button" aria-label="删除记录" onClick={()=>setClear(event.id!)}><Trash2 size={16}/></button>}</article>)}{!shown.length && <div className="small-empty">{only?'没有未读记录':'尚无触发记录'}</div>}</section>
    <div className="info-strip">{desktop?'只有有效的新鲜报价参与判断。静默仅记录；隐藏至托盘后继续后台监控，退出或休眠后停止。':'网页仅在前台打开时监控。切到后台、关闭页面或锁屏后不保证监控；恢复前台时重新建立判断基线。'}</div>
  </>
}
