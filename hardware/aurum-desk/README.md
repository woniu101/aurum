# Aurum Desk · C1.4 兼容板与 C1.9 外壳

**仓库文件范围**　正式工程在 [C1.4](electronics/assembly-c14/README.md)，背出、侧出各有独立工程和主板 STEP。当前整机请打开 [C1.9 的 Fusion 原件](enclosure/c19/README.md)。[C1.7](enclosure/c17/README.md) 除了作为铜嵌件备选，还提供 C1.8 和 C1.9 建模脚本的输入。需要整机 STEP 时，从对应的 Fusion 原件导出。旧版派生装配、局部剖面工程、整机 STEP、台架录像及签名固件仅保留在开发机。首样目录保留下单时的记录，复核时以 [SHA256 清单](sample-c19/SHA256.txt) 为准。

**嘉立创首样**　[背出复核、客服询问与单台采购单](docs/c19-rear-order-check.md) · [C1.4 Gerber、C1.9 送印件与下单参数](sample-c19/README.md) · [实物测量单](sample-c19/measure.html)。2026-12-21 用户确认已交嘉立创制作 PCB 及打印件，物料已下单。到货后核 J4、J1 实插及[两版 USB 插入浪涌](electronics/assembly-c14/power-check.md)。[P9 休眠局刷、实时和日常模式](firmware/P9.md)已在 SuperMini 验证。

**当前外壳 C1.9**　[键帽导向槽、拨叉、RT1 双引线和分件打印包](enclosure/c19/README.md)。沿用 C1.4 主板，背出和侧出完成装配路径抽检，待实物试装。

**备选 C1.8**　[M2 侧插螺母、Fusion 整机、试装件与五件打印包](enclosure/c18/README.md)。[BOM](electronics/Aurum-A1-BOM.html) 默认 C1.9 免胶合壳，C1.7 铜嵌件整套备选。沿用 C1.4 兼容板，尚未试印。

**首样审查**　[C1.4 与 C1.7 结论、ChatX 对照和实测清单](docs/c14-c17-final-review.md)。原板 DRC、试印包网格和名义装配路径已复核。旧文的 AP5056 底片状态已被两版共用的接地设计取代。

**P9 首样基线**　[两端状态、签名升级和台架验收](firmware/P9.md) · [C1.4 兼容板与 C1.7 外壳打样前清单](docs/p9-first-sample.md)。当前实测对象为 SuperMini 和佳显转接板。自制板电量、充电和装壳仍需独立验证。

**P8 台架固件**　[Windows 和 Android 直连桌摆](firmware/P8.md)。热点首次授权，同一局域网发现设备、同步参数并校验重启结果。

**P7 台架固件**　[配网页与双分区签名升级](firmware/P7.md)。已完成 P6 保留配置迁移、双向 OTA 和启动失败回滚。首次迁移需 USB，之后可用签名应用包。

**P6 台架固件**　[手机引导、网络恢复和供电策略](firmware/P6.md)。SuperMini 可手动选择常在线或定时深睡。C1 自动切换需 GPIO3 外电检测，整机功耗仍待实测。

**P5 台架固件**　[手机配网、行情设置与四种显示模式](firmware/P5.md)。长按双键 4 秒进入本机设置页，保留 P4 的 Wi-Fi 和手动选页。

**P4 联网桌摆**　[USB 持久配网、按键和四种显示模式](firmware/P4.md)。沿用 P1 屏幕接线，模式和刷新键分别接 GPIO0、GPIO1 对地。

**P3 联网台架**　[SuperMini 配网、SNTP 与中信银行积存金](firmware/P3.md)。已验证真实接口和过期标识，台架结果不覆盖自制板供电和天线。

**P2 刷新测试**　[单组局刷、快刷和清残影验收](firmware/P2.md)，2026-12-19 已完成 P1 和 P2 首轮台架测试，四次局刷均正确换字，长期残影待测。

**到货点屏**　[SuperMini 接 DESPI-C02，八线表、固件与首刷验收](firmware/BENCH.md)。只接 USB，先烧录再断电接屏。

**当前外壳 C1.7**　[背出与侧出 Fusion、打印分件、装配顺序和薄壁检查](enclosure/c17/README.md)。沿用 C1.4 兼容板，各自配套前后壳，待试印。

**当前兼容板 C1.4**　[极性与实物核对](electronics/assembly-c14/fit-notes.md) · [优信试装、按键、USB、Fusion 与分件 STEP](electronics/assembly-c14/README.md) · [双面位号](electronics/assembly-c14/index.html) · [交互 BOM](electronics/Aurum-A1-BOM.html)。仅试购优信二代下接，J1 保留共用焊盘。JP1 断开，J4 焊环待厂审。

**历史兼容板 C1.3**　[工程、四套 Fusion 与装配核对](electronics/assembly-c13/README.md) · [位号](electronics/assembly-c13/index.html) · [采购 BOM](electronics/Aurum-A1-BOM.html)。J1 首韩或优信二代二选一，待试插。JP1 默认断开。

**外壳基准 C1.2**　[平背与双挂钩对比](enclosure/c12/index.html) · [选型及装配检查](enclosure/c12/README.md)。主选优信 16P 立插鱼叉脚 10 mm。[主板试排](electronics/Desk-C1.2.html)已按图建立 J4，长圆焊盘待厂审。另存[侧出双层专板](electronics/Desk-C1.2-Side.html)，[兼容板 3D 装配与干涉评审](electronics/assembly-c12/README.md) · [优信背出第三轮双层布线](electronics/routed-c12-r3/README.md)已回读，侧出专板未布线。

