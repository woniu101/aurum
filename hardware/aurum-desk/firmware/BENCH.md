# Aurum Desk 首次点屏

P1 单次全刷通过后再运行 [P2 局刷、快刷和残影对照](P2.md)。

2026-12-19 台架首刷完成。软件复位 BUSY 等待 39 ms，全刷等待 2284 ms，均检测到高脉冲，随后发送屏幕休眠命令。用户确认 P1 画面正常，相机可辨认 795.39 和向上箭头。单像素边框和断电保留未单独验收。[本机日志](build/p1-first-boot.log)

P1 和 P2 首轮曾出现 GPIO2 被 SPI 接管的警告。P3 已调整共用的 `main/bench.c`，仅打开 CS 上拉，将输出交给 SPI 硬件片选。P3 启动日志不再出现该警告，未用示波器测量上电瞬态。

适用优信 ESP32-C3 SuperMini、佳显 GDEY0213B74 黑白裸屏、DESPI-C02。仅以 USB 数据线供电。首次上电前先核实三件实物型号和针脚丝印。若屏幕后缀、转接板或针脚标注不同，请先停下核对。

## 八根短线

按信号名逐根接。表格不是物理排线顺序。C1.4 的 J1 是裸屏接口，台架不接 J1，也不直接从开发板飞线到玻璃排线。

|DESPI-C02 丝印|SuperMini 丝印|固件|C1.4 网络|
|---|---|---|---|
|3.3V|3V3 或 3.3|供电|EPD_3V3|
|GND|G 或 GND|共地|GND|
|BUSY|20 或 RX|输入，高忙|RXD0 经 R32 到 EPD_BUSY|
|RES / RST|10|低复位|EPD_RST_N|
|D/C / DC|21 或 TX|命令低、数据高|TXD0 经 R33 到 EPD_DC|
|CS / CSB|2|低选中|EPD_CS_N|
|SCK / CLK|6|时钟|EPD_SCLK|
|SDI / DIN|7|MOSI|EPD_MOSI|

- GPIO2 是启动绑带脚。按主板 R10 在 2 和 3V3 间接 10 kΩ 上拉，尤其是转接板没有上拉时。RES 可按 R16 接 10 kΩ 上拉到 3V3。均为并接上拉，不串在信号线上。禁止用 5V 给 C02 供电。无需 MISO、CH340 或另接 TX/RX 串口。
- RX、TX 这里复用作普通 GPIO，勿交叉接。USB 串口使用 GPIO18/19。不要依赖 Arduino 默认 SPI 引脚。
- 断电设置 C02 的 RESE 为 **2.2 Ω**。看阻值，不猜左右。确认 24 针座的金属触点正对排线露铜面，核对 pin 1，打开锁扣后平直插到底再锁紧。不要带电插拔，勿强折或按压玻璃。C02 与自制板 J1 的安装方向不能相互套用。

## 上电顺序

1. 单独接开发板，不接屏。用数据线接电脑，对照插拔前后新出现的 COM 号。板上原有程序会被覆盖，先确认可覆盖。打开 EIM 的 ESP-IDF 6.1.1 PowerShell，在本目录运行下列命令，COM7 换成实际端口。

```powershell
python tools/check_pins.py
idf.py -B build/idf-epd -D DESK_P2=OFF -D DESK_EPD=ON -D DESK_LVGL=OFF build
idf.py -B build/idf-epd -p COM7 flash monitor
```

2. 看到 GDEY0213B74 DEMO 即说明程序启动。未接屏时 BUSY 弱上拉，通常在 hardware reset 阶段超时并停止。这是预期现象。用 Ctrl+] 退出监视器，拔掉 USB。
3. 按上表接好 C02 与裸屏，再插 USB。已烧入的程序开机自动运行，无需再次烧录。希望看本次日志可在接好后运行下列命令，端口号如有变化需更新。监视器或复位操作可能导致重新启动，不要反复重启刷屏。

```powershell
idf.py -B build/idf-epd -p COM7 monitor
```

4. 约 1.8 秒后开始初始化。目标为一次全刷，等待 BUSY 拉高再回低，随后发送屏幕休眠命令。成功日志含 full refresh、high_seen=1、DEMO complete。检查屏幕左侧出线、文字正向、演示标记、四角方块、左上加长横条、单像素边框。确认断电后仍保留画面。控制器无图像回读，日志不足以证明画面正确。
5. 若下载失败，先断电移除外设，按住 BOOT，点按 RST 再释放 BOOT，重新确认 COM。若 BUSY 高不退先查供电、地、RX/20、RES、排线；无高脉冲查 BUSY 是否短接到地，以及 CS、DC、SCK、SDI。出现异常断电排查，不循环重试。
6. 到货记录屏背完整型号、C02 档位、屏幕及转接板正反面照片、排线朝向、串口日志和首刷照片。若倒置先改 main/panel.c 中 panel_pack 的最后一个布尔参数为 true 重编，若裁边或移位先查 RAM 列偏移，不要反插排线。

## 覆盖范围

此程序使用 SPI2、模式 0、1 MHz、单色点阵、整屏更新。未加入联网、按键、局刷和 MCU 深睡。C02 负责屏幕升压，点亮可验证 MCU 到适配板的控制信号、初始化、渲染与屏幕配合。自制板的 FPC 座、升压电路、电池充电、功耗和 PCB 布线需打板后另测。台架不使用 GPIO3 外电检测或 GPIO4 电池采样。

[佳显 C02 接口](https://www.good-display.cn/product/505.html) · [屏幕](https://www.good-display.cn/product/382.html) · [GDEY0213B74 规格书，第 29 页参考电路](https://evelta.com/content/datasheets/496-GDEY0213B74.pdf#page=29) · [SuperMini 常见排针](https://www.makerguides.com/wp-content/uploads/2025/04/ESP32-C3-SuperMini-Manual.pdf#page=2) · [乐鑫硬件指南](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/schematic-checklist.html)

指令实现参考 SSD1680 和[同控制器 B74 的公开驱动](https://github.com/ZinggJM/GxEPD2/blob/master/src/epd/GxEPD2_213_B74.cpp)。主机检查在本目录的 MSVC x64 开发终端运行。

```powershell
cl /nologo /utf-8 /std:c11 /W4 /Imain /Fobuild\ /Febuild\check_panel.exe tools\check_panel.c main\panel.c main\ui.c main\mono.c main\glyphs.c
.\build\check_panel.exe
```

