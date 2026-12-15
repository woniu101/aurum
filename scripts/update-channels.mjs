const base = 'https://github.com/woniu101/aurum/releases/download/'
export const channels = ['latest.json','portable.json','android.json']
const stable = /^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/
export function candidates(releases) {
  return releases.filter(r=>!r.draft&&!r.prerelease&&stable.test(r.tag_name))
    .sort((a,b)=>b.tag_name.localeCompare(a.tag_name,'en',{numeric:true}))
}

export async function resolveChannel(releases,channel,read) {
  if(!channels.includes(channel)) throw Error('Unknown channel')
  const release=candidates(releases).find(r=>r.assets.some(a=>a.name===channel))
  if(!release)return {published:false}
  const version=release.tag_name.slice(1)
  const asset=name=>release.assets.find(a=>a.name===name && a.browser_download_url===base+release.tag_name+'/'+name)
  const manifest=asset(channel)
  if(!manifest)throw Error('Unexpected release manifest URL')
  const m=await read(manifest.browser_download_url)
  if(m.version!==version || m.published===false)throw Error('Invalid version')
  const android=channel==='android.json'
  const suffix=android?'Android.apk':channel==='latest.json'?'Windows-x64-Setup.exe':'Windows-x64-Portable.zip'
  const artifact=asset('Aurum-'+version+'-'+suffix)
  const data=android?m:m.platforms?.['windows-x86_64']
  if(!artifact||data?.url!==artifact.browser_download_url)throw Error('Unexpected artifact URL')
  if(android){
    if(!Number.isSafeInteger(m.versionCode)||m.versionCode<1||!Number.isSafeInteger(m.minSdk)||m.minSdk<26||
       m.size!==artifact.size||!Number.isSafeInteger(m.size)||m.size<1||!/^[0-9a-f]{64}$/.test(m.sha256)||
       (artifact.digest && artifact.digest!=='sha256:'+m.sha256))throw Error('Invalid APK metadata')
  }else if(typeof data.signature!=='string'||data.signature.length<50)throw Error('Missing update signature')
  return m
}
