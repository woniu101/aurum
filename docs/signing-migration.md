# 换机与签名

只做硬件或调试构建时，无需将正式签名复制到新电脑。可让原电脑长期负责签名。不要提交私钥、密码、调试证书、登录配置或加密备份。GitHub Secrets 留在仓库侧。

## 旧机备份清单

- 在原 Windows 用户下检查 .runtime-auth/signing 中的 AurumAndroid.p12 与 AurumAndroid.dpapi。后者绑定当前环境，不能充当跨机密码。使用本机受信任的密码管理器保管可恢复的密钥库密码。若没有可恢复密码，保留原用户环境和原文件，在完成迁移验证前不要重装系统。
- 单独保存 aurum.key、aurum.key.pub 和适用的签名密码。不得用新密钥替换已有更新公钥。保留当前正式版和对应的公开校验信息供比对。
- 桌摆自 P7 起使用独立的 OTA 签名私钥，默认位置为 `$HOME/.aurum/desk/ota-c1.pem`。它在仓库外，三端备份会默认包含它。换机后按 [P7 签名说明](../hardware/aurum-desk/firmware/P7.md)恢复本机配置，先用已知签名包验证。勿为已有设备重新生成密钥。
- 使用独立的加密存储介质备份上述签名材料，恢复口令分开保存。不要同步整个 .runtime-auth，其中还包含无关的登录信息。不要把口令发到聊天中。
- 调试版使用本机 debug.keystore，通常位于用户目录 .android。若两台电脑要覆盖安装同一个 Aurum Dev，先用 apksigner verify --print-certs 比较新旧 APK 的签名摘要。不同则先导出应用备份，不要直接卸载。调试密钥可能与其他项目共用，按需单独迁移。

## 新机验证

1. 重新登录所需开发服务。Android 正式构建由受信任的本地环境提供 AURUM_KEYSTORE 和 AURUM_STORE_PASSWORD，别把值写入源码、日志或命令历史。已有正式密钥时不要运行 -InitializeKey。
2. 在隔离目录生成测试包，比较新旧正式 APK 的签名证书 SHA-256，核对包名和 versionCode。Windows 用既有更新公钥验证测试签名。未验证通过不要发布。
3. 参阅 [发布说明](desktop-updates.md)。迁移不要求部署、更新 Secrets 或发布新版本。本文是操作清单，不包含密钥或备份文件。

## 加密迁移工具

在两台 Windows 电脑上使用 PowerShell 7.4 或更高版本（pwsh），从项目根目录执行。先确认脚本来自可信的项目提交。无需把密码输入聊天、命令行参数或 Git。备份只含正式签名，不含 Debug、登录信息或数据库。

1. 原电脑用签名生成时的 Windows 用户执行 `pwsh -NoProfile -File scripts/export-signing.ps1`。若 Windows 更新私钥另有密码，按提示输入。已有 AurumWindows.dpapi 或进程中的 TAURI_SIGNING_PRIVATE_KEY_PASSWORD 会自动使用，确保环境变量属于本项目。另设独立迁移密码（至少 16 个字符，建议使用密码管理器生成）。核对输出的 Android 证书摘要。
2. 默认导出到 `.runtime-auth/Aurum-Signing-Backup-v2.enc`。下面的示例指定仓库外的目标路径。已有文件不会被覆盖，重复备份请另选文件名。导出后重新解密，与原机的四个密钥文件逐字节核对。

```powershell
$backup = 'D:\Aurum-Signing-Backup-v2.enc'
pwsh -NoProfile -File scripts/export-signing.ps1 -Path $backup
pwsh -NoProfile -File scripts/import-signing.ps1 -Path $backup -VerifyOnly -CompareLocal
```

3. 将加密文件通过可信介质带到新电脑，口令分开保存。保留原机密钥。新机先校验，再根据本机状态选择一种恢复方式。无参数导入优先读默认 v2 文件，没有时才读同目录旧版文件。指定路径可以避免选错备份。

```powershell
$backup = 'D:\Aurum-Signing-Backup-v2.enc'
pwsh -NoProfile -File scripts/import-signing.ps1 -Path $backup -VerifyOnly
# 全新环境恢复三端
pwsh -NoProfile -File scripts/import-signing.ps1 -Path $backup
# 已有客户端签名时，仅恢复桌摆
# pwsh -NoProfile -File scripts/import-signing.ps1 -Path $backup -DeskOnly
# 已有桌摆密钥时，仅恢复 Windows 和 Android
# pwsh -NoProfile -File scripts/import-signing.ps1 -Path $backup -ClientsOnly
```

4. 恢复后 Android 发布脚本直接使用新的本机 DPAPI 文件。Windows 在单独的临时 PowerShell 会话中设置下列变量。完成本地验证后关闭该会话。

```powershell
$env:TAURI_SIGNING_PRIVATE_KEY_PATH = (Resolve-Path .runtime-auth/signing/aurum.key).Path
$env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = ''
if (Test-Path .runtime-auth/signing/AurumWindows.dpapi) {
    $secure = Get-Content .runtime-auth/signing/AurumWindows.dpapi | ConvertTo-SecureString
    $env:TAURI_SIGNING_PRIVATE_KEY_PASSWORD = [Net.NetworkCredential]::new('', $secure).Password
}
```

## 桌摆与兼容性

- AURUM02 包含 Windows、Android 和桌摆 OTA。AURUM01 只含客户端。新脚本可读取旧版，老脚本不能读取新版。导出时显式使用 `-ClientsOnly` 仍可创建旧版。三端导出找不到桌摆私钥会停止。
- 两版沿用 PBKDF2-SHA256（600000 次，随机盐）和 AES-256-GCM，版本头参与认证。备份中不包含本机 SDK 路径、Wi-Fi 参数或整片 Flash。勿将备份上传 Git。
- OTA 使用 RSA-3072。脚本检查公钥 SPKI 的 SHA-256 并签验随机测试数据。项目指纹为 `ADEE8D18D5436E72935C8707028B87260DF54C732E7EBD2327D3B0B5694A8D32`。指纹来自已通过两种 P9 固件验签的密钥。遇到不匹配请先核对原机，不要自动替换指纹。
- 默认恢复到 `$HOME/.aurum/desk/ota-c1.pem`，可用 `-DeskDirectory` 指定受保护的本地目录。脚本按新机实际路径创建 `hardware/aurum-desk/firmware/p7/local.config`，已有密钥或冲突配置会停止。使用新构建目录，避免 sdkconfig 沿用旧路径。按 [P7](../hardware/aurum-desk/firmware/P7.md) 对已知固件验签。
- `-VerifyOnly` 不写入密钥。`-CompareLocal` 还逐字节比较密钥文件。校验会打开 Android 私钥库并核对项目 Windows 更新公钥，Windows 私钥口令和密钥对仍应通过真实签名测试验证。隔离回归命令为 `pwsh -NoProfile -File tests/signing-migration.ps1`。
