export class MarketRequestError extends Error {
  readonly retryable: boolean
  constructor(message: string, retryable = true) { super(message);this.retryable=retryable;this.name='MarketRequestError' }
}
export async function requestJSON<T>(base: string, path: string, options: { timeoutMs?:number; fetcher?:typeof fetch } = {}): Promise<T> {
  const controller = new AbortController()
  let timedOut = false
  const timer = setTimeout(()=>{timedOut=true;controller.abort()}, options.timeoutMs ?? 12000)
  try {
    const response = await (options.fetcher ?? fetch)(base+path,{signal:controller.signal,credentials:'omit'})
    let data
    try { data=await response.json() } catch (error) { if(controller.signal.aborted)throw error;throw new MarketRequestError('行情服务返回了无法读取的数据，请稍后重试。',false) }
    if (!response.ok) throw new MarketRequestError(response.status===403?'此服务未允许当前网页访问，请检查服务配置。':`行情服务暂不可用（HTTP ${response.status}），正在等待重试。`,response.status>=500)
    return data as T
  } catch (error) {
    if (error instanceof MarketRequestError) throw error
    if (timedOut) throw new MarketRequestError('行情服务连接超时，请重试或在设置中检测连接。')
    throw new MarketRequestError('当前网络无法连接行情服务，请检查网络或切换备用服务。')
  } finally { clearTimeout(timer) }
}
export async function requestServices<T>(bases: string[], path: string, options: { timeoutMs?:number; fetcher?:typeof fetch } = {}) {
  let last: unknown
  for (const endpoint of [...new Set(bases)]) {
    try { return {value:await requestJSON<T>(endpoint,path,options),endpoint} }
    catch (error) { last=error;if(error instanceof MarketRequestError&&!error.retryable)throw error }
  }
  throw last ?? new MarketRequestError('尚未配置行情服务。',false)
}
