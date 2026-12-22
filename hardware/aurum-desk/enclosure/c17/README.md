# C1.7 到货前装配复核

[背出整机、分解装配和螺丝剖面 · Fusion 查看文件与安装步骤](Rear/YX/assembly-view/README.md)

沿用 [C1.6 的螺丝、铜嵌件和装配顺序](../c16/README.md)、C1.4 兼容板、优信 24P 下接座和 80 × 40 mm 外形。背出厚度 25.0 mm，侧出 25.3 mm。按版成套使用前后壳和三枚键帽。PCB、J4 焊环、屏幕开窗和接口电路未改。首轮验证在壳外进行，[八线台架接法](../../firmware/BENCH.md)。

|版本|Fusion|装配 STEP|五件试印包|报告|
|---|---|---|---|---|
|背出 J4|[F3D](Rear/YX/Desk-fit.f3d)|[STEP](Rear/YX/housing-display-review.step)|[STL](Rear/YX/C17-Rear-review.zip)|[静态](Rear/YX/interference.txt)|
|侧出 J3|[F3D](Side/YX/Desk-fit.f3d)|[STEP](Side/YX/housing-display-review.step)|[STL](Side/YX/C17-Side-review.zip)|[静态](Side/YX/interference.txt)|

![背出版本，屏幕为演示行情](Rear/YX/front.png)

## 调整及试装要求

- 电池以 36 × 25 × 6 为基准。左下限位筋左移 0.30，背出后壁和外表面同向移动 0.20 保持 1.5 壁厚。电池到后壳的最近名义间隙从 0.35 增至 0.60。背出插头包胶基准 Y=25.325，离新后壁 0.325，需实插确认线材外皮不顶壳。
- PCB 对前后壳的最小名义间隙均为 0.40，较旧版的 0.25 和 0.238 有改善。正反面限位分别后退 0.15，左右导向与 USB 板边口袋一同调整。侧出版包胶凹位底面 X=40.15，板边内避让面 X=39.30，局部皮厚仅 0.85，避免撬压。间隙增大后须实测板厚和晃动，再按需要在无器件限位面加薄绝缘软垫。严禁通过压屏或挤电池固定板子。
- 两枚功能键空行程 0.20 → 0.30，止挡距板边 0.60 → 0.75，假设开关行程 0.25 时剩 0.20。开关实际行程、焊接高度和打印误差可消耗全部余量，先在不装屏时验证触发、释放和止挡。遇预压、失灵或卡滞先拆检。拨帽叉口与行程保持。
- J1 入口模型名义余量约 0.007，实物排线接触、插深、折弯和锁扣仍是首要验证项。C02 的试插结果无法替代优信座验证。屏幕与排线请保持平直，勿压玻璃。

## 复核范围

[公差筛查](tolerance.txt) · [路径抽样](motion.txt) · [螺孔截面](sections.txt) · [网格体积](volumes.txt)。负数或零表示按 C1.6 的假设偏差仍需实物复核。每版 2193 个离散姿态，包括单键下压 55 步。柔性线束、实物公差和受力变形未验证。已按[封装复核](../../electronics/assembly-c14/fit-notes.md)更新 Fusion、J1 尾脚、侧按和拨动开关接脚、J4 及 U2。J1 与板面原微小重叠消除。两套均保留 J2 操作预留与 LED 内部重叠。背出另有 J4 鱼叉端约 0.004 mm³ 相交，侧出另有 J3 内部 9 处，J3 金属至前后壳最小距离约 0.613、0.529 mm。需要实物试插。未送厂。

复现流程同 C1.6，使用本目录 fusion.py 及 electronics/build/mesh17。重建完整模型后再导出 STEP、运行 mesh.py、section.py、motion.py、tolerance.py 和 Blender render.py。
