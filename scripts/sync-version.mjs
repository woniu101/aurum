import { readFileSync, writeFileSync } from 'node:fs'
const read = name => readFileSync(new URL('../'+name,import.meta.url),'utf8').replace(/\r\n/g,'\n')
const root = JSON.parse(read('package.json')), version=root.version
if (!/^\d+\.\d+\.\d+(?:-[\w.-]+)?$/.test(version)) throw Error('Invalid package.json release version')
const files = {
  'src-tauri/Cargo.toml':read('src-tauri/Cargo.toml').replace(/(\[package\][\s\S]*?\nversion = ")[^"]+/, (_,prefix) => prefix+version),
  'src-tauri/Cargo.lock':read('src-tauri/Cargo.lock').replace(/(name = "aurum-desktop"\nversion = ")[^"]+/, (_,prefix) => prefix+version),
}
const lock = JSON.parse(read('package-lock.json'));lock.name=root.name;lock.version=version;lock.packages[''].name=root.name;lock.packages[''].version=version
files['package-lock.json']=JSON.stringify(lock,null,2)+'\n'
const promo = JSON.parse(read('promo/package.json'))
const promoLock = JSON.parse(read('promo/package-lock.json'))
promo.version = promoLock.version = promoLock.packages[''].version = version
files['promo/package.json'] = JSON.stringify(promo,null,2)+'\n'
files['promo/package-lock.json'] = JSON.stringify(promoLock,null,2)+'\n'
files['android/app/build.gradle'] = read('android/app/build.gradle').replace(/versionName '[^']+'/, "versionName '"+version+"'")
const check=process.argv.includes('--check')
for (const [name,value] of Object.entries(files)) {
  if (check && read(name).replace(/\r\n/g,'\n')!==value.replace(/\r\n/g,'\n')) throw Error(`${name} differs from package.json; run npm run version:sync`)
  if (!check) writeFileSync(new URL('../'+name,import.meta.url),value)
}
if (JSON.parse(read('src-tauri/tauri.conf.json')).version!=='../package.json') throw Error('Tauri must read its version from ../package.json')
if (!files['src-tauri/Cargo.lock'].includes(`name = "aurum-desktop"\nversion = "${version}"`)) throw Error('Cargo application package was not found')
console.log(`Aurum ${version}: ${check?'version consistency verified':'version files synchronized'}`)
