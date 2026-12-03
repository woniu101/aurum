<p align="center"><img src="public/favicon.svg" width="96" height="96" alt="Aurum Logo" /></p>
<h1 align="center">Aurum</h1>
<p align="center"><strong>让金价，留在视线里。</strong></p>
<p align="center">京东积存金行情 · 桌面金价速览 · 原生任务栏报价</p>
<p align="center">
<a href="https://github.com/woniu101/aurum/releases/latest"><img src="https://img.shields.io/badge/Version-1.0.0-d6b478" alt="Version 1.0.0" /></a>
<img src="https://img.shields.io/badge/Windows-x64-0078d4" alt="Windows x64" />
<a href="https://woniu101.github.io/aurum/"><img src="https://img.shields.io/badge/Web-Online-25876c" alt="Web Online" /></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-25876c" alt="MIT License" /></a>
</p>
<p align="center"><a href="#快速开始">下载</a> · <a href="https://woniu101.github.io/aurum/">在线体验</a> · <a href="#功能亮点">功能亮点</a> · <a href="https://woniu101.github.io/aurum/showcase/">完整宣传片</a> · <a href="#版本与更新">版本更新</a> · <a href="#免责声明">免责声明</a></p>

---

## 让金价，留在视线里

工作时不必频繁切换窗口，也能随时关注积存金。Aurum 把六家银行的报价、完整走势图表、价格提醒和轻量桌面显示放在同一个工作台里。

