import { useEffect, useState } from 'react'
import * as Popover from '@radix-ui/react-popover'
import { DayPicker } from 'react-day-picker'
import type { DateRange } from 'react-day-picker'
import { zhCN } from 'react-day-picker/locale'
import { CalendarDays, X } from 'lucide-react'
import { Button, Select } from './ui'
import { shanghaiDate } from '../data'
import 'react-day-picker/style.css'

export function parseDate(value: string): Date | undefined {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(value)) return undefined
  const [year, month, day] = value.split('-').map(Number), date = new Date(year, month - 1, day, 12)
  return date.getFullYear() === year && date.getMonth() === month - 1 && date.getDate() === day ? date : undefined
}
const dateKey = (date: Date) => `${date.getFullYear()}-${String(date.getMonth()+1).padStart(2,'0')}-${String(date.getDate()).padStart(2,'0')}`
export function DateRangePicker({ start, end, onChange, min = '2020-01-01' }: { start:string; end:string; onChange:(start:string,end:string)=>void; min?:string }) {
  const [open,setOpen]=useState(false), [from,setFrom]=useState(start), [to,setTo]=useState(end), [month,setMonth]=useState(parseDate(start)??new Date()), [small,setSmall]=useState(false)
  const today=shanghaiDate(), minimum=parseDate(min)??parseDate('2020-01-01')!, maximum=parseDate(today)!
  useEffect(()=>{const media=matchMedia('(max-width: 700px)'),read=()=>setSmall(media.matches);read();media.addEventListener('change',read);return()=>media.removeEventListener('change',read)},[])
  const selected:DateRange={from:parseDate(from),to:parseDate(to)}
  const valid=Boolean(selected.from&&selected.to&&from<=to&&from>=min&&to<=today)
  const choose=(range:DateRange|undefined)=>{setFrom(range?.from?dateKey(range.from):'');setTo(range?.to?dateKey(range.to):'')}
  const shortcut=(days:number)=>{const date=new Date(maximum);date.setDate(date.getDate()-days+1);const begin=dateKey(date)<min?min:dateKey(date);setFrom(begin);setTo(today);setMonth(parseDate(begin)!)}
  return <Popover.Root open={open} onOpenChange={value=>{setOpen(value);if(value){setFrom(start);setTo(end);setMonth(parseDate(start)??maximum)}}}><Popover.Trigger asChild><button className="date-range-trigger" aria-label="选择历史日期范围"><CalendarDays size={17}/><span>{start} <span>至</span> {end}</span></button></Popover.Trigger><Popover.Portal><Popover.Content className="date-popover" sideOffset={8} collisionPadding={12} align="start"><div className="date-picker-heading"><strong>选择日期范围</strong><Popover.Close className="icon-button" aria-label="关闭日期选择器"><X size={18}/></Popover.Close></div><div className="date-shortcuts">{[7,30,90].map(days=><button key={days} onClick={()=>shortcut(days)}>近 {days} 天</button>)}<button onClick={()=>{setFrom(`${today.slice(0,4)}-01-01`<min?min:`${today.slice(0,4)}-01-01`);setTo(today);setMonth(new Date(maximum.getFullYear(),0,1))}}>今年至今</button></div><div className="date-picker-inputs"><label>开始日期<input aria-label="开始日期" inputMode="numeric" placeholder="YYYY-MM-DD" value={from} onChange={e=>setFrom(e.target.value)}/></label><span>至</span><label>结束日期<input aria-label="结束日期" inputMode="numeric" placeholder="YYYY-MM-DD" value={to} onChange={e=>setTo(e.target.value)}/></label></div><div className="date-month-select"><Select label="日历年份" value={String(month.getFullYear())} onChange={v=>setMonth(new Date(Number(v),month.getMonth(),1))} options={Array.from({length:maximum.getFullYear()-minimum.getFullYear()+1},(_,i)=>({value:String(minimum.getFullYear()+i),label:`${minimum.getFullYear()+i} 年`}))}/><Select label="日历月份" value={String(month.getMonth())} onChange={v=>setMonth(new Date(month.getFullYear(),Number(v),1))} options={Array.from({length:12},(_,i)=>({value:String(i),label:`${i+1} 月`}))}/></div><DayPicker mode="range" locale={zhCN} weekStartsOn={1} month={month} onMonthChange={setMonth} selected={selected} onSelect={choose} numberOfMonths={small?1:2} startMonth={minimum} endMonth={maximum} disabled={[{before:minimum},{after:maximum}]} showOutsideDays fixedWeeks/><div className="date-picker-footer"><span>{valid?`${from} 至 ${to}`:'请选择有效的开始与结束日期'}</span><Button variant="primary" disabled={!valid} onClick={()=>{onChange(from,to);setOpen(false)}}>应用范围</Button></div></Popover.Content></Popover.Portal></Popover.Root>
}
