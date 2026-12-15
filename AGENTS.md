# Aurum 开发约定

开始工作前读 [当前进度](docs/project-status.md) 和目标端说明。以用户最新决定为准，用中文沟通。切换电脑前先提交并推送相应改动，接手时检查 git status 和 git pull --ff-only，保留本地未提交工作。

- 构建与测试见 [开发指南](docs/development.md)。按改动范围运行检查。Windows GUI 由用户人工验收。Android 优先指定模拟器序列号，避免误操作连接的真机，勿卸载已有应用清数据。
- 交互与术语见 [设计约定](docs/design-system.md)。行情保留来源时间，演示值必须标明，勿将断网缓存当成新行情。Windows 和 Android 默认本机直连，Web 使用独立服务。
- 版本由 package.json 和 scripts/sync-version.mjs 管理，同时检查 Android versionCode。用户未要求时不改版本、打标签、发布 Release 或重建签名。推送 main 会发布网页。正式版附件不放宣传片、封面和字幕。
- 本地签名、账号凭证、SDK 路径、数据库和构建产物不入库。不要输出密码或私钥。换机先看 [密钥迁移](docs/signing-migration.md)。
- 硬件从 [Aurum Desk](hardware/aurum-desk/README.md) 开始。设计目标、仿真结果和样机实测分别记录。优先单色打印、常用器件、可拆装。不要把概念图当工程图。
