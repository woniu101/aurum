export function extremaMarks(prices: (number|null)[]) {
  const valid=prices.map((value,index)=>({value,index})).filter((p):p is {value:number;index:number}=>p.value!==null&&Number.isFinite(p.value))
  if(!valid.length)return []
  const high=valid.reduce((a,b)=>b.value>a.value?b:a), low=valid.reduce((a,b)=>b.value<a.value?b:a)
  return [{point:high,name:'最高',top:true},{point:low,name:'最低',top:false}].map(({point,name,top})=>({name,value:point.value,coord:[point.index,point.value],label:{position:top?'top':'bottom',align:point.index<prices.length*.22?'left':point.index>prices.length*.78?'right':'center',distance:8}}))
}

