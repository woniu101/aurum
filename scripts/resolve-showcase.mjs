import {createHash} from 'node:crypto'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'

const config=JSON.parse(readFileSync('public/showcase/release.json','utf8'))
const directory='dist-web/showcase'
mkdirSync(directory,{recursive:true})
const headers={Accept:'application/vnd.github+json','User-Agent':'Aurum-showcase-publisher'}
if(process.env.GH_TOKEN)headers.Authorization=`Bearer ${process.env.GH_TOKEN}`
const response=await fetch(`https://api.github.com/repos/woniu101/aurum/releases/tags/${config.tag}`,{headers,signal:AbortSignal.timeout(30000)})
let manifest={available:false}
if(response.status!==404){
  if(!response.ok)throw Error(`Showcase release lookup failed: ${response.status}`)
  const release=await response.json()
  if(!release.draft&&!release.prerelease){
    const load=async name=>{
      const asset=release.assets.find(a=>a.name===name)
      if(!asset||asset.size>10000000)throw Error(`Missing or oversized showcase asset: ${name}`)
      if(!asset.browser_download_url.startsWith(`https://github.com/woniu101/aurum/releases/download/${config.tag}/`))throw Error('Unexpected showcase asset URL')
      const download=await fetch(asset.browser_download_url,{signal:AbortSignal.timeout(90000)})
      if(!download.ok)throw Error(`Showcase download failed: ${download.status}`)
      return Buffer.from(await download.arrayBuffer())
    }
    const [video,captions]=await Promise.all([load(config.videoAsset),load(config.captionsAsset)])
    if(createHash('sha256').update(video).digest('hex')!==config.sha256)throw Error('Showcase video checksum mismatch')
    writeFileSync(`${directory}/aurum.mp4`,video)
    const vtt='WEBVTT\n\n'+captions.toString('utf8').replace(/(\d{2}:\d{2}:\d{2}),(\d{3})/g,'$1.$2')
    writeFileSync(`${directory}/captions.zh-CN.vtt`,vtt)
    manifest={available:true,video:'aurum.mp4',captions:'captions.zh-CN.vtt',durationSeconds:60,tag:config.tag,sha256:config.sha256}
  }
}
writeFileSync(`${directory}/manifest.json`,JSON.stringify(manifest,null,2)+'\n')
console.log(manifest.available?'Full 60-second showcase prepared':'Showcase awaits its public stable release')
