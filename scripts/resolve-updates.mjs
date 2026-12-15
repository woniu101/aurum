import {mkdirSync,writeFileSync} from 'node:fs'
import {channels,resolveChannel,candidates} from './update-channels.mjs'
const headers={Accept:'application/vnd.github+json','User-Agent':'Aurum-release-publisher'}
if(process.env.GH_TOKEN)headers.Authorization='Bearer '+process.env.GH_TOKEN
async function read(url, headers={}) {
  const response=await fetch(url,{headers,signal:AbortSignal.timeout(30000)})
  if(!response.ok)throw Error('Release lookup failed '+response.status)
  return response.json()
}
const releases=[]
for(let page=1; ;page++){
  const batch=await read('https://api.github.com/repos/woniu101/aurum/releases?per_page=100&page='+page,headers)
  releases.push(...batch)
  if(batch.length<100||channels.every(name=>candidates(releases).some(r=>r.assets.some(a=>a.name===name))))break
}
mkdirSync('dist-web/updates',{recursive:true})
for(const name of channels){
  const manifest=await resolveChannel(releases,name,read)
  writeFileSync('dist-web/updates/'+name,JSON.stringify(manifest,null,2)+'\n')
  console.log(name,manifest.version??'not yet published')
}
