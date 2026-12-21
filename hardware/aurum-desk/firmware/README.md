# Aurum Desk · ESP32-C3 显示原型

**P9 台架基线**　[实时与日常模式、休眠局刷、切页和 15 分钟实测](P9.md)。SuperMini 用 P9，自制兼容板用 P9-C1，分开构建。2 秒模式仅用于短时观察，台架已恢复 5 秒和组间休息。

**P8 局域网管理**　[配对、协议、构建与实测](P8.md)。沿用 P7 分区、签名和回滚。双键长按 4 秒，进入热点网页的「无线网络」查看管理码。

**P7 设备管理与升级**　[首次迁移、签名、网页上传、回滚与实测](P7.md)。P7 使用独立分区表和本机签名配置。已迁移的设备请勿重复整套烧录，以免重置 OTA 状态。

**P6 手机引导与节能**　[首次配网、扫描、断线恢复与深睡](P6.md)。双键长按 4 秒，扫码加入热点后按登录提示操作，未弹出时扫描第二个二维码。台架默认持续联网。

**P5 手机设置与墨水屏界面**　[操作、构建和实测记录](P5.md)。沿用 P4 接线，双键长按 4 秒，手机连屏上的热点后打开 `http://192.168.4.1`。原 Wi-Fi 可继续使用。

**P4 持久配网和按键**　[接线、配网、四种模式和验收](P4.md)。独立使用 `idf.py -C p4 -B build/idf-p4 build`。GPIO0 切页，GPIO1 取价，双键或 BOOT 长按 4 秒重新配网。P4 通过 USB 首配，连通后写板载 NVS。

**P3 联网报价**　[配网、校时、行情规则及台架记录](P3.md)。从本目录独立构建 `idf.py -C p3 -B build/idf-p3 build`。C3 通过京东积存金接口获取中信银行报价，按来源时间标记过期，配网信息仅留在运行内存中。

**P2 刷新对照**　[P1 通过后再验证局刷、快刷和残影](P2.md)。独立构建目录 build/idf-p2，首轮实屏 8 步完成，局刷总耗时 597–613 ms，组末屏幕休眠。

**实屏入口**　[优信 SuperMini + DESPI-C02 首次点屏](BENCH.md)。用 build/idf-epd 和 DESK_EPD=ON，启动只全刷一次演示画面。台架已完成首刷，用户确认显示正常。下文 idf-mini、idf-lv 仍为 RAM 基准。

[C1 下载、双键配网与 2 秒取价目标](../docs/c1-plan.md)。C1 专用板的 SW3 接 GPIO9，GPIO3 检测外电，低有效。原 A1 的 SW3 接 GPIO3，不能作 BOOT。下列基准程序尚未接入这些功能。

2026-12-15。首版默认采用 1 位点阵，保留 LVGL 9.6.0 对照构建。两版只在内存里绘制演示报价，串口输出计时和堆信息。尚未接 SPI 屏、按键、网络或休眠。

## 本机结果（历史 RAM 基准）

Windows 原生 ESP-IDF 6.1.1，esp32c3，尺寸优化，最小组件集。两版共用同一份 sdkconfig、字体、报价、布局和刷新决策，均未使用 Wi-Fi。资源数值不能直接外推到联网成品。

| 指标 | 轻量点阵 | LVGL I1 |
|---|---:|---:|
| aurum_desk.bin 字节 | 123488 | 235360 |
| esp_idf_size 的 DRAM used 字节，含驻 RAM 的代码 | 48990 | 55394 |
| 其中 .data + .bss 字节 | 17752 | 22184 |
| 禁用 ccache 重建 | 15.18 s | 18.31 s |
| 热缓存重建 | 10.17 s | 10.22 s |
| 热缓存仅更新 ui.c 时间戳 | 2.87 s | 2.96 s |

