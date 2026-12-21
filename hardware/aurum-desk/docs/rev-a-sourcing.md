# Aurum Desk Rev.A 首轮采购选型

2026-12-15 · USB 台架验证 · 已按首选方案下单优信 ESP32-C3 SuperMini、佳显裸屏和转接板，常用台架配件已有。到货后核对型号和版本。淘宝已选具体规格核价，部分商品详情受限。下列为单件页面价，优惠及合单运费以结算为准。

2026-12-16 复核订单，佳显裸屏已购 2 片，C02 与焊接版 SuperMini 各 1 块。下表留作原始单件报价，库存和补购见[库存核对](../electronics/a1-inventory.md)。

## 本轮采购建议

| 物料 | 实选规格 | 商品价 | 单独运费 |
| --- | --- | ---: | ---: |
| [优信 C3](https://item.taobao.com/item.htm?id=988989854868&skuId=6122270451085) | ESP32-C3-SuperMini开发板_焊接 | 13.30 | 0 |
| [佳显裸屏](https://item.taobao.com/item.htm?id=524797693002&skuId=3988100540892) | GDEY0213B74 | 30 | 8 |
| [佳显驱动板](https://item.taobao.com/item.htm?id=524797693002&skuId=5679455831438) | C02 转接板 | 30 | 8 |
| [微雪裸屏](https://detail.tmall.com/item.htm?id=606005153986&skuId=4248359785004) | 2.13寸黑白墨水屏裸屏，待确认 V4 | 41 | 6 |
| [YuToo 驱动板](https://item.taobao.com/item.htm?id=841186320182&skuId=5770433116308) | 24P驱动板 v1.4 排针已焊 | 6.03 | 4.10 |

- 首选优信 + 佳显裸屏 + C02，若同店合寄一次运费约 81.30 元。按[佳显参考电路第 29 页](https://evelta.com/content/datasheets/496-GDEY0213B74.pdf#page=29)选 2.2 Ω。保留可复用的 C02 做后续自制驱动对照。
- 备选优信 + 微雪 + YuToo 约 70.43 元。先确认实发为 [V4 黑白 250 × 122](https://files.waveshare.com/upload/4/4e/2.13inch_e-Paper_V4_Specification.pdf)，并核实接座和电路。V4 手册第 28 页普通黑白款标 3 Ω。YuToo V1.4 主图标 3 Ω / 0.47 Ω，默认 0.47 Ω。其商品引脚图的 4、5 脚为 VGL、VGH，与佳显及微雪 V4 引脚表 NC、VSH2 有差异。未取得原理图或同型号实测依据前不认定兼容。
- [中景园企业店](https://item.taobao.com/item.htm?id=674703454723)黑白裸屏及对应模块本次均不可选。下方为早期预算和备选条件，实际选型以上述核价为准。

## 初始预算与备选条件

| 买什么 | 数量 | 建议上限 | 选购条件 |
| --- | ---: | ---: | --- |
| 优信电子 ESP32-C3 SuperMini | 1 | 15 元 | 4 MB Flash、Type-C 可传数据、已焊排针、板载天线、BOOT 和复位键。索取所发版本的引脚图，确认 USB 直连 C3 |
| 黑白局刷样屏和驱动板 | 1 套 | 55 元 | 只买下方一种，含匹配的连接线。先联系中景园，无法确认时优先问佳显 |
| 跳线、面包板和两个轻触按键 | 各 1 组 | 10 元 | 有现成的就复用。两端都是公针时用母对母线，屏配专用线时按线尾配 |

优信淘宝店「深圳市优信电子科技有限公司」搜「ESP32-C3/S3/C6/H2-SuperMini开发板」，选 C3。[商品聚合页](https://tao.hooos.com/goods_r0b6N8MUOtVeGbQJyzF66WfqtZ-2RmPPyF6NvZk7pNS3.html)显示 12.80 元。若店家不能确认板型或资料，可用[微雪 ESP32-C3-Zero-M 排针版](https://docs.waveshare.net/ESP32-C3-Zero/)（25532）替代。无需同时买两块。

## 样屏三选一

1. [中景园淘宝店](https://zjy-display.taobao.com/)优先询价。其[黑白面板 ZJY122250-0213BAAMFGN 规格书](https://cdn-shop.adafruit.com/product-files/4197/C13256-007_datasheet_ZJY122250-0213BAAMFGN.pdf)列出 250 × 122 像素，横放外形 59.2 × 29.2 × 1 mm，显示区 48.55 × 23.7046 mm。现售版本、局刷例程和配套板待确认。符合下方要求且整套不超过 45 元时优先买。
2. 型号明确的选择为佳显 [GDEY0213B74](https://www.good-display.cn/product/382.html) 与 [DESPI-C02](https://www.good-display.cn/product/505.html)。黑白、SSD1680Z、3.3 V SPI、24 Pin FPC。裸屏 59.2 × 29.2 × 1 mm，转接板 41 × 22 mm。让卖家配对并说明 RESE 档位。厂家标称局刷 0.3 秒，建议连续快刷或局刷 5 次后加入一次全刷。用此策略开始测残影，不能把刷新耗时当作允许刷新间隔。
3. [微雪 2.13inch e-Paper HAT](https://www.waveshare.net/shop/2.13inch-e-Paper-HAT.htm) 选「带板，黑白」12915，确认版本、局刷例程和 SPI 引线。[普通 HAT 手册](https://www.waveshare.com/wiki/2.13inch_e-Paper_HAT_Manual)列出的板宽 65 mm，大于两侧各留 1.6 mm 后的试算内宽 64.8 mm，适合外接验证。先不为此改机身。

## 给屏幕商家的询价文字

> 你好，想买一套接 ESP32-C3 的 2.13 英寸 250×122 纯黑白局刷墨水屏。需要 3.3 V 供电和逻辑、四线 SPI、带升压驱动板和连接线。请问能只更新数字区域吗？能否提供实发面板料号、驱动 IC、全刷和局刷 C 示例、建议刷新间隔、休眠唤醒要求、外形与有效区偏移图、排线尺寸及驱动原理图？同型号裸屏能否单买？请分别报一套带板价、单片裸屏价及五片裸屏单价。

## 到货记录

留存板子正反面、屏背标签和排线丝印照片，记录实付价及规格。先确认供电和引脚，再试串口、屏厂示例、局刷、联网和休眠。用六个信号脚接屏，另预留切换、刷新和配网三个按键脚。按实际板图避开启动配置、板载 LED 和 USB 占用脚。保留调试串口。只在最终主板上验收整机续航和合壳信号。电池、充电板和量产裸屏待堆叠复核再买。
