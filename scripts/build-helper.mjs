import { spawnSync, execFileSync } from 'node:child_process'
import { mkdirSync, copyFileSync } from 'node:fs'
execFileSync(process.execPath, ['scripts/sync-version.mjs','--check'], {stdio:'inherit'})
// The helper belongs to the same Cargo package as the desktop app. Its first
// build cannot require its own not-yet-created bundle resource.
const config=JSON.parse(process.env.TAURI_CONFIG||'{}')
const env={...process.env,TAURI_CONFIG:JSON.stringify({...config,bundle:{...config.bundle,resources:[]}})}
const result = spawnSync('cargo', ['build', '--manifest-path', 'src-tauri/Cargo.toml', '--bin', 'aurum-taskbar', '--release', '--locked'], { stdio: 'inherit', env })
if (result.status !== 0) process.exit(result.status ?? 1)
mkdirSync('src-tauri/binaries', { recursive: true })
copyFileSync('src-tauri/target/release/aurum-taskbar.exe', 'src-tauri/binaries/AurumTaskbar.exe')
