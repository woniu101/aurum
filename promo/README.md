# Aurum 功能宣传片

独立 Remotion 工程，不加入桌面或网页运行依赖。提供完整 60 秒宣传片、六张 1920×1080 关键画面，以及保留的 15 秒开场样片。画面持续标注演示数据；没有接入真实行情或触发真实通知。

## 运行

在项目根目录先安装应用依赖。任务栏素材通过现有 Windows 原生绘制器生成，不需要启动或操作桌面应用：

```powershell
npm ci
npm run desktop:build-helper
$env:AURUM_TASKBAR_PREVIEW_DIR = Join-Path (Get-Location) '.qa/taskbar-b-native'
cargo test --manifest-path src-tauri/Cargo.toml --bin aurum-taskbar transparent_renderer --locked
cd promo
npm ci
npm run check
npm run render
```

`npm run studio` 启动 Remotion 编辑预览。使用 `node scripts/render.mjs` 渲染，完成后运行 `node scripts/verify.mjs`。`npm run render` 生成完整片与交付文件；`node scripts/render.mjs --teaser` 生成 15 秒样片；`node scripts/render.mjs --stills-only` 仅生成关键画面；`node scripts/render.mjs --proofs` 抽查完整时间轴的重要画面。

渲染默认使用本机 Chrome 或 Edge，也可通过 `AURUM_CHROME` 指定浏览器路径。生成网页压缩版需可用的 FFmpeg，也可通过 `AURUM_FFMPEG` 指定。不会启动或操作已安装的桌面应用。

## 完整片与交付文件

完整片规格为 1920×1080、30 fps、1,800 帧。保留已确认的暖金／深灰风格，并以浅色主题展示图表和历史功能。

首帧直接显示完整品牌主画面、悬浮窗曲线和任务栏，作为 GitHub 内嵌播放器未播放时的预览。播放即开始曲线平移、最新点呼吸光圈与悬浮窗轻微浮动；每 0.8 秒更新一笔演示报价，使用短暂平滑过渡，悬浮窗、曲线末端、涨跌幅、高低价与原生任务栏保持同步。首帧封面由完整片的第 0 帧生成，验证脚本检查首帧可见度、最初半秒的图表变化及每帧报价一致性。章节、音乐和字幕时间线保持 60 秒。

| 时间 | 内容 |
| --- | --- |
| 00–05 秒 | 标语、悬浮窗、任务栏 |
| 05–13 秒 | 办公场景、解锁拖动、锁定位置、任务栏特写 |
| 13–23 秒 | 四种金价速览模式逐一聚焦 |
| 23–32 秒 | 六家银行、切换关注银行、买入与赎回报价 |
| 32–42 秒 | 可见的深浅主题切换、图表点位吸附、缩放平移、涨跌日历与历史导出 |
| 42–51 秒 | 设定目标、弹出横条、点击展开详情，随后展示主界面／速览／任务栏未读联动 |
| 51–57 秒 | 电脑网页与实际手机双列总览，切换走势并点击查看点位读数 |
| 57–60 秒 | 品牌片尾、下载与在线体验入口 |

`out/` 中的交付文件：

- `Aurum-Film-60s.mp4`：高质量 H.264／AAC 完整片。
- `Aurum-Film-60s-Web.mp4`：适合网页播放的完整片，1080p，使用 faststart。
- `Aurum-Film-60s.zh-CN.srt`：独立中文字幕，画面本身也有中文标题和功能说明。
- `Aurum-Poster.png`：封面图。
- `Aurum-Film-60s.html`：本地播放页。
- `Aurum-Film-60s.manifest.json`：视频规格、章节与时间轴。

内部调试可使用 `--revision`；仓库交付始终只替换无修订号的 `docs/media/Aurum-Showcase.mp4`，不保留历史宣传视频。

## 与当前程序的一致性

2026-12-03 已对照当前实现和仓库实际 MP4 完成核查，详见 [功能与画面对照](implementation-audit.md)。本轮已重新渲染，修正提醒横条与详情交互、铃铛语义、手机实际布局和默认图表操作提示。详见对照记录中的交付检查。

## 当前镜头

| 关键画面 | 内容 |
| --- | --- |
| 01 | 标语、走势悬浮窗、原生任务栏 |
| 02 | 六家银行与买入／赎回报价 |
| 03 | 极简、简洁、双价、走势四种模式 |
| 04 | 浅色主题、图表点位、涨跌日历、历史导出 |
| 05 | 阈值提醒与统一的空心／实心铃铛 |
| 06 | 电脑与手机网页 |

15 秒样片按 01、02、03 各 5 秒安排，用于确认视觉方向、字号和切换节奏。所有价格、曲线、日历为固定演示数据。部分界面是为宣传画面排版的展示组件，不是应用录屏；桌面提醒直接复用应用横条／详情组件，手机使用实际组件生成的演示截图，铃铛复用应用组件，任务栏使用原生离屏输出。图表与交互由时间轴驱动，不使用真实鼠标键盘。

暖金／深灰颜色取自应用主题；不依赖在线字体。新版采用 104 BPM 的原创大调音乐，以拨弦、圆润键盘、木琴音色和轻打击乐替换低沉长音；由 `scripts/audio.mjs` 确定性生成，并规范到约 −18 LUFS，保留峰值余量。完整版保留到价提示音，无第三方音乐素材，无旁白。Remotion 版本固定在独立 lockfile 中，使用时遵循其许可证。

渲染文件位于忽略的 `out/` 目录。项目 README 已按视频章节配图，并链接完整播放页 `/showcase/`。仓库仅保留 `docs/media/Aurum-Showcase.mp4` 最新视频和同目录字幕，封面保存在 `public/showcase/poster.webp`；文件名不带修订版本号。README 使用 GitHub 视频附件内嵌播放，下载链接指向网页端的同名视频；本地重新渲染后，远程附件与线上 Pages 仍需发布时同步替换。Pages 工作流直接校验仓库视频 SHA-256 后部署，正式 Release 不放视频、封面或字幕。

实际组件配图夹具在 `screenshots/`。根目录启动 `npm run dev -- --port 4174` 后，运行 `node promo/scripts/capture-readme.mjs` 重新生成图文配图；截图只使用演示数据，不操作桌面程序。

片头变化报价由 `src/opening.ts` 确定性生成。渲染脚本自动调用 `native-taskbar/` 独立离屏工具，直接复用桌面端 Direct2D／DirectWrite 绘制器生成报价素材，不创建窗口或操作任务栏。素材仅供宣传视频使用，不加入应用运行依赖。

手机视频素材由根目录的 `node promo/scripts/capture-mobile-video.mjs` 生成（先启动 Vite 4174），包含实际双列总览、走势及触摸选点读数，不接触真实账户或桌面应用。

本轮保持 60 秒和既有音乐，仅更新提醒层级、手机画面和默认 Ctrl＋滚轮操作提示。按用户要求，不加入窗口记忆、关闭到托盘和检查更新的功能介绍。

本次 1.0.0 再收尾已将最新版视频上传为新的 GitHub 原生附件并更新 README 链接，同时重生成 16 张实际组件配图。后续可参考 GitHub CLI 的 `--attach` 能力和官方 `internal/attachments/client.go` 上传协议，勿将视频混入正式 Release。
