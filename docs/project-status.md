# 开发交接 · 2026-12-21

当前 main 开发版本 1.0.1。正式下载以 [GitHub Releases](https://github.com/woniu101/aurum/releases/latest) 为准，本轮交接不发布新版本。

### 2026-12-21 · 全端联调

- Web 网关、Windows 和 Android 直连校验商品编号。各端保留行情来源时间，旧缓存待核验，同一时间的冲突报价不得覆盖。历史走势统一为银行参考金价，保留所选买卖方向。Web 服务异常返回 HTML 时按 HTTP 状态处理。
- Windows 和 Android 可向 [Aurum Desk P9](../hardware/aurum-desk/firmware/P9.md) 投送关注银行与方向、回读屏显和保护状态。Web 继续使用独立行情服务。SuperMini 已升级至 `b16095f9`，Windows 后端完成投送、冲突拒绝和还原。C1.4 空板首刷包 `d6acbb3e` 已校验，待实板。Windows 界面与 Android 本轮实机联调待验。未发布。

| 目录 | 已完成 | 待确认 |
| --- | --- | --- |
| src、src-tauri | Windows 行情、五种悬浮模式、独立任务栏、自绘提醒、窗口记忆、关闭行为及更新 | 安装与便携版分别做真实跨版本升级验证 |
| src、service | 网页、行情网关、浏览器存储、前台提醒 | 自建服务可选，保留现有 Pages 部署 |
| android | Compose、悬浮窗、桌面小组件、通知与锁屏、快捷设置、备份及更新 | vivo 真机复测，正式签名升级验证 |
| promo | Remotion 宣传片源码 | 已发布视频与开发功能分开维护 |
| hardware/aurum-desk | [P1 首刷](../hardware/aurum-desk/firmware/BENCH.md)和 [P2 局刷、快刷及残影对照](../hardware/aurum-desk/firmware/P2.md)已在 SuperMini 和佳显转接板上完成首轮实测，局刷耗时 597–613 ms，快刷可见整屏反相。[P3 联网台架](../hardware/aurum-desk/firmware/P3.md)已通过 Wi-Fi、SNTP、真实报价过期标识和重复取价复测，GPIO2 冲突警告已消除。[P4 台架](../hardware/aurum-desk/firmware/P4.md)已完成 Wi-Fi 和模式复位恢复、实体短按、四页实拍及 120 分钟走势。[P5 台架](../hardware/aurum-desk/firmware/P5.md)完成单色品牌界面与四页实拍，实机长按开启临时热点，手机保存总览和 5 秒间隔，重启恢复参数及原 Wi-Fi。[P6 台架](../hardware/aurum-desk/firmware/P6.md)已验证扫描、手机第二码进入、错误密码退出后恢复原 Wi-Fi、主动断线重连、20 秒深睡与定时唤醒。系统自动弹窗、空白设备首次配网、实板电源切换和功耗待核，短时连续变价已于 P9 测试，长期残影待验。[P7 签名 OTA](../hardware/aurum-desk/firmware/P7.md) 已完成双向换槽、坏签名拒绝和首次启动被复位后自动回滚。保留原 Wi-Fi 与参数，网页分为显示、网络和升级三页。手机上传签名包仍待单独验证。[P8 局域网管理](../hardware/aurum-desk/firmware/P8.md)完成签名 OTA，Windows Rust 后端与 API 37 模拟器已对真实桌摆交叉读写，恢复总览。Windows GUI 和 Android 真机广播待验，手机热点取码已在后续联调使用。[P9 状态与升级](../hardware/aurum-desk/firmware/P9.md)已在 SuperMini 验证坏签名拒绝、Windows 后端和 Android 模拟器双向换槽、离线恢复。电量待自制板验证。2026-12-21 [P9 实时与日常模式](../hardware/aurum-desk/firmware/P9.md) 在 SuperMini 实测 15 分钟，448 次取价、269 次变价、230 次局刷、46 次全刷，已测四页切换和快速连按。恢复总览、5 秒取价后，保护约 180 秒，唤醒局刷 761 毫秒。长期寿命和自制板待验。C1.4 PCB 和 C1.9 打印件已交嘉立创制作，物料已下单。[首样准备](../hardware/aurum-desk/docs/p9-first-sample.md)。[C1.9 外壳](../hardware/aurum-desk/enclosure/c19/README.md)更新导向键帽、拨叉与 RT1 双线走向。沿用 [C1.8](../hardware/aurum-desk/enclosure/c18/README.md) 侧插 M2 六角螺母和后壳挡舌，保留 [C1.7 铜嵌件版](../hardware/aurum-desk/enclosure/c17/README.md)。两种出口均完成标称装配路径抽检，防转、柱强度和整机公差待试印。[C1.4 优信单座试装、按键及侧出装配](../hardware/aurum-desk/electronics/assembly-c14/README.md)两种 USB 装配已重跑 DRC 和 Fusion 静态姿态，保留 J4 焊环，优信排线与实物待验。前版 [C1.3 双座共焊盘与四套 Fusion](../hardware/aurum-desk/electronics/assembly-c13/README.md)已通过两种 USB 装配 DRC，温检与无探头选焊已区分，JP1 断开，排线横偏、插深与温升待测。 [C1.2 平背与上钩](../hardware/aurum-desk/enclosure/c12/README.md)完成三套装配评审，主选优信 16P 立插鱼叉脚 10 mm，[J4 试排](../hardware/aurum-desk/electronics/Desk-C1.2.html)已回读 357 个焊盘，长圆焊盘窄边不足，等待厂审。另存[侧出专板](../hardware/aurum-desk/electronics/Desk-C1.2-Side.html)，去除 J4 孔，302 项未连接。[C1.1 斜放 J1](../hardware/aurum-desk/electronics/Desk-C1.1.html) 已回读 357 个焊盘。[两套 Fusion 装配](../hardware/aurum-desk/enclosure/c11/README.md)名义起弯直段 1.25 mm，板屏装入、合盖和按键姿态已检查。[固件 28 帧](../hardware/aurum-desk/firmware/README.md)已比对 | C4、C21 统一 25 V，[10 kΩ 温检](../hardware/aurum-desk/electronics/assembly-c12/procurement.md)已同步至两套[兼容板 3D 装配与干涉评审](../hardware/aurum-desk/electronics/assembly-c12/README.md) · [优信背出第三轮布线](../hardware/aurum-desk/electronics/routed-c12-r3/README.md)共 924 段、124 个过孔，重建铺铜后 DRC 通过，旧版仅供参考，JP1 断开。到货用[排线检查页](../hardware/aurum-desk/enclosure/c11/index.html)核插深、针排偏差及折弯。再核显示、供电、温检、USB、天线和紧固。待到货试装及上电验证 |

## 最近验证

Pixel 模拟器上方形单价小组件已显示分时图，监控开启后返回桌面，无点击也能更新。贴合模式水平范围按实际空间计算，模拟器最大 +20 dp，真机以界面为准。用户的 vivo X200 Pro 未检测到标准实时活动接口，保留应用悬浮胶囊，不接厂商私有岛。真机重点检查通知图标遮挡、卖出走势与省电策略。详见 [Android](../android/README.md)。

## 新电脑第一项任务

打开仓库根目录，先读 AGENTS.md 和 [硬件方案](../hardware/aurum-desk/README.md)。首样已下单，到货后按[首样检查单](../hardware/aurum-desk/docs/p9-first-sample.md)核对实物。检查嘉立创 EDA 专业版、Autodesk Fusion、ESP-IDF 与串口环境。仅查看硬件无需迁移正式签名。为已有设备构建升级包前，请先阅读[密钥迁移说明](signing-migration.md)。
