# 桌面更新与发行

安装版在“偏好设置 → 版本与更新”检查正式发行版本。自动检查默认开启，每天至多一次；发现新版本提供轻量提示，由用户决定下载。下载完成并通过 Tauri 签名校验后，“重启并安装”才可用。

安装前使用 SQLite `VACUUM INTO` 创建一致性备份，保存到应用数据目录的 `backups/`。停止任务栏子程序并等待退出后再启动安装器，主程序和任务栏一起升级。备份失败或子程序未退出时停止更新并显示错误。下载或签名失败不会替换当前程序。

便携版使用同一个正式更新渠道，但只提供下载便携包入口。退出旧程序，完整解压新版并覆盖 `Aurum.exe`、`binaries/AurumTaskbar.exe` 即可；默认数据位于用户应用数据目录，升级不会清除数据。安装版通过 NSIS 创建的 `.aurum-installed` 标识区分，便携包不含该标识，保留同目录 `LICENSE.txt` 授权文本。

## GitHub 发布链路

1. 修改根 `package.json` 版本，运行 `npm run version:sync`，更新 `docs/release-notes.md`。
2. 在 GitHub Actions 手动运行 `Prepare Aurum Desktop Release`。工作流检查版本、测试、构建并签署安装包，生成下载包、`latest.json`、`.sig` 和 SHA-256 校验文件，上传到相应版本的 **草稿发行**。
3. 人工验收后发布该草稿。已公开的版本禁止覆盖，应使用新版本号。
4. 正式 Release 发布后，`Refresh Web After Release` 触发 `main` 分支的 `Publish Aurum Web`，从 GitHub 最新正式发行中提取 `latest.json` 并重新部署网页。Pages 环境继续只允许 `main`，不直接从版本标签部署。草稿、预发布和无签名清单的版本不进入正式更新渠道。普通网页部署也会保留已公开的更新清单。
5. 客户端读取 `https://woniu101.github.io/aurum/updates/latest.json`，按版本比较下载该清单指定的 GitHub Release 安装包。首次正式发布前，该地址返回 `{"published":false}`，客户端明确显示尚无正式发行，不把草稿误报为更新。

## 签名维护

公钥内置于 `src-tauri/tauri.conf.json`。私钥独立保存在维护者本机及仓库加密 Actions Secret `TAURI_SIGNING_PRIVATE_KEY`，如有密码则配置 `TAURI_SIGNING_PRIVATE_KEY_PASSWORD`。签名私钥不进入 Git、日志或下载包；请单独安全备份，后续发行需继续使用同一把密钥。

本机打包时设置 `TAURI_SIGNING_PRIVATE_KEY` 为私钥路径，运行 `npm run desktop:build`、`npm run web:build`、`npm run service:build-pages`、`npm run release:package`。发行目录含安装版、便携版、网页、行情服务、更新清单、签名及校验文件；程序包不包含 `docs` 或 README。

图标、版本信息、更新说明、下载进度、异常和安装确认均使用 Aurum 自身弹窗。更新状态与价格提醒的未读数相互独立。

本轮桌面表现已由用户人工验收确认。自动检查、模拟组件状态及更新包签名已自动验证；真实跨版本安装与重启在后续实际版本更新时补验。

本次 1.0.0 收尾为维护者明确要求保留版本号的例外：重新构建、签名并替换该版本的发行资源，使标签与最终源码一致。已经安装的早期 1.0.0 不会触发版本升级，应手动重装或覆盖便携包；后续常规发行仍递增版本号，不覆盖公开版本。
