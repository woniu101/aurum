import { readFileSync, statSync, existsSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { channels, resolveChannel } from './update-channels.mjs'

const {version} = JSON.parse(readFileSync('package.json','utf8'))
const tag_name='v'+version
const root='https://github.com/woniu101/aurum/releases/download/'+tag_name+'/'
const file=name=>'releases/'+name
const sha256=name=>createHash('sha256').update(readFileSync(file(name))).digest('hex')
const onlyAndroid=process.argv.includes('--android-only')
const all=onlyAndroid||process.argv.includes('--android')
const assets=[]
for(const suffix of onlyAndroid?['Android.apk']:['Windows-x64-Setup.exe','Windows-x64-Portable.zip',...(all?['Android.apk']:[])]) {
  const name='Aurum-'+version+'-'+suffix
  assets.push({name,browser_download_url:root+name,size:statSync(file(name)).size,digest:'sha256:'+sha256(name)})
}
for(const channel of channels){
  if((channel==='android.json'&&!all)||(channel!=='android.json'&&onlyAndroid))continue
  assets.push({name:channel,browser_download_url:root+channel})
  const manifest=await resolveChannel([{tag_name,assets}],channel,async()=>JSON.parse(readFileSync(file(channel),'utf8')))
  if(manifest.version!==version)throw Error('Stale manifest '+channel)
  if(channel!=='android.json'){
    const {url,signature}=manifest.platforms['windows-x86_64']
    const name=url.slice(root.length)
    if(signature!==readFileSync(file(name+'.sig'),'utf8').trim())throw Error('Signature mismatch '+name)
    const comment=Buffer.from(signature,'base64').toString().split('\n').find(line=>line.startsWith('trusted comment:'))
    if(!comment?.includes(version))throw Error('Wrong version in signature '+name)
  }
  console.log(channel,version,'OK')
}
if(onlyAndroid)process.exit(0)
for(const line of readFileSync(file('SHA256SUMS.txt'),'utf8').trim().split(/\r?\n/)) {
  const [hash,name]=line.split('  ')
  if(!/^[A-Za-z0-9.-]+$/.test(name)||!existsSync(file(name))||hash!==sha256(name))throw Error('Checksum mismatch '+name)
}
console.log('SHA256SUMS OK')
