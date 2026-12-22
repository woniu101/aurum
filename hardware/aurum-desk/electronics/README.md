# 电路设计

**当前 C1.4 兼容板**　[两套正式装配工程](assembly-c14/README.md) · [C21 与 U2 接地及浪涌验证](assembly-c14/power-check.md)

**历史 C1.2 兼容板**　[正式装配工程](assembly-c12/README.md) · [10 kΩ 温检与采购](assembly-c12/procurement.md)

**前期试排**　[优信 10 mm 主板试排](Desk-C1.2.html) · [装配表](Desk-C1.2-review/assembly.csv) · [优信采购](Desk-C1.2-review/usb-purchase.csv)。[嘉立创专业版工程](Desk-C1.2-ETA/Desk-C1.2-ETA.eprj3) · [J4 图纸与制造检查](../enclosure/c12/README.md)。优信 J4 长圆焊盘待厂审。另存[侧出专板](Desk-C1.2-Side-ETA/Desk-C1.2-Side-ETA.eprj3)和[侧出布局](Desk-C1.2-Side.html)，已去除 J4 孔及 R38～R41。[兼容板 3D 装配与干涉评审](assembly-c12/README.md) · [优信背出第三轮](routed-c12-r3/README.md)已通过重铺铜检查，保留[第一轮](routed-c12/README.md)，侧出专板未布线。

**基线 C1.1 ETA 试排**　[嘉立创专业版](Desk-C1.1-ETA/Desk-C1.1-ETA.eprj3) · [斜放 J1 双面图](Desk-C1.1.html) · [Fusion 和排线验证](../enclosure/c11/README.md)。未布线，JP1 断开。

**上版 C1 ETA 试排**　[原理图与 PCB](Desk-C1-ETA/Desk-C1-ETA.eprj3) · [双面图](Desk-C1.html) · [选装清单](Desk-C1-ETA/assembly.csv) · [电路调整与上板条件](../docs/c1-plan.md)。同板选焊一个 USB 座。未布线，JP1 断开。以下 A1 资料仅用于对照，原采购表不含 C1 新增器件。

[C1 屏幕核对](../docs/c1-display.md)　C1.2 兼容板的 C4 与 C21 已统一为 25 V。C4 用 25 V 的 C69335，J1 起弯距离不足，待重新试排。

## A1 双面布局试排 · 2026-12-16

[ChatX V2.2 复核、排线方向与试装](../enclosure/fit/README.md) · [合壳预览](../enclosure/fit/A1-fit-front.png)

[布局及实物核对](layout-review.md) · [双面交互图及实尺打印](Desk-Layout.html) · [嘉立创 ETA 工程](Desk-Layout-ETA/Desk-Layout-ETA.eprj3) · [嘉立创 FP 工程](Desk-Layout-FP/Desk-Layout-FP.eprj3) · [Fusion 联合试排](../enclosure/fit/A1-fit.f3d)

新布局工程独立于下方早期评审稿。已绑定 26 种候选封装，ETA / FP 分别 320 / 318 个物理焊盘。原理图 DRC 无返回项，PCB 分别有 293 / 291 项未连接。未布线，JP1 断开，不可投板。

## A1 原理图评审稿 · 历史输入

[可编辑工程](Aurum-Desk-A1/Aurum-Desk-A1.eprj3) · [六页 PDF](Aurum-Desk-A1-FP-review.pdf) · [逐脚网络表](Aurum-Desk-A1/pins.csv) · [设计输入](a1-design.md) · [交互 BOM](Aurum-A1-BOM.html) · [库存核对与补购](a1-inventory.md)

另有 [ETA3409 试验工程](Aurum-Desk-A1-ETA/Aurum-Desk-A1-ETA.eprj3) · [试验图 PDF](Aurum-Desk-A1-ETA-review.pdf) · [试验版网络表](Aurum-Desk-A1-ETA/pins.csv) · [电源对比](a1-power-comparison.md)。以 BOM 左上选择对应方案。两版分别核对，勿混用元件表。ETA 版已回读 99 个符号、300 脚和 55 个网络，DRC 剩 99 项缺封装。以下器件和检查数字按默认 FP 版说明。

