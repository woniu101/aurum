# C1.4 兼容板 · 装配方向与来料核对

[双面焊盘图](index.html) · [逐件投影](model-audit.csv) · [当前 C1.7 整机](../../enclosure/c17/README.md)

**未打样。** 此次按原厂规格书、优信图纸与立创输出的 STEP 对照。两面均从器件面看，按键边朝上。翻板时左右翻转。图上“显示或隐藏焊盘方向”可切换到焊盘，悬停可看针号和网络。实物须先断电试放，尤其是库存开关、USB、FPC 和电池线。

## 屏幕侧 · J1 在左

|位号|焊接方向与复核结果|
|---|---|
|Q1|[Si1308EDL](https://www.vishay.com/docs/63399/si1308edl.pdf) 左上 G、左下 S、右 D。移除附加 90°，三个脚的接触面逐一包含在铜盘内。1 字移至左上脚上方。|
|Q2、Q3|[AO3401A](https://www.aosmd.com/sites/default/files/res/datasheets/AO3401A.pdf) 右下 G，右上 S，左 D。Q2 的 S 接 SYS，D 接 BAT。Q3 的 S 接 BAT，D 接 DIV_IN。|
|Q4|[2N7002DW](https://www.onsemi.com/download/data-sheet/pdf/2n7002dw-d.pdf) 左下 1，底排从左到右 S2、G2、D1，上排从左到右 D2、G1、S1。与 Q3 的一脚标记已分开。|
|Q5|按 [J3Y/S8050 的 B-E-C 版本](https://semiware.com/uploads/datasheet/S8050.pdf) 右下 B，右上 E，左 C。库存厂牌未确认，先对料带标签和引脚，不能只凭顶标判定。|
|D1、D2、D3、D4|[MBR0530](https://www.onsemi.com/pdf/datasheet/mbr0530t1-d.pdf) 和 [SS14](https://www.vishay.com/docs/88746/ss12.pdf) 色带对 K，依次左、下、上、左。网名依次 PUMP、GND、PREVGH、SYS。四个模型条纹已翻正。|
|D5、LED1|[PESD5V0S1BA](https://atta.szlcsc.com/upload/public/pdf/source/20250612/DE0053D08787BC7CF801855DB5D5FCAD.pdf) 为双向 TVS。LED1 左 K 接 CHRG，右 A 接 LED_A。库存 LED 用万用表二极管挡确认，勿按通用模型的颜色猜极性。|
|U2|[芯朋微 AP5056 V2.9，第 1、8 页](https://datasheet.lcsc.com/datasheet/pdf/cde795aa62d24d6cb648b850f5580f8c.pdf#page=8) 左下 1 TEMP，底排依次 TEMP、PROG、GND、VCC，上排从左至右 CE、CHRG、STDBY、BAT。见下方底盘说明。|
|U3|[TLV7041DBVR](https://www.ti.com/lit/ds/symlink/tlv7041.pdf) 左下 1 OUT，2 GND、3 IN+、4 IN−、5 V+。S/L 后缀引脚不同。|
|U4|[ETA3409S2F](https://dfsimg3.hqewimg.com/group1/M00/20/78/wKhk7WIF4OyAWspVAAW2gC8yqho777.pdf) 右上 1 EN，2 GND、3 SW、4 IN、5 FB。|
|U5|[USBLC6-2SC6](https://www.st.com/resource/en/datasheet/usblc6-2.pdf) 右下 1，1/6 接 D−，3/4 接 D+，2 接 GND，5 接 VBUS。|
|J1|1 脚在斜排上端，24 在下。按[佳显 GDEY0213B74](https://www.good-display.cn/product/382.html) 的 24 脚核网。优信二代下接，金手指朝 PCB，先核 1 脚与排线标记再合锁。|
|J3|侧出，开口向右，A1 在信号排下端。装 R38、R39，空 J4、R40、R41。|

## 电池侧 · 天线在左上

|位号|焊接方向与复核结果|
|---|---|
|U1|[ESP32-C3-MINI-1](https://documentation.espressif.com/esp32-c3-mini-1_datasheet_en.pdf#page=10) 天线越过上沿，左侧第一列由上向下 1、2、3。以模组天线和焊盘图定位，屏蔽罩圆点不作为定位依据。26/27 对应 USB D−/D+。|
|J2|从电池侧看下方 1 为 BAT+，上方 2 为 GND。先量插头电压极性，线色及插头方向不足以判定。|
|J4|背出，口向观察者，A1 在上排左端，B12 在下排左端。装 R40、R41，空 J3、R38、R39。两种插座的 A6/B6 接各自 D+，A7/B7 接 D−。|
|SW1、SW2、SW3|侧按朝上，1、2 固定片接地，3 分别为 MODE、SYNC，4 接地。SW3 是向后的 BOOT 轻触，1 BOOT_N、2 GND。开关无正负极，注意触点组。|
|SW4|柄向上，端子朝下。电池侧从左至右为 3 SYS、2 BUCK_EN、1 GND。断电用通断挡核对中脚及两个挡位，外壳脚接地。|
|RT1、JP1|RT1 两根短软线无极性。JP1 在屏幕侧，保持断开。现版 MLCC、电阻、功率电感和自恢复保险丝无正负方向。|

## 尺寸与待验证项

后续[首样审查](../../docs/c14-c17-final-review.md)回读了 ChatX V2.2 的实际 U2。旧板 9 号盘及盘中四孔接地，直接复用孔位将与本板底层 SYS 冲突。两套正式工程均采用顶层 0.50 mm 短线接地，无盘内孔。

- U2 的 SOP8-PP 外露片 D1 为 3.202～3.402，E2 为 2.313～2.513 mm。取中值附近建立 **3.30 × 2.41 mm 试装铜盘**，替代原 2.29 方盘。新模型底片 3.30 × 2.40，中心偏差小于 0.001 mm。此为外露片几何匹配，尚无厂家推荐钢网或散热焊盘图。9 号盘和 3 脚共地，沿用 ChatX 方案。此接法未获得厂家明示，需验证底片焊接和温升。[C21 与 USB 浪涌](power-check.md)。**保持 JP1 断开，不作充电放行。**
- J1 改用 HW05200A-241R 近似模型，24 脚逐个投影匹配。Fusion 仍按优信 2.0 图纸的 16.05 mm 外廓、2.10 mm 试算插深与简化焊脚检查。入口与排线的名义最近距离仅 0.00739 mm。未计所有公差，先试插，不能硬压。
- SW1、SW2 采用带柱 TS24CA，SW4 采用 MSK12C02G15-B 近似模型。6 柱均落入相应孔，SW4 库模型信号脚约高出板面 0.05 mm。Fusion 另按 67089 第 8 页及 57291 第 2 页建模，单独保留柄和键帽运动。用实物核实贴平、回弹和拨到底。
- J4 按所给 H10 立插鱼叉脚图与 HC VS10.0 代用 STEP 对照。16 脚和四槽中心误差均小于 0.001 mm。模型脚 0.30 × 0.20，Ø0.50 孔内最小名义径向余量 0.06966 mm。优信图纸为 0.28 × 0.25，理想居中时约 0.062 mm。代用件的鱼叉外包络 1.55 × 0.30，1.60 × 0.50 圆端槽的端角有约 0.020 mm 负余量，Fusion 合计相交约 0.004 mm³。核对实物鱼叉圆角、自由宽度和压缩量。不要强插。**未改 USB 孔槽和焊环。**
- 两套 STEP 各 85 个器件。外接矩形交叠检查包含某些塑胶底面。独立检查 184 个有方向或功能区别的针位、18 处极性丝印、6 个定位柱和 4 颗 IC、Q4 的一脚象限。对位不能替代实物、充电、射频或 USB 功能测试。
