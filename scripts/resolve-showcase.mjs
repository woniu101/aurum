import {createHash} from 'node:crypto'
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'

const config=JSON.parse(readFileSync('public/showcase/source.json','utf8'))
const directory='dist-web/showcase'
mkdirSync(directory,{recursive:true})
const video=readFileSync(config.videoFile)
const captions=readFileSync(config.captionsFile,'utf8')
if(video.length>10000000)throw Error('Showcase video exceeds the web size limit')
if(createHash('sha256').update(video).digest('hex')!==config.sha256)throw Error('Showcase video checksum mismatch')
writeFileSync(`${directory}/Aurum-Showcase.mp4`,video)
const vtt='WEBVTT\n\n'+captions.replace(/(\d{2}:\d{2}:\d{2}),(\d{3})/g,'$1.$2')
writeFileSync(`${directory}/captions.zh-CN.vtt`,vtt)
const manifest={available:true,video:'Aurum-Showcase.mp4',captions:'captions.zh-CN.vtt',durationSeconds:config.durationSeconds,sha256:config.sha256}
writeFileSync(`${directory}/manifest.json`,JSON.stringify(manifest,null,2)+'\n')
console.log('Full 60-second showcase prepared from repository media')
