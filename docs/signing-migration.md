# 换机与签名

只做硬件或调试构建时，无需将正式签名复制到新电脑。可让原电脑长期负责签名。不要提交私钥、密码、调试证书、登录配置或加密备份。GitHub Secrets 留在仓库侧。

## 旧机备份清单

- 在原 Windows 用户下检查 .runtime-auth/signing 中的 AurumAndroid.p12 与 AurumAndroid.dpapi。后者绑定当前环境，不能充当跨机密码。使用本机受信任的密码管理器保管可恢复的密钥库密码。若没有可恢复密码，保留原用户环境和原文件，在完成迁移验证前不要重装系统。
- 单独保存 aurum.key、aurum.key.pub 和适用的签名密码。不得用新密钥替换已有更新公钥。保留当前正式版和对应的公开校验信息供比对。
- 使用独立的加密存储介质备份上述签名材料，恢复口令分开保存。不要同步整个 .runtime-auth，其中还包含无关的登录信息。不要把口令发到聊天中。
- 调试版使用本机 debug.keystore，通常位于用户目录 .android。若两台电脑要覆盖安装同一个 Aurum Dev，先用 apksigner verify --print-certs 比较新旧 APK 的签名摘要。不同则先导出应用备份，不要直接卸载。调试密钥可能与其他项目共用，按需单独迁移。

## 新机验证

1. 重新登录所需开发服务。Android 正式构建由受信任的本地环境提供 AURUM_KEYSTORE 和 AURUM_STORE_PASSWORD，别把值写入源码、日志或命令历史。已有正式密钥时不要运行 -InitializeKey。
2. 在隔离目录生成测试包，比较新旧正式 APK 的签名证书 SHA-256，核对包名和 versionCode。Windows 用既有更新公钥验证测试签名。未验证通过不要发布。
3. 参阅 [发布说明](desktop-updates.md)。迁移不要求部署、更新 Secrets 或发布新版本。本文是操作清单，不包含密钥或备份文件。
## 加密迁移工具

在两台 Windows 电脑上使用 PowerShell 7.4 或更高版本（pwsh），从项目根目录执行。先确认脚本来自可信的项目提交。无需把密码输入聊天、命令行参数或 Git。备份只含正式签名，不含 Debug、登录信息或数据库。

1. 原电脑用签名生成时的 Windows 用户执行 `pwsh -NoProfile -File scripts/export-signing.ps1`。若 Windows 更新私钥另有密码，按提示输入。已有 AurumWindows.dpapi 或进程中的 TAURI_SIGNING_PRIVATE_KEY_PASSWORD 会自动使用，确保环境变量属于本项目。另设独立迁移密码（至少 16 个字符，建议使用密码管理器生成）。核对输出的 Android 证书摘要。
2. 使用 `pwsh -NoProfile -File scripts/import-signing.ps1 -VerifyOnly` 校验默认备份。将 .runtime-auth/Aurum-Signing-Backup.enc 通过可信介质单独带至新机。口令分开保存，原机密钥继续保留。
3. 新机运行 `pwsh -NoProfile -File scripts/import-signing.ps1 -Path 'D:\Aurum-Signing-Backup.enc'`，替换实际路径。输入迁移密码，对照原机摘要。若已有 .runtime-auth/signing，先加 -VerifyOnly 只验证，勿覆盖或删除已有密钥。两个脚本均可用 -Path 指定备份文件。
4. 恢复后 Android 发布脚本直接使用新的本机 DPAPI 文件。Windows 在单独的临时 PowerShell 会话中设置下列变量。完成本地验证后关闭该会话。

```powershell
$env:TAURI_SIGNING_PRIVATE_KEY_PATH = (Resolve-Path .runtime-auth/signing/aurum.key).Path
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = ''
if (Test-Path .runtime-auth/signing/AurumWindows.dpapi) {
    $secure = Get-Content .runtime-auth/signing/AurumWindows.dpapi | ConvertTo-SecureString
    $env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = [Net.NetworkCredential]::new('', $secure).Password
}
```

备份格式 AURUM01 使用 PBKDF2-SHA256（600000 次，随机盐）和 AES-256-GCM。导入验证文件、Android 私钥库及项目更新公钥，不验证 Windows 私钥口令或密钥对。发布前仍需做签名测试。可用 `pwsh -NoProfile -File tests/signing-migration.ps1` 在隔离临时目录做模拟测试。
