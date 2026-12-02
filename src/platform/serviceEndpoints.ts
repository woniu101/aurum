export const RETIRED_OFFICIAL_SERVICES = ['https://aurum-market-api.aurum-gold-workbench.workers.dev']
export function serviceOrigin(value: string) {
  let url: URL
  try {url=new URL(value)} catch {throw Error('请输入完整的 HTTPS 服务地址。')}
  const local=url.protocol==='http:'&&['localhost','127.0.0.1'].includes(url.hostname)
  if(url.username||url.password||(!local&&url.protocol!=='https:'))throw Error('行情服务需使用 HTTPS，本机开发地址除外。')
  if(url.pathname!=='/'||url.search||url.hash)throw Error('请填写服务根地址，不包含 /api、查询参数或锚点。')
  return url.origin
}
export function serviceBases(primary: string, alternatives: string[], configured?: string, preferred?: string) {
  const defaults=[...new Set([primary,...alternatives].filter(Boolean).map(serviceOrigin))].filter(base=>!RETIRED_OFFICIAL_SERVICES.includes(base))
  let selected=configured?serviceOrigin(configured):defaults[0]
  if(RETIRED_OFFICIAL_SERVICES.includes(selected))selected=defaults[0]
  if(!selected)throw Error('尚未配置行情服务，请在设置中连接服务。')
  const bases=defaults.includes(selected)?defaults:[selected]
  return preferred&&bases.includes(preferred)?[preferred,...bases.filter(base=>base!==preferred)]:bases
}
