import { spawnSync } from 'node:child_process'
import { mkdirSync, copyFileSync } from 'node:fs'
const result = spawnSync('cargo', ['build', '--manifest-path', 'src-tauri/Cargo.toml', '--bin', 'aurum-taskbar', '--release', '--locked'], { stdio: 'inherit' })
if (result.status !== 0) process.exit(result.status ?? 1)
mkdirSync('src-tauri/binaries', { recursive: true })
copyFileSync('src-tauri/target/release/aurum-taskbar.exe', 'src-tauri/binaries/aurum-taskbar.exe')
