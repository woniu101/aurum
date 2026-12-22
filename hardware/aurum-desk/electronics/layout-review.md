# Aurum Desk A1 · 双面布局评审

2026-12-16　[交互预览及 1∶1 打印](Desk-Layout.html) · [ETA 工程](Desk-Layout-ETA/Desk-Layout-ETA.eprj3) · [FP 工程](Desk-Layout-FP/Desk-Layout-FP.eprj3) · [库存](a1-inventory.md) · [BOM](Aurum-A1-BOM.html)

**未布线，禁止投板。** 两个独立的嘉立创 EDA 专业版文件夹工程均有六页原理图和一张 PCB，复制时保留整个目录。封装为项目内试排库，不能自动替换成同名商城器件。两版共用板形与主要焊盘，先试 ETA 的前提是核实手头的 1 MHz 版本。FP 版不装 C26，C22、R19、R20、R22 等按各自 BOM 选择。充电焊桥 JP1 默认断开。当前没有布线、覆铜、正式丝印、制造用钢网、板级电源或射频实测。

[按键和 FPC 核对、试装顺序及试片](../enclosure/fit/README.md)

## 装配与坐标

| 视图 | 范围 |
|---|---|
| [屏幕侧](../enclosure/fit/A1-fit-cable.png) | 正看屏幕，左进排线，右出 USB-C。J1 与屏幕升压集中在左，U4 在下中，U2、U5 在右。预留 U1 供电电容从另一面就近连接 |
| [电池侧](../enclosure/fit/A1-fit-controls.png) | 翻面后左右对调。U1 在天线缺口，J2 朝向电池出线，SW1、SW2、SW4 在顶边，SW3 在后侧。TP1～TP14 用于装壳前测试 |
| [ETA 摆位表](Desk-Layout-ETA/placement-review.csv) · [FP 摆位表](Desk-Layout-FP/placement-review.csv) | 以 Fusion 机身正面中心线为 X=0，桌面为 Z=0。板外接框 X −27～31，Z 4～35，尺寸 58 × 31 × 1.6 mm。F / B 分别对应 Top / Bottom，角度按各面正视逆时针。仅供评审，不可导入贴片机 |

板材右上避开 X≥16 且 Z≥31 的天线区域，右下避开 X≥26 且 Z≤6.7 的螺丝区域。层 9、10 供检查位号和器件框，已保留器件属性。印刷 1∶1 样纸时用实际大小，核对 50 mm 校准线。两面图都从相应元件面观察，不能当作转印底片。

## 库存优先，先比对这几件实物

