import geometry from './assets/reminderBell.json' with {type:'json'}

type CurvePath = {start:number[];curves:number[][];closed:boolean}
const path = (shape:CurvePath) => `M${shape.start.join(' ')}${shape.curves.map(c=>`C${c.join(' ')}`).join('')}${shape.closed?'Z':''}`
// The Win32 renderer reads this same geometry; do not replace one side independently.
export const BELL_BODY = path(geometry.body)
export const BELL_CLAPPER = path(geometry.clapper)
export const unreadLabel = (count:number) => count > 99 ? '99+' : String(count)
