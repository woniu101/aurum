import { readFileSync, writeFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import path from 'node:path'
const root=fileURLToPath(new URL('../',import.meta.url))
const {version}=JSON.parse(readFileSync(path.join(root,'package.json'),'utf8'))
if(!/^\d+\.\d+\.\d+$/.test(version))throw Error('Stable releases require a stable semantic version')
const name=`Aurum-${version}-Windows-x64-Setup.exe`
const signature=readFileSync(path.join(root,'releases',name+'.sig'),'utf8').trim()
if(!signature||signature.length<50)throw Error('Missing update artifact signature')
const manifest={version,notes:readFileSync(path.join(root,'docs/release-notes.md'),'utf8').trim(),pub_date:new Date().toISOString(),platforms:{'windows-x86_64':{url:`https://github.com/woniu101/aurum/releases/download/v${version}/${name}`,signature}}}
writeFileSync(path.join(root,'releases/latest.json'),JSON.stringify(manifest,null,2)+'\n')
console.log(`Prepared signed update manifest for ${version}`)
