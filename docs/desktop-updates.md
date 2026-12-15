# Aurum 更新与发行

GitHub Releases 托管安装包，GitHub Pages 在 `/aurum/updates/` 发布更新清单。下载更新不经过行情 API。三种安装渠道独立选择有对应清单的稳定版，草稿和预发布不会推送。没有对应发行时，清单返回 `{"published":false}`。同版本不会触发更新。

| 客户端 | 清单 | 下载及校验 |
| --- | --- | --- |
| Windows 安装版 | `latest.json` | GitHub Release 的 Setup.exe，Tauri 签名 |
| Windows 便携版 | `portable.json` | 同版本 Portable.zip，Tauri 签名 |
| Android 正式版 | `android.json` | APK 的 SHA-256、长度、包名、版本、最低系统版本和安装签名 |
| 网页 | `version.json` | 检查网页入口文件名变化，提示手动刷新 |

## Windows

在「偏好设置 → 版本与更新」手动检查，或开启每日检查。下载支持取消，下载失败可重试。签名校验通过后由用户确认安装。应用用 SQLite `VACUUM INTO` 在用户数据目录的 `backups/` 创建一致性备份，任务栏进程退出后才进入安装。安装版通过 NSIS 创建的 `.aurum-installed` 标识识别。

便携版从 1.0.1 开始支持应用内更新。旧版首次升级请退出托盘，解压至新目录。便携版更新助手在当前目录准备已验签的文件，等旧进程退出后只替换 `Aurum.exe`、`binaries/AurumTaskbar.exe` 和 `LICENSE.txt`。替换失败或新进程在四秒内退出时尝试恢复旧文件并重启。准备失败时可手动下载。目录需要写权限和 Windows PowerShell。启动存活检测不能判断所有运行时故障，数据库备份不会自动覆盖现有数据。

## Android

正式版在确认下载后获取更高 versionCode 的 APK，系统负责最终安装。已安装应用的签名是客户端验证依据。更新不能更换签名，也不支持用正式包覆盖同包名的旧调试签名。参见 [Android 迁移步骤](../android/README.md)。

Windows 上使用 Android Studio 的 JBR 设置 JAVA_HOME，并设置 ANDROID_HOME。首次建立独立发行身份时才使用 `scripts/android-release.ps1 -InitializeKey`。已有密钥时直接运行 `scripts/android-release.ps1`。脚本从 Gradle 读取实际版本及最低 API，调用 apksigner 验证产物，并将 APK 与 android.json 放入 releases。使用独立签名环境时从进程环境提供 AURUM_KEYSTORE 与 AURUM_STORE_PASSWORD，别名为 aurum。

本地密钥位于被忽略的 `.runtime-auth/signing/`，文件为 AurumAndroid.p12 和 AurumAndroid.dpapi。后者依赖生成它的 Windows 用户环境。请在受控位置单独备份密钥及可恢复密码，单独复制 DPAPI 文件无法保证换机恢复。勿提交密钥或在日志中输出密码。Windows 更新签名公钥位于 src-tauri/tauri.conf.json，私钥与 Android 密钥分开管理。

## 本地验证

在仓库根目录运行 `node scripts/verify-release.mjs --android` 校对两端更新清单及校验文件。只有 Android 产物时使用 `--android-only`。Windows 可运行 `python tests/portable-update.py` 验证正常替换、快速退出回滚和缺失程序文件被拒绝。测试在 .qa 下使用独立程序，不会启动桌面主界面。

## 维护者发布流程

1. 修改 package.json 版本并运行 `npm run version:sync`。Android 每次正式升级还需在 android/app/build.gradle 递增 versionCode。更新 docs/release-notes.md。
2. 验证源码与版本一致后，从目标提交手动运行 Prepare Aurum Desktop Release。工作流使用 TAURI_SIGNING_PRIVATE_KEY 和可选密码 TAURI_SIGNING_PRIVATE_KEY_PASSWORD 创建并签署 Windows 产物，只上传列明的附件到草稿。
3. 发布 Android 时，在同一提交运行 Prepare Aurum Android Release。需要配置 AURUM_KEYSTORE_BASE64 与 AURUM_STORE_PASSWORD 两项加密 Secrets。也可在本地签名，只将正式 APK 和 android.json 加到同一草稿。不得上传调试包、密钥或宣传媒体。
4. 核对签名、清单、下载地址和版本号，人工验收后发布草稿。发布后 Refresh Web After Release 从 main 触发 Publish Aurum Web，重新从正式发行解析清单。常规网页部署也使用这套逻辑。
5. 通过已发布地址检查三个清单，再用较低版本验证下载、备份、安装和重启。跨平台发布可以不同步，缺少某端时沿用该端上一次有清单的正式版本。
