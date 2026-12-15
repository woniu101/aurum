import { useEffect, useRef, useState } from 'react'
import { ArrowDownLeft, ArrowUpRight, Clock3, Minus } from 'lucide-react'
import { usePreference, showMain, type AlertEvent } from '../market'
import { money, signed } from '../data'
import { Switch } from './ui'
import { ReminderBell } from './ReminderIndicator'

function Choice({ title, name, items }: { title: string; name: string; items: Record<string, string> }) {
  const [value, set] = usePreference(name, name === 'capsuleSize' ? 'normal' : Object.keys(items)[0])
  return <div className="capsule-choice">
    <strong>{title}</strong>
    <div className="float-modes" role="group" aria-label={title}>
      {Object.entries(items).map(([id, label]) => <button key={id} className={value === id ? 'active' : ''}
        type="button" aria-pressed={value === id} onClick={() => set(id)}>{label}</button>)}
    </div>
  </div>
}
function Toggle({ name, label, initial = true }: { name: string; label: string; initial?: boolean }) {
  const [value, set] = usePreference(name, initial)
  return <div className="capsule-toggle"><span>{label}</span><Switch label={label} checked={value} onChange={set}/></div>
}
export function CapsuleSettings() {
  const [style] = usePreference('capsuleStyle', 'direction')
  const [pass] = usePreference('capsulePass', false)
  return <div className="capsule-options">
    <Choice title="显示样式" name="capsuleStyle" items={{ direction: '涨跌价格', number: '纯净数字', market: '行情胶囊', brand: '品牌价格' }}/>
    <Choice title="尺寸" name="capsuleSize" items={{ small: '小', normal: '标准', large: '大' }}/>
    <Choice title="配色" name="capsuleTone" items={{ dark: '黑金', light: '浅色', auto: '跟随应用' }}/>
    <div className="capsule-toggles">
      {style === 'number' && <Toggle name="capsuleColor" label="涨跌着色"/>}
      <Toggle name="capsuleMotion" label="价格动效"/>
      <Toggle name="capsuleCount" label="未读提醒"/>
      <Toggle name="floatLocked" label="锁定位置" initial={false}/>
      {!pass && <Toggle name="capsuleHover" label="悬停展开"/>}
      <Toggle name="capsulePass" label="鼠标穿透" initial={false}/>
    </div>
    <p>{pass ? '穿透中，鼠标将操作下方窗口。在此关闭穿透即可恢复交互。' : '拖动移动，双击打开完整走势，右键可切换模式。'}</p>
  </div>
}

function Digits({ price, animate }: { price: number; animate: boolean }) {
  const text = money(price)
  const prev = useRef(price)
  const old = prev.current
  useEffect(() => { prev.current = price }, [price])
  // Key by distance from the decimal separator, including when a new digit is added.
  return <strong className="capsule-digits">{Array.from(text).map((digit, i) => {
    const column = text.length - i
    const changed = animate && Number.isFinite(price) && Number.isFinite(old) && money(old).at(-column) !== digit
    return <span key={column + digit} className={changed ? (price > old ? 'roll-up' : 'roll-down') : ''}>{digit}</span>
  })}</strong>
}

export function CapsuleContent({ price, change, stale, unread, bankKey, native }: {
  price: number; change: number; stale: boolean; unread: AlertEvent[]; bankKey: string; native: boolean
}) {
  const [style] = usePreference('capsuleStyle', 'direction')
  const [color] = usePreference('capsuleColor', true)
  const [motion] = usePreference('capsuleMotion', true)
  const [count] = usePreference('capsuleCount', true)
  const [, refresh] = useState(0)
  const event = unread.at(-1)
  const deadline = event && !event.delivery?.includes('仅记录') ? event.time + 5000 : 0
  const hit = !stale && deadline > Date.now()
  useEffect(() => {
    if (!hit) return
    const timer = setTimeout(() => refresh(n => n+1), Math.max(0, deadline - Date.now()) + 10)
    return () => clearTimeout(timer)
  }, [deadline, hit])
  const trend = stale || !Number.isFinite(change) || !change ? '' : change > 0 ? 'up' : 'down'
  const Arrow = !trend ? Minus : change > 0 ? ArrowUpRight : ArrowDownLeft
  const alerts = () => { if (native) void showMain('alerts') }
  return <>
    {hit ? <ReminderBell unread size={17}/> : stale ? <Clock3 size={16}/> :
      style === 'brand' ? <span className="capsule-logo">A</span> :
      style !== 'number' && <Arrow size={19} strokeWidth={2.25} className={trend}/>}
    <span className={stale ? 'capsule-old' : style === 'number' && color ? trend : ''}>
      <Digits key={bankKey} price={price} animate={!stale && motion}/>
    </span>
    {hit ? <button type="button" className="capsule-hit" onClick={alerts}>已到价</button> : <>
      {style === 'market' && !stale && Number.isFinite(change) && <span className={'capsule-rate '+trend}>{signed(change)}%</span>}
      {count && unread.length > 0 && <button type="button" className="capsule-bell" onClick={alerts}
        aria-label={unread.length + ' 条未读提醒，打开提醒中心'}>
        <ReminderBell unread size={16}/><sup>{unread.length > 9 ? '9+' : unread.length}</sup>
      </button>}
    </>}
  </>
}
