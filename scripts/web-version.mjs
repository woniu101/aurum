import {readFileSync,writeFileSync} from 'node:fs'
const html=readFileSync('dist-web/index.html','utf8')
const entry=html.match(/<script[^>]*type="module"[^>]*src="[^"]*\/([^"/]+\.js)"/)?.[1]
if(!entry)throw Error('No web entry found')
writeFileSync('dist-web/version.json',JSON.stringify({entry}))