用嘉立创 EDA 专业版打开文件夹内的 `.eprj3`，复制工程时保留同级 `sch/Desk` 和六个 `.esch2`。本次选择 A 版板载天线、两线 602535 和独立外贴 RT1。BT1、EP1 分别从 J2、J1 接入，不在板上重复放器件。TP1～TP14 是预留测试焊盘。C23～25 不装，JP1 默认断开。原理图同名网络跨页相连，绿色叉号为有意不接。

| 图页 | 重点复查 |
|---|---|
| 01 Core | [模组引脚](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf#page=11)、EN、BOOT、绑带电平，R30、R31 分别测主控与屏电流 |
| 02 USB | J3 双面 D±、CC 下拉、[U5 直通脚位](https://www.st.com/resource/en/datasheet/usblc6-2.pdf)、外壳固定脚与库存座实测 |
| 03 Charge | [U2 脚位](https://offer-product.oss-cn-beijing.aliyuncs.com/product/offer/attachment/4040532570/file/subPdf_132662_60846_20211102-170852491.pdf#page=2)、[U3 正负输入](https://www.ti.com/lit/ds/symlink/tlv7041.pdf#page=3)、RT1 贴合、CE 上电与温检故障响应 |
| 04 Power | J2 正负、Q2 源漏、SW4 公共脚、U4 降压及供电切换 |
| 05 Display | 裸屏型号、排线方向、J1 第 1 脚、Q1 及 D1～3 极性 |
| 06 Controls | 三键、[Q4 双管脚位](https://www.onsemi.com/pdf/datasheet/2n7002dw-d.pdf#page=1)、受控分压、测试点可达性 |

### 已做的数字检查

本机嘉立创 EDA 专业版 4.1.128 在独立副本中完成格式校验、打开、重开、原生网表回读及 PDF 导出。98 个符号中有 84 个 BOM 电气位号和 14 个测试点。298 脚中 276 脚接入 55 个网络，另 22 脚有意悬空。逐脚核对一致。单页格式校验的 `REF_UNVERIFIABLE` 为跨文件的原理图索引信息，已从工程读取全部六页。

**尚不能投板。** 当前 DRC 报 98 项 `MISSFOOTPRINT`。符号为嵌入式逻辑符号，电气类型统一为 Undefined，不能靠 DRC 识别驱动冲突。候选料号和封装只写在属性里。独立逻辑图 J3 只列电气脚，SW4 已包含外壳地，U2 的 EP 未分配，二极管暂用 1=K、2=A。绑定实物封装时逐脚映射，补齐机械脚与散热焊盘，重跑检查后才能进行布局。还没有电源仿真、样机实测或充电放行。电池规格、U2 版本与温检故障测试见[定板条件](a1-design.md#温窗预算和定板条件)。

### 在本目录复查

- `python check-a1.py` 校核默认金额、位号和温窗估算。
- `python check-a1-eda.py` 调用 PATH 中的 `lceda-pro`，在临时副本中检查格式、读取原生网表、对照 pins.csv 和关键线路，并显示 DRC 剩余项。检查仅允许当前已知的缺封装项。
- `python make-a1.py build/review-copy` 从 BOM 和 A1 逻辑定义重建独立初稿。目标应为新目录。ETA 版可用 `python make-a1.py --eta build/eta-copy`。脚本不读取人工修改，后续以编辑器保存的工程为准，变更后同步核对引脚表和评审 PDF。

[A0 电源、保护电池、引脚连接和台架验收](power-rev-a.md) · [配合的结构占位](../enclosure/README.md)

使用嘉立创 EDA 专业版。记录版本和物料编码，提交可编辑工程归档、原理图 PDF、BOM、贴片坐标、Gerber 及板级 STEP。验证关键器件已绑定 STEP 模型。制造资料按修订号存放。当前没有可生产文件。
