import {build} from 'esbuild'
import {mkdirSync,writeFileSync} from 'node:fs'
mkdirSync('.qa/pages-api',{recursive:true})
await build({entryPoints:['service/pages.ts'],bundle:true,format:'esm',platform:'browser',target:'es2022',outfile:'.qa/pages-api/_worker.js'})
writeFileSync('.qa/pages-api/index.html','<!doctype html><title>Aurum API</title><p>Aurum market API. <a href="/health">Service health</a></p>')
console.log('Prepared Cloudflare Pages API bundle in .qa/pages-api')