**主板 C1.1**　[排线展开检查与两套外壳](enclosure/c11/index.html) · [验证记录](enclosure/c11/README.md) · [双面布局](electronics/Desk-C1.1.html) · [嘉立创专业版](electronics/Desk-C1.1-ETA/Desk-C1.1-ETA.eprj3)。J1 斜放，名义回折路径通过。来料偏差、插深和允许弯曲半径待实测。未布线、未打样。

**上版 C1**　[方案与装配配置](docs/c1-plan.md) · [背出、侧出与电池仓](enclosure/c1/index.html) · [双面 PCB](electronics/Desk-C1.html) · [嘉立创专业版](electronics/Desk-C1-ETA/Desk-C1-ETA.eprj3)。一块板选焊一个座。充电默认禁用，主板未布线，壳体未放行送印。

**[佳显 GDEY0213B74 核对](docs/c1-display.md)**　24P 针序及屏驱动网络已回读，C4 更新为 25 V。C1 的起弯直段不足，已在 C1.1 调整。

**历史外观复选**　[C1、C2、C3 对比](enclosure/studio/index.html) · [早期评审](enclosure/studio/README.md)。A1 板与新壳不能直接配套。

**原 A1 接口试装**　[旧版结构记录](enclosure/fit/README.md) · [Fusion](enclosure/fit/A1-fit.f3d)

**A1 首版布局**　[双面图及实尺打印](electronics/Desk-Layout.html) · [封装、EDA 工程和装配核验](electronics/layout-review.md)。两版已试排，未布线、未打样。

**A1 试样输入**　[六页原理图与检查结果](electronics/README.md) · [交互采购清单](electronics/Aurum-A1-BOM.html) · [引脚及屏驱动](electronics/a1-design.md) · [天线布局对照](enclosure/README.md)。先试板载天线加 602535，保留短包及外接天线选项。充电默认禁止。

让金价，安静地留在桌面上。

面向个人和小范围创客。外观方向已定，[固件双方案与离线预览](firmware/README.md)已通过编译与点阵比对。专用电路、结构和上板验证待完成。图中报价均为示意。

![A 圆角支架、B 独立底座、C 一体楔形](docs/concepts.png)

选用 **C 的楔形结构，配 A 的哑光深灰黑**。委托嘉立创单色打印，优先可拆装。概念图用于比较外观，未按工程比例建模。

[下载 A4 原寸试读稿](docs/Aurum-Desk-Scale.pdf) · [预览](docs/Aurum-Desk-Scale.png)

[Rev.A 开发实施计划](docs/rev-a-plan.md) · 本机工具检查、首轮样屏、功耗预算与打样条件

[首轮采购选型](docs/rev-a-sourcing.md) · C3 开发板、屏幕候选与询价清单

2026-12-16 · [A0 电源与电池](electronics/power-rev-a.md) · [Fusion 堆叠及尺寸检查](enclosure/README.md)。本轮采用 68 × 40 × 26.5 mm、后仰 12° 试排，以下保留原始目标。天线净空和样机装配尚未通过验证。

## 初始约束

最新电池决定见[样板电源与定板清单](electronics/power-rev-a.md)。采用两线保护包和独立薄型 NTC。600 mAh 为商家标称候选容量。

| 项目 | 目标 |
| --- | --- |
| 机身 | 正面 68 × 40 mm，底深约 24 mm，后仰 12°～15°，随堆叠验证调整 |
| 结构 | 前框与楔形后壳两件，凹刻 A 标志，约 4 颗 M2 自攻螺丝，避免喷漆、铜螺母和专用工具 |
| 电子 | ESP32-C3-MINI-1-N4X、2.13 英寸 250 × 122 黑白局刷屏、USB-C、约 500 mAh 带保护电池 |
| 交互 | 顶部切换与刷新、背部配网，第一版无喇叭，可预留压电蜂鸣器 |
| 成本 | 目标单台百元以内，估算 70～120 元，待核算整机成本，另计运费及试错 |

## 首轮验证

1. 打印 PDF 选 100%，核对 50 mm 校准线，在 50～70 cm 读距比较价格与时间。先核对实际屏幕料号、有效区偏移、排线和弯折余量。
2. 先用开发板与带驱动样屏。USB 默认试 2 秒取价，电池默认试 5 分钟，可选持续联网。取价与刷屏解耦，测残影、网络失败重试和整机能耗。续航两周仅为节能模式目标。
3. 先做简洁、极简、双价、走势。使用北京时间与来源时间戳，断网保留旧报价并标明。默认尝试本机直连，允许配置 [自建接口](../../docs/self-hosting.md)，避免默认占用网页额度。Wi-Fi 独立工作，BLE 配网与 Android 联动留待验证。
4. 核对屏幕柔性定位、电池固定和拆换空间、天线净空、充电温升及 USB-C 开口。优先双层板和常用器件。确认后才下单。

## 工程目录

[电子设计](electronics/README.md) · [外壳](enclosure/README.md) · [固件](firmware/README.md) · [开发路线](../../docs/roadmap.md)
