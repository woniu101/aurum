import gateway from './worker'
import type { Env } from './worker'
export default {
  fetch(request: Request,env: Env) {
    const url=new URL(request.url)
    if(url.pathname==='/'){url.pathname='/health';request=new Request(url,request)}
    return gateway.fetch(request,env)
  }
}
