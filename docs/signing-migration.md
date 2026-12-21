# 换机与签名

只做硬件或调试构建时，无需将正式签名复制到新电脑。可让原电脑长期负责签名。不要提交私钥、密码、调试证书、登录配置或加密备份。GitHub Secrets 留在仓库侧。

## 旧机备份清单

- 在原 Windows 用户下检查 .runtime-auth/signing 中的 AurumAndroid.p12 与 AurumAndroid.dpapi。后者绑定当前环境，不能充当跨机密码。使用本机受信任的密码管理器保管可恢复的密钥库密码。若没有可恢复密码，保留原用户环境和原文件，在完成迁移验证前不要重装系统。
- 单独保存 aurum.key、aurum.key.pub 和适用的签名密码。不得用新密钥替换已有更新公钥。保留当前正式版和对应的公开校验信息供比对。
- 桌摆自 P7 起使用独立的 OTA 签名私钥，默认位置为 `$HOME/.aurum/desk/ota-c1.pem`。它在仓库外，需要单独加密备份。换机后按 [P7 签名说明](../hardware/aurum-desk/firmware/P7.md)恢复本机配置，先用已知签名包验证。勿为已有设备重新生成密钥。
- 使用独立的加密存储介质备份上述签名材料，恢复口令分开保存。不要同步整个 .runtime-auth，其中还包含无关的登录信息。不要把口令发到聊天中。
- 调试版使用本机 debug.keystore，通常位于用户目录 .android。若两台电脑要覆盖安装同一个 Aurum Dev，先用 apksigner verify --print-certs 比较新旧 APK 的签名摘要。不同则先导出应用备份，不要直接卸载。调试密钥可能与其他项目共用，按需单独迁移。

## 新机验证

1. 重新登录所需开发服务。Android 正式构建由受信任的本地环境提供 AURUM_KEYSTORE 和 AURUM_STORE_PASSWORD，别把值写入源码、日志或命令历史。已有正式密钥时不要运行 -InitializeKey。
2. 在隔离目录生成测试包，比较新旧正式 APK 的签名证书 SHA-256，核对包名和 versionCode。Windows 用既有更新公钥验证测试签名。未验证通过不要发布。
3. 参阅 [发布说明](desktop-updates.md)。迁移不要求部署、更新 Secrets 或发布新版本。本文是操作清单，不包含密钥或备份文件。
