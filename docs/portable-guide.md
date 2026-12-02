# Aurum 桌面版

先从系统托盘退出旧版，再双击 `Aurum.exe`。请将主程序与 `binaries/AurumTaskbar.exe` 一起保留。

无需安装 Node.js 或 Rust，需要 Windows WebView2 运行环境；安装包会检测该环境。

- 桌面悬浮窗：名称和价格区域可拖动，锁定后固定位置；走势图和按钮保留各自操作。极简模式整块可拖动，双击打开完整走势，右键切换模式。
- 提醒：未读显示金色数字角标，监控中显示轮廓铃铛，过期行情显示警告。主界面统计全部银行，速览和任务栏统计当前银行。
- 任务栏：Windows 10 主屏标准水平任务栏支持原生嵌入，悬停可查看双价和未读数量。
- 关闭主窗口会继续在托盘监控，从托盘菜单退出后才停止。
- 默认数据目录为 `%APPDATA%/com.aurum.desktop/`，升级继续使用已有数据与偏好。

桌面视觉效果由用户人工验收，清单见 `docs/verification-1.0.md`。

[在线版](https://woniu101.github.io/aurum/) · [源码与问题反馈](https://github.com/woniu101/aurum)
