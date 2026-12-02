# 开发与发布

Windows 开发需要 Node.js 22.18+、Rust MSVC、C++ Build Tools 与 WebView2。

```sh
npm ci
npm run desktop:dev
```

正式主程序名为 `Aurum.exe`，资源为 `binaries/AurumTaskbar.exe`。内部 Cargo 目标保持 `aurum-desktop` 与 `aurum-taskbar`，构建脚本负责正式命名和初次构建资源。

## 检查与打包

```sh
npm run check:web
npm run check:rust
npm run desktop:build
npm run service:build-pages
```

在 PowerShell 中设置网页入口后构建：

```powershell
$env:VITE_MARKET_API_URL='https://aurum-api.pages.dev'
$env:VITE_MARKET_API_FALLBACKS='https://aurum-market-api.aurum-gold-workbench.workers.dev'
npm run web:build
npm run release:package
```

发布脚本在 `.qa` 创建独立暂存目录，输出安装包、便携包、网页包、独立服务包和 `SHA256SUMS.txt`，不复制授权文件、个人数据库或开发缓存。

`scripts/package-release.ps1 -CleanHistory` 在新包可读取并生成校验值后清理 `releases` 的旧 Aurum 产物，删除前核对绝对路径与符号链接。用户数据不在清理范围内。

## 版本与本地数据

`package.json` 是版本来源，修改后运行 `npm run version:sync` 同步 Cargo 清单及锁文件。Tauri、前端和服务读取同一来源，`check:version` 检查一致性。

数据目录为 `%APPDATA%/com.aurum.desktop/aurum.sqlite3`，`AURUM_DATA_DIR` 可指定独立测试目录。升级沿用应用标识、数据和偏好。

桌面按 [验收清单](verification-1.0.md) 由用户人工确认，不使用 computer-use。首发正式发布前保存为 GitHub Release 草稿。
