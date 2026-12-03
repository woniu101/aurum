export const FPS = 30;
export const DURATION_SECONDS = 60;
export const TIMELINE = [
  {
    id: "hero",
    start: 0,
    seconds: 5,
    chapter: "01 / AURUM",
    title: "让金价，留在视线里。",
  },
  {
    id: "desk",
    start: 5,
    seconds: 8,
    chapter: "02 / AT WORK",
    title: "专注工作，也能随时瞄一眼。",
  },
  {
    id: "modes",
    start: 13,
    seconds: 10,
    chapter: "03 / GOLD PEEK",
    title: "从一个价格，到完整走势。",
  },
  {
    id: "market",
    start: 23,
    seconds: 9,
    chapter: "04 / MARKET",
    title: "六家银行，一处关注。",
  },
  {
    id: "explore",
    start: 32,
    seconds: 10,
    chapter: "05 / EXPLORATION",
    title: "看见波动，读懂走势。",
  },
  {
    id: "alerts",
    start: 42,
    seconds: 9,
    chapter: "06 / PRICE ALERTS",
    title: "设好目标价，到价再关注。",
  },
  {
    id: "devices",
    start: 51,
    seconds: 6,
    chapter: "07 / EVERYWHERE",
    title: "电脑与手机，随时查看。",
  },
  {
    id: "outro",
    start: 57,
    seconds: 3,
    chapter: "08 / AURUM",
    title: "Aurum · 积存金工作台",
  },
] as const;
export type FilmSegment = (typeof TIMELINE)[number];
export const CAPTIONS = [
  [0, 5, "Aurum，让金价留在视线里。"],
  [5, 9, "置顶金价速览，工作时随时瞄一眼。"],
  [9, 13, "原生任务栏报价，融入 Windows 10 标准水平任务栏。"],
  [13, 18, "极简与简洁模式，只占一小块空间。"],
  [18, 23, "双价与走势模式，按需查看更多。"],
  [23, 27, "六家银行积存金，买入与赎回报价一处查看。"],
  [27, 32, "默认 2 秒刷新，报价更新以来源时间为准。"],
  [32, 34.4, "深浅主题，随心切换。"],
  [34.4, 38, "吸附查看数据点，缩放与平移探索走势。"],
  [38, 42, "涨跌日历、历史查询与导出，随时回看。"],
  [42, 46, "按银行与报价方向，设置目标价。"],
  [46, 51, "到价后，主界面、悬浮窗与任务栏同步提示。"],
  [51, 57, "Windows 桌面版，电脑与手机网页，随时查看。"],
  [57, 60, "Aurum · 积存金工作台。下载桌面版，或在线体验。"],
] as const;
