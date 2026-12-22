# Aurum Desk C1.4 · 优信试装与按键

## 3D 模型复核

[Q1 接触面对比](q1-contact.svg) · [两种装配逐件记录](model-audit.csv)

原工程的 Q1 库模型多转 90°，D1～D4 的模型条纹在阳极侧。请勿按旧 3D 视图判断焊接方向。以正面 J1 在左、USB 在右为准，Q1 左上 1 G、左下 2 S、右侧 3 D。D1～D4 的 1 脚为 K，依次朝左、下、上、左。依据 [Vishay SI1308EDL](https://www.vishay.com/docs/63399/si1308edl.pdf)、[onsemi MBR0530](https://www.onsemi.com/pdf/datasheet/mbr0530t1-d.pdf) 和 [SS14 色带定义](https://www.vishay.com/docs/88746/ss12.pdf)。

**已同步正式工程**　[装配方向、尺寸依据与风险](fit-notes.md) · [当前 C1.9 整机](../../enclosure/c19/README.md)。两套正式工程使用同一铜箔。下表 YX 是早期 C1.4 壳体的同步复核，首样装壳用 C1.9。

每套 85 个模型。投影检查取板面 0.04 mm 内及穿板部分，SW4 因端子和固定片高度差取 0.06 mm。J4 针脚另检孔槽，鱼叉端有约 0.020 mm 负余量，必须试插。USB 焊环未修改。U2 散热片居中，9 号盘与 3 脚同接 GND。C21 改用库存 10 µF 25 V。JP1 断开，[冷插电荷超筛查值，须验证](power-check.md)。

[交互 BOM](../Aurum-A1-BOM.html) · [装配位号图](index.html) · [C1.3 温检选焊及排线极限计算](../assembly-c13/README.md) · [开关及 USB 采购依据](../assembly-c12/procurement.md)

同款双层 PCB，USB 二选一。仅采购优信二代 24P 下接，J1 保留 C1.3 共焊盘。立创 J1 为 HW05200A-241R 代用模型，Fusion 按优信尺寸包络。当前未打板、未试印、未实测，JP1 断开，J4 焊环等厂审。

|配置|立创工程|整机（带温检）|外壳和屏幕分件|预览（演示行情）|
|---|---|---|---|---|
|背出|[J4](Rear/Desk-C1.4-ETA/Desk-C1.4-ETA.eprj3)|[Fusion](Rear/YX/Desk-fit.f3d) · [检查记录](Rear/YX/interference.txt)|[STEP](Rear/YX/housing-display-review.step)|[正面](Rear/YX/front.png) · [背面](Rear/YX/back.png) · [内部](Rear/YX/inside.png)|
|侧出|[J3](Side/Desk-C1.4-ETA/Desk-C1.4-ETA.eprj3)|[Fusion](Side/YX/Desk-fit.f3d) · [检查记录](Side/YX/interference.txt)|[STEP](Side/YX/housing-display-review.step)|[正面](Side/YX/front.png) · [背面](Side/YX/back.png) · [内部](Side/YX/inside.png)|

STEP 内 01 前壳、02 楔形后壳、03 玻璃、04 显示区、19 排线、23/24 按键帽和 28 拨帽分别成件，保留装配位置。仅壳与键帽是打印候选件，勿整套送印。内部预览隐藏后壳、电池、探头与线束。屏幕演示图来自固件 mini.raw，Fusion 用实体表示显示区。

## 设计调整（mm）

- SW1、SW2 按优信 67089 第 8 页。定位柱中心距 1.70，柱 Ø0.50，孔 Ø0.75，中心 Z=33.40。触点距柱行 1.30，中心距 3.40，信号盘 0.65 × 1.20。固定片用 0.8 × 1.3 矩形保留主体，较图中阶梯焊盘少内侧耳部。需核实触点、壳脚绝缘及搭锡。柄端 Z=35.50，压柱 Z=35.70，空行程 0.20，最大按键行程按 0.25，帽总下移 0.45。两侧止挡距板边名义 0.60，按到底尚余 0.15。止挡防过压能力需实测。帽孔 6.70 × 4.50，帽体 6 × 3.8。
- SW4 按优信 57291 第 2 页 MSK-12C02。中心 Z=32.95。柱 Ø0.70、孔 Ø0.85，孔距 3.00。壳脚盘中心距 7.30 × 2.70、盘宽 1.40、高 0.80。电气脚长 2.00，1 脚宽 0.80，2、3 脚保留 0.60 以避开 BUCK_EN 过孔，图纸未完整标明电气脚行相对定位柱的偏移，暂取 1.78。柄宽 1.30、厚 1.10、伸出 1.50，顶 Z=35.80，叉底 Z=34.75，搭接 1.05。叉口 2.00，单边间隙 0.35。新增防下沉脚，名义下沉限位 0.32，拨叉与开关本体高度差 0.45。帽孔 9.40 × 4.50。左右行程 ±0.85 为库模型推算，先对档再合壳。两端都要试拨，不粘柄。
- J3 侧出沿用库存 CF003 预期脚位，校正立创模型的朝向、前后偏移与贴装面高度。板边、焊环及 J3/J4 焊盘未动。口面约 X=40.125，与壳侧面齐平。金属外壳至前壳、后壳最小距离 0.642、0.529。J3 STEP 含 9 张开放曲面，已单独带入 Fusion 和检查。以板面内 0.001 为起点，对穿板网格按实际孔槽截面核对，四焊脚至槽壁最小余量约 0.120，两柱至孔壁约 0.110。库存必须确为四槽两柱款，实测孔距、焊脚、插头包胶和线缆插到底状态。库模型只能用于机械核对。
- J1 仅试购[优信 HW05200 二代 24P 下接](https://item.taobao.com/item.htm?id=666565678497&skuId=5160201923306)。标称槽 12.52±0.05，推荐尾宽 12.42±0.05，佳显尾宽标称 12.50。先断电、开锁，确认金手指朝 PCB、1 脚顺序、实际止挡和补强片位置。卡住不得硬插或裁切。通过试插再焊。两款后壳都按插深 2.10、弯曲半径 0.95 假设，槽边名义最近 0.007，极限补强余量约 0.003，未验证全部公差组合。屏幕玻璃与开盖包络间距约 0.324。排线回折无名义穿透，需验证实际锁合接触与弯曲寿命。

## 验证范围

两工程相对 C1.3 修改 11 个开关焊盘、1 个 U2 底盘、侧按定位孔及 6 段 SYS、BOOT_N 走线，另增加 1 段顶层 GND。立创重铺铜后均为 925 段、124 个过孔、2 铜区、357 个焊盘、60 个网络，原理图和 PCB DRC 无报错。铜箔相同。Fusion 采用带柱的开关尺寸包络替换不同型号的库件，检查两键释放、按下 0.15/0.25 及拨帽两端和中位共四个组合。按压到底及拨动至接触面时允许接触，未发现这些零件的实体穿透。未仿真弹簧、倾斜卡滞、装配全过程或材料收缩。

每姿态背出 3 处、侧出 11 处实体相交。两套均包含 J2 操作预留与插头约 0.119 mm³，以及 LED 内部约 0.017 mm³。背出另有 J4 鱼叉端与槽 0.004 mm³，侧出另有 J3 库模型内部 9 处。未发现新增外壳与元件相交。

### 复核方法

在 electronics 目录运行 python -B assembly-c14/build.py check、node assembly-c14/check-bom.cjs、python -B assembly-c14/verify.py。省略 check 会从 C1.3 重建两个工程并覆盖文件。export.py 以 assembly-c14/Rear 或 assembly-c14/Side 为参数从立创导出 STEP。Fusion 中依次调用 fusion-fit.py 的 check(kind,'YX') 与 preview.py 的 preview(kind)，kind 为 Rear 或 Side。后者也输出临时三角网格，之后运行 python -B assembly-c14/slot-check.py 和 Blender 后台脚本 render.py。

在 electronics 目录运行 python -B assembly-c14/model-review.py 核对正式工程。导出两套板级 STEP 后，在 Fusion 内执行 model-mesh.py 的 run(None)，再运行 python -B assembly-c14/model-audit.py、python -B assembly-c14/direction.py 和 python -B assembly-c14/map.py。需要 NumPy 和 Shapely。