[![播放 Aurum 60 秒完整宣传片](public/showcase/poster.webp)](https://woniu101.github.io/aurum/showcase/)

<p align="center"><a href="https://woniu101.github.io/aurum/showcase/">▶ 播放 60 秒完整宣传片</a> · <a href="https://github.com/woniu101/aurum/releases/download/v1.0.0/Aurum-Showcase.mp4">下载视频</a></p>

以下介绍按照宣传片的功能顺序展开。**视频和配图均使用明确标注的演示数据，功能图片来自本项目实际页面与组件，不代表实时行情。**

## 快速开始

**Windows 桌面版：**从 [Releases](https://github.com/woniu101/aurum/releases/latest) 下载安装包或便携包。便携版解压后运行 `Aurum.exe`，保留同目录的 `binaries` 文件夹和 MIT 授权文本。升级前先从系统托盘退出旧版。

**电脑／手机网页：**打开 [Aurum 在线版](https://woniu101.github.io/aurum/)，无需安装或登录银行账号。

桌面版无需 Node.js、Rust 或终端。安装包会检测 Windows WebView2 运行环境。

## 功能亮点

### 1. 在忙，也能瞄一眼

将置顶金价速览放在工作内容旁边，或者把实时价格显示在 Windows 任务栏。无需反复打开主界面，重要信息始终容易看见。

任务栏支持关注银行与买入／赎回方向、深浅背景配色、左右停靠和边距调整。显示宽度会随数字与提醒状态收拢，铃铛隐藏后自动让出空间。

![金价速览与深浅任务栏的实际绘制效果](docs/images/desktop.png)

> 原生任务栏嵌入目前支持 **Windows 10 主屏标准水平任务栏**；Windows 11、竖向及替代任务栏暂不支持此项功能。主界面、悬浮窗与网页版不受此项限制说明影响。

### 2. 四种速览，刚好适合你

从只看一个价格，到查看当天走势，按工作场景选择显示内容。

| 模式 | 显示内容 | 适合场景 |
| --- | --- | --- |
| 极简 | 彩色方向箭头、买入价 | 只占一小块空间，随时瞄一眼 |
| 简洁 | 报价、涨跌、时间与提醒状态 | 工作时持续关注 |
| 双价 | 买入价、赎回价与报价价差 | 同时关注两个报价方向 |
| 走势 | 报价、日内曲线、高低点与提醒 | 查看当天波动和具体点位 |

![极简、简洁、双价与走势四种实际速览组件](docs/images/modes.png)

解锁后拖动名称、价格或空白区域移动，锁定后固定位置。图表和操作按钮仍可使用。极简模式整块可拖动，双击打开完整走势，右键切换模式与设置。

箭头及涨跌幅相对于对应方向昨收；默认红涨绿跌，可以反转配色。上涨箭头朝右上，下跌朝左下；极简模式固定显示买入价。

### 3. 六家银行，一处关注

查看广发、浙商、兴业、民生、中信和工商银行的积存金买入价、赎回价及涨跌。切换关注银行即可查看完整走势、日内区间和对应提醒。

![六家银行报价与行情总览](docs/images/overview.png)

**银行对比：**在同一个视角下比较多家银行的报价与走势，支持切换报价方向和相对涨跌显示。

![多家银行报价与走势对比](docs/images/compare.png)

默认 **2 秒**刷新，可选 1／2／5／10／30 秒。来源报价时间独立显示，刷新间隔不代表每次都有新报价。桌面优先采集关注和提醒银行，其他银行至少 5 秒；失败时自动退避。

### 4. 看见波动，读懂走势

**分时与图表交互：**支持分时、五日参考分时、近一月／半年／一年，以及日 K、周 K、月 K。吸附查看数据点、固定读数、缩放和拖拽平移，细看每一次价格变化。

![带点位读数的实际走势分析界面](docs/images/analysis.png)

**K 线与周期：**选择日 K、周 K 或月 K，查看所选周期的开盘、收盘、高低价及 MA5。

![日 K 与均线](docs/images/candles.png)

**深浅主题，随心切换：**主界面、图表与桌面速览保持统一配色，还可调整紧凑布局、涨跌颜色和图表操作方式。

![浅色主题下的图表与读数](docs/images/analysis-light.png)

<details>
<summary>查看外观与偏好设置</summary>

![主题、布局、配色与桌面显示设置](docs/images/settings.png)

</details>

**涨跌日历：**按日期回看涨跌与价格区间，同时查看月度统计和所选日期详情。

![涨跌日历与日期详情](docs/images/calendar.png)

**历史查询与导出：**按银行、报价方向和日期范围查询价格记录，导出 CSV，方便自行整理。

![历史价格筛选、数据表格与导出](docs/images/history.png)

桌面图表默认使用 Ctrl＋滚轮缩放、拖拽平移、Shift＋滚轮横移；方向键逐点查看，R 重置，Esc 取消固定。“纯鼠标”配置点击激活后，可直接滚轮缩放、拖动平移和双击重置。

来源无报价时保留断点；缺少可靠来源的长期赎回 K 线显示暂无数据，不生成补齐价格。报价价差不包含可能另行收取的手续费。

### 5. 设好目标价，到价再关注

按银行、买入／赎回方向设置低于或等于、高于或等于的目标价。支持条件已满足时立即提醒、单次完成，或离开区间后重新监控；重复提醒冷却 60 秒。

![提醒规则、监控状态与触发记录](docs/images/alerts.png)

没有未读时显示空心铃铛；有未读时显示金色实心铃铛及右上角数字，超过 99 显示 `99+`。主界面统计全部银行，速览与任务栏统计当前银行。

桌面提供系统通知、可选声音和静默记录，主窗口关闭后可继续在托盘监控。网页仅前台监控，系统通知取决于浏览器授权与支持；当前不提供邮件或云端常驻提醒。

### 6. 电脑与手机，随时查看

电脑使用完整工作台；手机提供紧凑页头、底部导航、单行周期栏和触屏点位读数。点击、长按或左右滑动查看走势，也可全屏看图。

<p align="center"><img src="docs/images/mobile-overview.png" width="340" alt="手机端行情总览，演示数据" /> <img src="docs/images/mobile-analysis.png" width="340" alt="手机端走势图表，演示数据" /></p>

| 能力 | Windows 桌面 | 电脑／手机网页 |
| --- | --- | --- |
| 行情、图表、对比、日历、历史与导出 | ✓ | ✓ |
| 深浅主题与涨跌配色 | ✓ | ✓ |
| 提醒判断 | 程序在托盘时继续 | 仅页面前台运行 |
| 保存方式 | 本机 SQLite | 当前浏览器存储 |
| 独立置顶速览 | ✓ | — |
| 原生任务栏报价 | 支持的 Windows 10 任务栏 | — |

规则和偏好分别保存在当前设备，不自动跨设备同步。网页官方入口会选择可用服务，也可在“行情连接”中检测连接或恢复默认地址。

## 版本与更新

安装版支持每日自动检查、更新说明、下载进度和签名校验。由你确认重启安装，安装前备份本机数据。便携版提供检查与下载新版便携包的入口。

![更新说明、签名校验及安装确认界面；图中版本与更新内容为演示](docs/images/updates.png)

更新只接收 GitHub 正式发行，不推送草稿或预发布版本。图中 `1.1.0` 仅为更新界面演示，不表示该版本已经发布。详见 [桌面更新](docs/desktop-updates.md)。

## 数据与隐私

读取京东公开网页行情，无需银行账号、Cookie 或密钥，不连接金融账户，不执行买卖交易。设置、规则、历史缓存与提醒记录保存在当前设备。

电脑休眠或退出桌面程序后停止本机监控，网页后台或关闭后暂停。行情过期或异常时保留最后有效报价与来源时间，不使用过期行情触发新提醒。

## 开发与部署

使用 React、TypeScript、Vite、ECharts、Tauri 2、Rust、SQLite；任务栏由独立 Win32 程序实现，宣传片使用独立的 Remotion 工程。

[本地构建](docs/development.md) · [网页部署](docs/web-deployment.md) · [部署记录](docs/deployment-status.md) · [架构](docs/architecture.md) · [人工验收](docs/verification-1.0.md) · [宣传片工程](promo/README.md) · [问题反馈](https://github.com/woniu101/aurum/issues)

## 开源许可

本项目原创源码与宣传片工程采用 [MIT License](LICENSE)。第三方依赖、商标及标识遵循各自的许可或权利规定；Remotion 本身的许可不因本项目使用 MIT 而改变。发行包附带 MIT 授权文本，不包含 README 或 docs。

## 免责声明

- 本项目仅提供公开行情的展示、查询与提醒，不提供投资建议、收益保证或交易执行。请独立判断并自行承担投资决策风险。
- 公开接口可能变更、限频或停止服务；网络、设备和数据来源可能造成延迟、缺失或误差。实际交易价格、费用、交易时间和产品规则，以京东金融及相关银行正式页面为准。
- 历史数据、走势图表及演示数据不代表未来价格或收益。提醒依赖程序运行、有效行情、网络及系统权限，不保证持续可用或必然送达。
- 本项目为独立项目，与京东金融及相关银行无隶属关系，不代表其官方立场或背书。相关名称和标识仅用于识别数据来源及产品。
- 软件按 MIT 许可证“按现状”提供，不作该许可证所排除的担保；责任限制及使用条件以 [LICENSE](LICENSE) 和适用法律为准。
