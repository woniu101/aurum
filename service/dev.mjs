import http from 'node:http'
import gateway from './worker.ts'
const port = Number(process.env.PORT ?? 8787)
const env = { ALLOWED_ORIGINS: process.env.ALLOWED_ORIGINS }
http.createServer(async (req, res) => {
  try {
    const response = await gateway.fetch(new Request(`http://127.0.0.1:${port}${req.url}`, {method:req.method,headers:req.headers}), env)
    res.writeHead(response.status,Object.fromEntries(response.headers));res.end(Buffer.from(await response.arrayBuffer()))
  } catch { res.writeHead(500,{'Content-Type':'application/json'});res.end(JSON.stringify({error:'服务内部错误'})) }
}).listen(port,'127.0.0.1',()=>console.log(`Aurum local gateway http://127.0.0.1:${port}`))