构建时间为已配置目录下 Ninja -j 12 的单次墙钟时间。重建前执行 ninja -t clean，禁用缓存时设置 CCACHE_DISABLE=1。未计下载和初始 CMake 配置。对比链接映射可执行 `python -m esp_idf_size --format json2 build/idf-mini/aurum_desk.map`，另一次换成 idf-lv。

主机 MSVC Release 单次运行，简洁、极简、双价、走势各交替绘制涨跌样本 1000 次，平均每帧分别为 18、18、15、11 微秒与 38、35、37、50 微秒。主机结果仅用于验证代码路径。C3 上的渲染耗时、动态堆、刷新时间、残影和整机电量均待实测。

## 构建与烧录

在本目录打开 EIM 的 ESP-IDF 6.1.1 PowerShell。默认轻量版只要第一条命令。LVGL 对照版使用 EIM 缓存，准备脚本也接受 lvgl__lvgl-v9.6.0.zip 路径，校验 SHA-256 后提取到 build/lvgl。清除整个 build 后需重新准备。

```powershell
idf.py -B build/idf-mini -D DESK_LVGL=OFF build
python tools/prepare.py
idf.py -B build/idf-lv -D DESK_LVGL=ON build
```

到货后先只接开发板，核对新出现的 USB Serial/JTAG 端口。将 PORT 换成实际串口，确认板上数据可覆盖后执行。两次分别记录 init_us、heap_before、heap_after、render_us 和 heap_min。未连接屏也能跑基准。当前程序启动一次跑完，必要时按复位键重看日志。

```powershell
idf.py -B build/idf-mini -p PORT flash monitor
idf.py -B build/idf-lv -p PORT flash monitor
```

## 主机比对与离线预览

完成 LVGL 准备后，在可用 MSVC x64、Ninja、CMake 和 Python 3.10+ 的本机开发终端执行。无需 ESP 交叉编译环境。

```powershell
python tools/compare.py
```

打开 build/Aurum-Desk.html，可用左右键换页、下拉框换情景。build/cases.png 汇总全部画面。预览展示两种 C 实现逐字节比对后的共同帧，机身仅作示意。像素原大指 250 × 122 CSS 像素，实际读距请用[原寸试读稿](../docs/Aurum-Desk-Scale.pdf)。

- ui.c 用整数分表示元/克，零表示缺值。演示样本覆盖涨、跌、平、离线旧报价、四位数缺昨收、等待联网和过期。月日及时间为北京时间来源样本。字库只支持受控文本，接入外部数据前须校验数值、时间及可用字形。
- mono.c 直接画点，gui.c 用 LVGL 绘制矩形和文字，禁用控件与主题。两者均输出横向 250 × 122，黑为 1，高位在前，行宽 32 字节，末尾 6 位清零。每帧 3904 字节，另存上一帧。LVGL 另用带 8 字节调色板的 I1 缓冲。
- host.c 检查填充位、首刷、连续五次局刷后的全刷、重复画面跳过和提交前重试。plan 返回的是逻辑内存字节对齐范围，含填充。实屏驱动要单独处理旋转、裁边、极性和控制器窗口。确认 BUSY 完成后才调用 accepted，掉电或刷新状态不明时须重新全刷。当前五次策略与[佳显产品说明](https://www.good-display.cn/product/382.html)一致，仍只在模拟程序验证。BUSY 高时等待。2 秒取价与物理刷新分开，见[组间间隔和台架验收](../docs/c1-display.md)。
- 字模随源码提供。需要扩展时，用带 Pillow 12.3 的 Python 运行 `python tools/fonts.py`。脚本下载并校验 Barlow Bold 与 Noto Sans SC，许可证见 tools/OFL-*.txt。LVGL 许可随缓存包保留在 build/lvgl/LICENCE.txt，分发时附带。

## 台架下一步

核对优信 SuperMini、佳显 GDEY0213B74 和 C02 实物与厂家资料，尤其是 FPC 方向、驱动板档位和供电。先做串口基准和厂家例程，再验证四角、黑白、文字、局刷及唤醒，最后接入真实报价。当前无需另购常用台架配件。
