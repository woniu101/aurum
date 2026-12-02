import { mkdirSync, writeFileSync } from 'node:fs'
const headers={Accept:'application/vnd.github+json','User-Agent':'Aurum-release-publisher'}
if(process.env.GH_TOKEN)headers.Authorization=`Bearer ${process.env.GH_TOKEN}`
const response=await fetch('https://api.github.com/repos/woniu101/aurum/releases/latest',{headers,signal:AbortSignal.timeout(30000)})
let manifest={published:false}
if(response.status!==404){
  if(!response.ok)throw Error(`Release lookup failed: ${response.status}`)
  const release=await response.json()
  if(release.draft||release.prerelease)throw Error('Only stable public releases can enter the update channel')
  const asset=release.assets.find(a=>a.name==='latest.json')
  if(!asset)throw Error('The published stable release has no signed update manifest')
  const download=await fetch(asset.browser_download_url,{signal:AbortSignal.timeout(30000)})
  if(!download.ok)throw Error('Could not retrieve published update manifest')
  manifest=await download.json()
  const target=manifest.platforms?.['windows-x86_64']
  if(!/^\d+\.\d+\.\d+$/.test(manifest.version)||`v${manifest.version}`!==release.tag_name||!target?.signature||!target.url?.startsWith(`https://github.com/woniu101/aurum/releases/download/${release.tag_name}/`))throw Error('Invalid official update manifest')
}
mkdirSync('dist-web/updates',{recursive:true})
writeFileSync('dist-web/updates/latest.json',JSON.stringify(manifest,null,2)+'\n')
console.log(manifest.published===false?'No public stable release yet':`Published update channel: ${manifest.version}`)
