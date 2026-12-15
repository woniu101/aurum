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
$env:VITE_MARKET_API_FALLBACKS=''
npm run web:build
npm run release:package
```

发布脚本在 `.qa` 创建独立暂存目录，输出安装包、便携包、网页包、独立服务包和 `SHA256SUMS.txt`，不复制 CLI 授权凭证、个人数据库或开发缓存。网页分发包仅含应用本体，宣传片、封面和字幕由仓库及 Pages 单独发布，不放进 Release。

`scripts/package-release.ps1 -CleanHistory` 在新包可读取并生成校验值后清理 `releases` 的旧 Aurum 产物，删除前核对绝对路径与符号链接。用户数据不在清理范围内。

## 版本与本地数据

`package.json` 是版本来源，修改后运行 `npm run version:sync` 同步 Cargo 清单及锁文件。Tauri、前端和服务读取同一来源，`check:version` 检查一致性。

数据目录为 `%APPDATA%/com.aurum.desktop/aurum.sqlite3`，`AURUM_DATA_DIR` 可指定独立测试目录。升级沿用应用标识、数据和偏好。

桌面按 [验收清单](verification-1.0.md) 由用户人工确认，不使用 computer-use。首发正式发布前保存为 GitHub Release 草稿。

## 新电脑接力

首次运行 `git clone https://github.com/woniu101/aurum.git`，进入 aurum 根目录。已有副本先检查 `git status -sb`，保留本机工作后再运行 `git pull --ff-only`。新任务建议使用 codex/ 前缀的分支。切换电脑前先提交并推送，Git 不会传输本地未提交工作或 Fusion 云项目。

| 目标 | 环境与检查 |
| --- | --- |
| [Aurum Desk](../hardware/aurum-desk/README.md) | 嘉立创 EDA 专业版、Autodesk Fusion、ESP-IDF。核对软件版本和串口，当前仍在设计阶段。单做硬件无需安装其他端环境。 |
| Windows | 见上文。npm run build 构建桌面前端，npm run check:rust 构建任务栏辅助程序并运行 Rust 测试。 |
| Web 与服务 | Node.js 22.18+ 或 24，根目录 npm ci。npm run web:dev 或 npm run service:dev。验证用 npm run check:web、npm run web:build 和 npm run service:build-pages。 |
| Android | Android Studio 打开 android 目录，安装 SDK 37，使用自带 JBR 启动。Gradle 守护进程配置为 JDK 25，首次同步可能联网下载。 |
| 宣传片 | npm --prefix promo ci，npm --prefix promo run check，npm --prefix promo run studio |

在 android 目录下用 PowerShell 验证调试构建。

```powershell
.\gradlew.bat testDebugUnitTest lintDebug assembleDebug
```

请在每台机器独立配置 SDK 和账号登录。不要复制依赖缓存、本机 local.properties 或整个授权目录。参阅 [交接进度](project-status.md)、[签名迁移](signing-migration.md) 与 [自建服务](self-hosting.md)。