| 位号 | 试排依据 | 冻结焊盘前的动作 |
|---|---|---|
| J3 | ChatX 中 CF003，16 个信号与电源焊盘、4 个屏蔽脚长槽，外壳暂按地处理 | 只取双排固定脚那批，量两侧槽中心距 8.64、前后排距 4.18、定位柱和座口伸出量。原 C165948 库件合并部分焊盘且有定位孔，不能直接替换 |
| J2 | HCZZ0001-2，1.25 mm 卧贴 2P | 核对固定脚间距 6.0、插头方向、线序及 1 脚正极。旧候选 C189700 的引脚与定位不同 |
| SW1、SW2 | TS24CA 四焊盘试排 | 信号端 3、4 中心距 3.35，1、2 常通并接地，核对实物定位柱 |
| SW4 | 七脚贴片，三个电气脚、四个固定脚 | 按 V2.2 的 C2681568 七脚贴片和两定位孔复核，不能按 TH 库名判型。断电测公共端、关机接地与开机接 SYS 的方向，量壳脚和拨杆偏心 |
| U2 | AP5056，参考 [C81910](https://www.lcsc.com/product-detail/C81910.html) 的 SO8-EP，底焊盘 2.29 × 2.29 mm | EP 暂无网络。核原厂规格、尺寸、散热和电气连接后再修订符号与网络，未放行充电 |
| R、C、F1、L2 | 全部贴片电阻及 C3 以外的电容用 0603。飞跨 C3 用 1206，库存自恢复 F1 用 0805，L2 用 0420 | R2 核脉冲，屏端核有效容量，L2 核饱和电流与焊盘，禁止用普通 0603 小电感抵扣 |
| J1 | [C6364666](https://www.lcsc.com/product-detail/C6364666.html) · 24P 0.5 mm HYH2.0 | 核屏排线 1 脚、触点、补强厚度和翻盖行程。25、26 为机械焊盘。手头 10P、14P 不适用 |
| U1 | [乐鑫 C3-MINI-1 v2.3 图 3-1、11-1](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf#page=38)，53 个逻辑脚、61 个物理焊盘 | 49 脚为九块地焊盘。当前用矩形近似，量产前核左上倒角、热孔、钢网和回流工艺。模组底焊盘无法只靠普通烙铁可靠完成 |
| SW3、RT1 | 3 × 4 贴片按键候选、外贴探头双线焊盘 | 先锁定供应商图纸。RT1 焊线落点与电芯温度探头分开，需验证走线和固定，不可挤压软包 |

其他封装及方向见摆位表。Q1、Q4、U5、L1 分别参考 [C7603347](https://www.lcsc.com/product-detail/C7603347.html)、[C232839](https://www.lcsc.com/product-detail/C232839.html)、[C7519](https://www.lcsc.com/product-detail/C7519.html)、[C86617](https://www.lcsc.com/product-detail/C86617.html)。二极管 1 脚按 K，2 脚按 A，D5 双向。通用焊盘、商城尺寸和 ChatX 记录都不能代替实物核对。

## 数字检查与样机边界

| 嘉立创 EDA 专业版 4.1.128 | ETA | FP |
|---|---:|---:|
| 器件与测试点 | 99 | 98 |
| 逻辑脚 / PCB 焊盘 | 300 / 320 | 298 / 318 |
| 网络 | 55 | 55 |
| 原理图 DRC 返回项 | 0 | 0 |
| PCB DRC 未连接项 | 293 | 291 |

检查覆盖原理图逐脚、每个器件的焊盘网络、面别、角度、位置、原生焊盘中心和网络集合。坐标转回毫米后最大差值约 0.001 mm。ETA 钻孔输出含八个非金属化定位孔和四个金属化长槽。默认 PCB 检查只报 Connection Error，尚未建立制造商规则，原理图电气类型仍是 Undefined，不能凭零报错判定电路安全。几何预检比较同面器件与对面通槽，按候选矩形之间 0.30 mm、焊盘至板边 0.25 mm 筛选，不含焊接工具与线缆操作空间。

[试排 F3D](../enclosure/fit/A1-fit.f3d) · [STEP](../enclosure/fit/A1-fit.step) · [Fusion 脚本](../enclosure/fit/fit.py)

Fusion 对 ETA 版 602535 和板载天线方案使用简化器件包络。F3D、STEP 重导入分别为 107 和 103 个实心体，交叠 0。STEP 省略四个隐藏检查体。已查 12 个装入位置和三个操控姿态，未验证连续扫掠和实际应力。FP 仅做 PCB 检查。

- J1 与玻璃最小距离 2.56 mm，探头焊线包络到电池 0.8 mm。需按实物补充出线及电池厚度余量。
- 原 USB 端面内缩约 1.775 mm。试排壳体改为 14.5 × 9.0 mm 插头避让口，假定插头外壳与座口间隔 0.225 mm。配网采用 Ø1.9 导向孔，取消长推杆。均须试插试按。
- 天线标记至玻璃 5.637 mm、至电池 6.397 mm。[乐鑫建议](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html)为四周至少 15 mm，当前不足。须比较裸板和合壳的联网、功耗与重试，保留外接天线备选。

## 复查及后续布线

在 electronics 目录运行 `python make-layout.py build/new-layout` 可向新目录生成两版及交互图，避免覆盖手改工程。`python check-layout.py` 在临时副本调用本机 EDA。`python check-a1.py` 校验 BOM。Fusion 脚本读取 ETA 版 envelopes.csv，在独立文档生成试排模型。原 A1 评审目录保留供对照。

下一轮先按库存实物修正封装和极性，再确定天线禁布、地参考及 PCB 叠层。优先收紧 U4 输入回路和显示升压回路，复核 J3 → U5 → U1 的 USB 通道、温检和 ADC 隔离。完成布线、地平面、丝印、正式规则和实物检查前不输出生产文件。
