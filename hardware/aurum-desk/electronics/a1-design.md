# Aurum Desk A1 · 原理图输入与试购清单

2026-12-16 · [交互 BOM](Aurum-A1-BOM.html) · [电源约束](power-rev-a.md) · [Fusion 对照](../enclosure/README.md)

首样优先 A 版板载天线与两线 602535。选型基于成本、少一道天线装配以及现有空间。四种组合都没有达到已验证的无线性能，保留 B 版试样。先做低压台架，本文不构成可投板文件。固件当前为 RAM 基准，无实体屏引脚配置。

## 采购口径

[C 系列新壳](../enclosure/studio/README.md)改由嘉立创打印，CASE1 沿用每套 6 元预算占位。实付按报价替换，另核紧固件和运费。下表沿用已生成的 A1 板型，SW3 仍接 GPIO3，C1 的 USB 凸板、开关移位和 BOOT 候选改线尚未回写。

| 方案 | 单台耗用 | 1 台整批 | 1 台扣库后 | 5 台整批 | 5 台扣库后 |
|---|---:|---:|---:|---:|---:|
| A / 602535 | 86.71 | 102.71 | 68.30 | 433.55 | 365.64 |
| A / 602530 | 85.71 | 101.71 | 67.30 | 428.55 | 360.64 |
| B / 602535 | 91.56 | 107.56 | 73.15 | 457.80 | 389.89 |
| B / 602530 | 90.56 | 106.56 | 72.15 | 452.80 | 384.89 |
| ETA A / 602535 | 86.72 | 102.72 | 68.24 | 433.60 | 365.62 |
| ETA A / 602530 | 85.72 | 101.72 | 67.24 | 428.60 | 360.62 |
| ETA B / 602535 | 91.57 | 107.57 | 73.09 | 457.85 | 389.87 |
| ETA B / 602530 | 90.57 | 106.57 | 72.09 | 452.85 | 384.87 |

前四行按 FP6381A 评审图核价，后四行是独立 ETA 试验版。[ChatX 复用与供电方案对比](a1-power-comparison.md)列出 ETA3409S2F 试验所需改动。淘宝直达项单列整包参考价，默认预算仍按净用量，库存按首台保守预留。相同规格按方案合并抵扣，见[库存核对](a1-inventory.md)。

人民币，按 BOM 默认值。单台耗用含 4 元 PCB 分摊与 6 元打印假设，打样按 20 元一批 5 片。其余器件按净用量，未计运费、最小包装余料、工装、代贴、焊接或返工。裸屏按[佳显选型时页面价](../docs/rev-a-sourcing.md) 30 元，历史价来自优信订单，部分按包数折算。估算列是预留金额，未取得供货商实时报价。已购裸屏两片按在途计入，库存为未盘点假设，特别是 Q2、Q3 需要两颗。用网页蓝色输入框覆盖库存与单价后导出采购 CSV。正式机不叠放 SuperMini 和 C02。

编号直接链接到立创目录。库存行的立创编号代表补采购候选，确认封装前不共用焊盘。N4X 和 1U-N4X 未核到对应立创编号，不能按 C2838502 / C2911374 旧型号自动替代。探头、定制天线和电池按规格询样。样板前先核成本较高的模组、印板、FPC 座与屏的实际报价。

## 屏幕驱动

