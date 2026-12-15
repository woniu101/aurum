import {test} from 'node:test'
import assert from 'node:assert/strict'
import {resolveChannel} from '../scripts/update-channels.mjs'
const release=(tag,files)=>({tag_name:tag,assets:files.map(name=>({name,size:100,browser_download_url:'https://github.com/woniu101/aurum/releases/download/'+tag+'/'+name}))})
test('separate stable channels ignore drafts, prereleases and absent platforms',async()=>{
  const stable=release('v1.0.0',['latest.json','Aurum-1.0.0-Windows-x64-Setup.exe'])
  const list=[{...release('v1.0.3',['latest.json']),draft:true},stable,{...release('v1.0.2',['android.json']),prerelease:true},release('v1.0.1',['android.json','Aurum-1.0.1-Android.apk'])]
  const windows={version:'1.0.0',platforms:{'windows-x86_64':{signature:'a'.repeat(60),url:stable.assets[1].browser_download_url}}}
  assert.equal(await resolveChannel(list,'latest.json',async()=>windows),windows)
  assert.deepEqual(await resolveChannel(list,'portable.json',()=>assert.fail()),{published:false})
  const apk={version:'1.0.1',minSdk:26,versionCode:2,size:100,sha256:'f'.repeat(64),url:list[3].assets[1].browser_download_url}
  assert.equal(await resolveChannel(list,'android.json',async()=>apk),apk)
  for(const patch of [{size:105},{version:'1.0.0'},{url:'https://example.org/app.apk'},{sha256:'bad'}])
    await assert.rejects(resolveChannel(list,'android.json',async()=>({...apk,...patch})))
  await assert.rejects(resolveChannel(list,'latest.json',async()=>({...windows,platforms:{}})))
})
