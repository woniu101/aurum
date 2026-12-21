import type { Quote } from '../market'

export const bankIds = ['cgb','czb','cib','cmbc','cncb','icbc']
export function validQuote(id:string, q:Quote | undefined, now:number): q is Quote {
  return !!q && q.bankId===id && bankIds.includes(id)
    && [q.buy,q.sell,q.previous,q.sellPrevious].every(n=>Number.isFinite(n)&&n>0&&n<=1_000_000)
    && Number.isSafeInteger(q.timestamp) && q.timestamp>=1_500_000_000_000 && q.timestamp<=now+30_000
}

// A repeated source timestamp may confirm a cached price, never revise it.
export function acceptsQuote(id:string,q:Quote|undefined,now:number,old?:Quote): q is Quote {
  return validQuote(id,q,now) && (!old || q.timestamp>old.timestamp ||
    (q.timestamp===old.timestamp && q.buy===old.buy && q.sell===old.sell &&
     q.previous===old.previous && q.sellPrevious===old.sellPrevious))
}

export type Demand = { page:string; period:string; active:string; side:string; visible:string[]; compare:string[] }
export function chartPlan({page,period,active,side,visible,compare}:Demand) {
  const tasks:{key:string; path:string; ttl:number; kind:'history'|'trend'}[]=[]
  const chart = page==='overview'||page==='analysis'
  const trends = new Set(page==='compare'?compare:page==='overview'?visible:[])
  if (chart) trends.add(active)
  for (const bank of trends) {
    if (!bankIds.includes(bank)) continue
    tasks.push({key:bank+':'+side,path:'/api/trend?bank='+bank+'&side='+side,
      ttl:bank===active?10000:60000,kind:'trend'})
  }
  if (chart && period==='week') tasks.push({key:active+':five',path:'/api/five?bank='+active,ttl:60000,kind:'trend'})
  if (page==='calendar'||page==='history'||(chart&&!['today','week'].includes(period)))
    tasks.push({key:active+':history',path:'/api/history?bank='+active,ttl:900000,kind:'history'})
  return tasks
}

// A lock protects the whole read/fetch/write sequence across tabs. Each path
// occupies a single bounded slot. Never reuse results from a different service.
export interface Sample<T> { source:string; at:number; data:T }
export async function sample<T>(source:string, ttl:number, read:()=>Promise<Sample<T>|undefined>,
  write:(value:Sample<T>)=>Promise<void>, fetchData:()=>Promise<T>) {
  const old=await read().catch(()=>undefined)
  const age=old?Date.now()-old.at:Infinity
  if(old && old.source===source && age>=0 && age<ttl) return old.data
  const data=await fetchData()
  await write({source,at:Date.now(),data}).catch(()=>{})
  return data
}

export function validSeries(kind:string, rows:unknown) {
  if(!Array.isArray(rows) || (kind==='history'&&!rows.length)) return false
  let last=''
  const price=(n:number)=>Number.isFinite(n)&&n>0&&n<=1_000_000
  return rows.every(row=>{
    const time = kind==='history' ? row?.date : row?.time
    if(typeof time!=='string' || time<=last || time.length!==(kind==='history'?10:19)) return false
    const stamp = Date.parse(time.replace(' ','T')+(kind==='history'?'T00:00:00Z':'Z'))
    if(!Number.isFinite(stamp)||new Date(stamp).toISOString().slice(0,time.length).replace('T',' ')!==time) return false
    last=time
    return kind==='history'
      ? [row.open,row.close,row.high,row.low].every(price) && row.low<=Math.min(row.open,row.close)
          && row.high>=Math.max(row.open,row.close) && Number.isFinite(row.change) && typeof row.weekend==='boolean'
      : price(row.price)
  })
}
