# 开发交接 · 2026-12-15

当前 main 开发版本 1.0.1。正式下载以 [GitHub Releases](https://github.com/woniu101/aurum/releases/latest) 为准，本轮交接不发布新版本。

| 目录 | 已完成 | 待确认 |
| --- | --- | --- |
| src、src-tauri | Windows 行情、五种悬浮模式、独立任务栏、自绘提醒、窗口记忆、关闭行为及更新 | 安装与便携版分别做真实跨版本升级验证 |
| src、service | 网页、行情网关、浏览器存储、前台提醒 | 自建服务可选，保留现有 Pages 部署 |
| android | Compose、悬浮窗、桌面小组件、通知与锁屏、快捷设置、备份及更新 | vivo 真机复测，正式签名升级验证 |
| promo | Remotion 宣传片源码 | 已发布视频与开发功能分开维护 |
| hardware/aurum-desk | 已选外观方向和原寸试读稿 | 未选定最终物料，未画板、建模或打样 |

## 最近验证

Pixel 模拟器上方形单价小组件已显示分时图，监控开启后返回桌面，无点击也能更新。贴合模式水平范围按实际空间计算，模拟器最大 +20 dp，真机以界面为准。用户的 vivo X200 Pro 未检测到标准实时活动接口，保留应用悬浮胶囊，不接厂商私有岛。真机重点检查通知图标遮挡、卖出走势与省电策略。详见 [Android](../android/README.md)。

## 新电脑第一项任务

打开仓库根目录，先读 AGENTS.md 和 [硬件方案](../hardware/aurum-desk/README.md)。检查嘉立创 EDA 专业版、Autodesk Fusion、ESP-IDF 与串口环境。先做样屏验证与结构占位，见 [路线图](roadmap.md)。仅开发硬件无需迁移正式签名。