按[佳显 GDEY0213B74 V1.0 第 7、8、29 页](https://evelta.com/content/datasheets/496-GDEY0213B74.pdf#page=29)抄核。位号沿用厂家参考图，跳过 C1、C8。J1 接 24P、0.5 mm、补强厚 0.30 ±0.03 mm 的 FPC。优先 [SHOU HAN HYH2.0](https://www.lcsc.com/product-detail/C6364666.html) 双面接触翻盖，核对厚度容差、1 脚、触点和锁扣实际空间。双面触点仍要检查左右针序。

| J1 脚 | 网络 | 要求 |
|---|---|---|
| 1、4、6、7、19 | NC、NC、TSCL、TSDA、VPP | 按图悬空，不引入外部温度总线 |
| 2、3 | GDR、RESE | Q1 栅与源，R1 1 MΩ、R2 2.2 Ω 分别到地 |
| 5、8 | VSH2、BS | C2 到地，BS 接地选 4 线 SPI |
| 9～14 | BUSY、RES#、D/C、CS#、SCLK、SDI | 对应下表，单向写 |
| 15、16、17 | VDDIO、VCI、VSS | 前两者接 EPD_3V3，C6 就近到地，17 接地 |
| 18、20、22、24 | VDD、VSH1、VSL、VCOM | 分别经 C7、C9、C10、C12 到地，勿把 18 接 3V3 |
| 21、23 | VGH、VGL | PREVGH 和 PREVGL，分别经 C5、C11 到地 |

L1 从 EPD_3V3 接 SW_EPD，C4 从 EPD_3V3 到地，Q1 漏接 SW_EPD。C3 跨 SW_EPD 和 PUMP。按阳极 → 阴极，D1 为 PREVGL → PUMP，D2 为 PUMP → GND，D3 为 SW_EPD → PREVGH。C3、C4 是 4.7 µF，其余图中八颗为 1 µF，参考耐压 25 V。仅低压 EPD_3V3 对地的 C4 改试 [0603 16 V](https://product.samsungsem.com/mlcc/CL10A475KO8NNN.do)，需确认电源过冲和有效容量。其余屏端电容候选耐压 50 V。R2 就近回地，GDR、RESE 与开关节点走线短，远离天线、采样和 USB。

[47 µH 顺络 L1](https://item.szlcsc.com/87794.html) 高度按 4.2 mm 预留，独立于 2.2 µH 主电源。Q1 与 D1～D3 分别核对 [SI1308EDL](https://www.lcsc.com/product-detail/C7603347.html) 和 [MBR0530](https://www.lcsc.com/product-detail/C232832.html)。先用 C02 确认实际屏版、全局刷新、部分刷新、BUSY 极性与睡眠，再比对新板升压波形及电流。不要只按屏幕尺寸换料。

**库存复用**　C2、C5、C6、C7、C9～12 和 C20 共用库存 [0603 1 µF 50 V X5R](https://product.samsungsem.com/mlcc/CL10A105KB8NNN.do)。C13～16 按 100 nF 50 V，需核库存介质。C17～19 按 [10 µF 25 V X5R](https://product.samsungsem.com/mlcc/CL10A106MA8NRN.do)。FP 预计抵扣 16 / 19 颗 0603 电容，C4、C21、C22 待购。ETA 版 C22 改用库存 10 µF，C26 用 22 pF，预计抵扣 18 / 20 颗，C4、C21 待购。C25 为 0603 预留位，不重复扣料。

**缩小封装的验证条件**　R2 选 [0603 2.2 Ω 1% 100 mW](https://www.lcsc.com/product-detail/C22939.html) 试装，按电阻两端实测波形求周期平均功率，并另核峰值、脉宽、重复率和温升。C3 保留 1206 50 V X7R。核实 C2、C5、C7、C9～12 工作电压及[直流偏压导致的容量变化](https://www.murata.com/en-us/support/faqs/capacitor/ceramiccapacitor/char/0005)，尤其是 C5、C11。对照 C02 测启动、正负压、纹波及全刷和局刷效果。功率或有效容量余量不足时分别恢复更大封装并复核。F1 沿用库存 0805 自恢复保险丝。

## U1 引脚表

按 [MINI-1 / MINI-1U V2.3 模组脚号](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf#page=11)。本表取代早期讨论中的 5/6/7 软件 SPI 排法。A、B 逻辑相同，分别校对官方封装。以实际原理图完成后再同步到固件。

| GPIO | 模组焊盘 | A1 信号 | 备注 |
|---|---:|---|---|
| 0、1、3 | 12、13、6 | SW1 切换、SW2 刷新、SW3 配网 | R13～15 上拉，按下接地，低电平唤醒，去抖后等释放 |
| 2 | 5 | J1.12 CS# | R10 上拉，绑带脚。屏端必须只作输入，核上电和复位电平 |
| 4 | 18 | ADC1_CH4 | R23 / R24 与 C16，电池采样 |
| 5 | 19 | BAT_SENSE_EN | 高使能，R21 下拉，睡眠低 |
| 6、7 | 20、21 | J1.13 SCLK、J1.14 MOSI | 原生 FSPI，调试保留 USB JTAG |
| 8、9 | 22、23 | 保留、BOOT | R11、R12 上拉，9 留拉低测试点，下载时保持 8 高 |
| 10 | 16 | J1.10 RES# | R16 上拉，固件初始化重新复位 |
| 18、19 | 26、27 | USB D−、D+ | R28、R29 各 22 Ω 靠 U1，C23、24 不装 |
| 20 | 30 | J1.9 BUSY / RXD0 | R32 隔离，禁用 UART0 控制台，外部 UART 驱动前拆 R32 |
| 21 | 31 | J1.11 D/C / TXD0 | R33 隔离，ROM 日志期间 CS# 必须保持高，异常则拆 R33 |

U1.3 接 3V3，U1.8 为 EN，用 R9 10 kΩ 上拉和 C20 1 µF 对地，留复位点。1、2、11、14、36～53 接地，其他标注 NC 脚不连。J3 两组 D± 合并，R25、26 各 5.1 kΩ 独立下拉 CC1、CC2。U5 和 D5 紧靠接口，USB 差分对完整参考地。[乐鑫电路指南](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)。保留 BOOT 与 EN 可触达位置。SuperMini 要按实板检查板载 LED 和引脚引出。用 USB 日志，首板先验证下载、重启、睡眠唤醒后无误写。

## 电源、温度与采样

1. VBUS 经 F1 至 IN5。D4 从 IN5 到 SYS。Q2 为 P 沟道，D 接保护包 BAT，S 接 SYS，体二极管方向 BAT → SYS，栅接 IN5，R17 对地下拉。按 [AN1149](https://www.microchip.com/content/dam/mchp/documents/OTH/ApplicationNotes/ApplicationNotes/01149c.pdf) 验证 USB 拔掉时的二极管漏电、栅极关断与接管。U2.4 接 IN5，U2.5 接 BAT，U2.3 接 GND，EP 按实物核对。R6 10 kΩ 从 PROG 到地，CHRG 用 R27 串 LED1 到 IN5，STDBY 留测试点。C21 接 IN5，C18 接 BAT。C21 初选 4.7 µF，与厂家图 10 µF 有差异，需一起验证 USB 插入浪涌、总等效输入容量和充电稳定性。外接限流电源测试，电脑端口不默认开放充电。
2. [AP5056 第 4、7 页](https://www.kediman.com/attaches/2022/07/957-88Ql81.pdf)的 TEMP 比例窗决定分压。选 [GDMF5502](https://goodesensor.com/wp-content/uploads/2024/09/MF55-Thin-Film-NTC-Thermistor.pdf) 20 kΩ，B25/85=3950 K，均 ±1%。相对早期 10 kΩ 候选，已找到具体薄膜料号，不能混用阻值。IN5 → R3 14 kΩ → TEMP → R4 470 Ω → RT1 → 地。R4 放在主板上，探头用两个独立焊点，电池 2P 只承载电源。核实实际探头厚度、绝缘、引线应力与热滞后。
3. TEMP 直接短地会关闭芯片自身测温。增加 [TLV7041](https://www.ti.com/lit/ds/symlink/tlv7041.pdf) 开漏比较器 U3，由 IN5 供电。正输入接 TEMP，负输入接 R5 33 kΩ 在上、R8 10 kΩ 在下的参考点。输出拉低 CE 禁充。CE 经 R18 100 kΩ 下拉，IN5 经 JP1 和 R7 10 kΩ 上拉 CE。JP1 默认断开。若 TEMP 低于约 0.233 × IN5，比较器独立禁止充电。探头短路理论约 0.0325 × IN5，开路约 IN5，后者由 AP5056 冷端门限停充。用电阻箱逐项测开短路、瞬态、恢复和探头脱落风险；探头脱离电芯仍可读到正常室温，需机械固定。
4. U4.4 接 SYS，U4.2 地，SW4 选 SYS 或地驱动 U4.1，R19 下拉。U4.3 经 L2 到 3V3，R22 453 kΩ 与 R20 100 kΩ 中点接 U4.5。C22、C15 输入，C19 输出，C25 按瞬态选装。R30、31 隔开 U1 和 EPD 两路电流，C13、17 靠 U1，C14 靠 U3。按 [FP6381A](https://datasheet.lcsc.com/lcsc/Fitipower-Integrated-Tech-FP6381AS5CTR_C148091.pdf) 验证实际电池电压下的掉压、纹波与射频峰值。
5. Q3 源接 BAT，栅经 R34 100 kΩ 回 BAT，Q4 一路受 GPIO5 控制下拉栅极。Q3 漏经 R23 300 kΩ、R24 150 kΩ 分压到 GPIO4，C16 对地，等至少 60 ms 后校准采样。Q4 未用半边栅源接地。电池 4.2 V 时采样点约 1.4 V。关机需查 ADC 反灌。

### 温窗预算和定板条件

运行 [校核脚本](check-a1.py)。以单 B 值模型和手册门限范围估算，冷端约 0.54～4.25°C，热端约 38.47～43.03°C。仅用于筛选，不包括芯片输入漏电、B 模型误差、探头热阻和时延。实际电池允许温区未获确认，不能据此开通充电。

- 先核实 KXW 具体电芯的最大充电电压与公差、充放电电流、温度范围、成品尺寸、插头极性。芯朋微普通版最高给出 4.263 V，若不满足电芯限制，改用经确认的更紧公差版本或更换充电方案。保护板不能代替正常终止。无硬件安全计时器，需评审持续插电故障。
- 探头、U2 版本、USB 座、按键、开关、J2、FPC、模组和天线先核封装图与可焊性。先买一套打样料，避免先买五套。按键、排线、NTC、USB 线与天线试装后再做双层布线、ERC、DRC 和板级 STEP 合装。
- 物料表是设计输入，未统计 PCB 铜箔、钢网、测试夹具及焊接耗材。未下单，未投板，尚无样机实测。
