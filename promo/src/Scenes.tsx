import React from "react";
import {
  AbsoluteFill,
  Audio,
  Img,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  ArrowDownLeft,
  ArrowUpRight,
  CalendarDays,
  ChartCandlestick,
  ChartNoAxesCombined,
  Check,
  ChevronDown,
  Clock3,
  Download,
  Expand,
  History,
  LayoutDashboard,
  LockKeyhole,
  LockKeyholeOpen,
  MoreHorizontal,
  MousePointer2,
  Settings2,
  X,
} from "lucide-react";
import { ReminderBell } from "../../src/components/ReminderIndicator";
import { DesktopNoticeBanner, DesktopNoticeCard, type DesktopNotice } from "../../src/components/DesktopNotice";
import "../../src/desktop-notices.css";
import { DEMO_SERIES, getOpeningState, openingTaskbarFile, type OpeningState } from "./opening";
import "./style.css";

const GOLD = "#d6b478";
const BANKS = [
  { name: "广发银行", short: "广", price: "781.19", delta: "+0.99%", up: true },
  { name: "浙商银行", short: "浙", price: "781.24", delta: "+1.01%", up: true },
  { name: "兴业银行", short: "兴", price: "781.08", delta: "+0.92%", up: true },
  { name: "民生银行", short: "民", price: "781.15", delta: "+0.98%", up: true },
  { name: "中信银行", short: "信", price: "781.56", delta: "+1.03%", up: true },
  {
    name: "工商银行",
    short: "工",
    price: "780.96",
    delta: "−0.12%",
    up: false,
  },
];
const SERIES = DEMO_SERIES;
const LOW = Math.min(...SERIES).toFixed(2),
  HIGH = Math.max(...SERIES).toFixed(2);
const SCENES = [
  { chapter: "01 / AURUM", name: "让金价，留在视线里" },
  { chapter: "02 / WORKSPACE", name: "六家银行，一处关注" },
  { chapter: "03 / GOLD PEEK", name: "四种速览，刚好适合你" },
  { chapter: "04 / EXPLORATION", name: "看见波动，读懂走势" },
  { chapter: "05 / PRICE ALERTS", name: "设好目标价，到价再关注" },
  { chapter: "06 / EVERYWHERE", name: "电脑与手机，随时查看" },
];

function Brand({ large = false }: { large?: boolean }) {
  return (
    <div className={"brandmark " + (large ? "large" : "")}>
      <Img src={staticFile("aurum-logo.svg")} />
      <span>AURUM</span>
    </div>
  );
}
function Delta({ down = false, text }: { down?: boolean; text?: string }) {
  return (
    <span className={"delta " + (down ? "down" : "")}>
      {down ? <ArrowDownLeft /> : <ArrowUpRight />}
      {text ?? (down ? "−0.19%" : "+0.99%")}
    </span>
  );
}
function Bell({
  unread = false,
  size = 26,
}: {
  unread?: boolean;
  size?: number;
}) {
  return (
    <span className={"bell " + (unread ? "unread" : "")}>
      <ReminderBell size={size} unread={unread} />
      {unread && <b>1</b>}
    </span>
  );
}
function Footer({ scene }: { scene: number }) {
  return (
    <div className="film-footer">
      <span>{SCENES[scene].chapter}</span>
      <div className="film-steps">
        {SCENES.map((_, i) => (
          <i key={i} className={i === scene ? "selected" : ""} />
        ))}
      </div>
      <span>AURUM / 积存金工作台</span>
    </div>
  );
}
function Shell({
  scene,
  light = false,
  children,
}: {
  scene: number;
  light?: boolean;
  children: React.ReactNode;
}) {
  return (
    <AbsoluteFill className={"film " + (light ? "light" : "")}>
      <div className="ambient" />
      <div className="topline">
        <Brand />
        <span className="demo">演示数据 · 非实时报价</span>
      </div>
      {children}
      <Footer scene={scene} />
    </AbsoluteFill>
  );
}
function Heading({
  eyebrow,
  title,
  description,
}: {
  eyebrow: string;
  title: string;
  description?: string;
}) {
  return (
    <div className="heading">
      <span className="eyebrow">{eyebrow}</span>
      <h1>{title}</h1>
      {description && <p>{description}</p>}
    </div>
  );
}
function LineChart({
  width = 720,
  height = 220,
  detail = false,
  progress = 1,
  green = false,
  selectedIndex = 77,
  startIndex = 0,
  endIndex = 99,
  valueOffset = 0,
  cursor = false,
  series = SERIES,
  pulse,
}: {
  width?: number;
  height?: number;
  detail?: boolean;
  progress?: number;
  green?: boolean;
  selectedIndex?: number;
  startIndex?: number;
  endIndex?: number;
  valueOffset?: number;
  cursor?: boolean;
  series?: readonly number[];
  pulse?: number;
}) {
  const top = detail ? 48 : 10,
    bottom = detail ? 55 : 12,
    left = detail ? 24 : 2,
    right = detail ? 88 : pulse !== undefined ? 12 : 2;
  const innerW = width - left - right,
    innerH = height - top - bottom;
  const first = Math.max(0, Math.min(98, Math.round(startIndex)));
  const last = Math.max(first + 1, Math.min(99, Math.round(endIndex)));
  const values = series.slice(first, last + 1).map((n) => n + valueOffset);
  const points = values.map((n, i) => [
    left + (i / (values.length - 1)) * innerW,
    top + ((783 - n) / 14) * innerH,
  ]);
  const pointIndex = Math.max(first, Math.min(last, Math.round(selectedIndex)));
  const clock = (index: number) => {
    const minutes = Math.round((index / 99) * 1200);
    return (
      String(Math.floor(minutes / 60)).padStart(2, "0") +
      ":" +
      String(minutes % 60).padStart(2, "0")
    );
  };
  const path = points
    .map(([x, y], i) => (i ? "L" : "M") + x.toFixed(2) + "," + y.toFixed(2))
    .join(" ");
  const selected = points[pointIndex - first],
    color = green ? "#65bca4" : GOLD;
  const maskId = React.useId().replace(/:/g, "");
  return (
    <svg
      width={width}
      height={height}
      viewBox={`0 0 ${width} ${height}`}
      className="plot"
    >
      <defs>
        <linearGradient id={maskId} x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor={color} stopOpacity=".16" />
          <stop offset="100%" stopColor={color} stopOpacity=".01" />
        </linearGradient>
        <clipPath id={maskId + "-clip"}>
          <rect width={left + innerW * progress} height={height} />
        </clipPath>
      </defs>
      {detail &&
        [770, 775, 780].map((v) => (
          <g key={v}>
            <line
              x1={left}
              x2={width - right + 10}
              y1={top + ((783 - v) / 14) * innerH}
              y2={top + ((783 - v) / 14) * innerH}
              className="gridline"
            />
            <text
              x={width - right + 22}
              y={top + ((783 - v) / 14) * innerH + 7}
              fontSize="19"
              fill="currentColor"
            >
              {v}.00
            </text>
          </g>
        ))}
      <g clipPath={`url(#${maskId}-clip)`}>
        <path
          d={
            path +
            ` L${width - right},${height - bottom} L${left},${height - bottom} Z`
          }
          fill={`url(#${maskId})`}
        />
        <path
          d={path}
          fill="none"
          stroke={color}
          strokeWidth={detail ? 3 : 2.5}
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </g>
      {pulse !== undefined && (
        <g transform={`translate(${points.at(-1)![0]},${points.at(-1)![1]})`}>
          <circle r={5 + pulse * 4} fill={color} opacity={0.18 - pulse * 0.12} />
          <circle r="2.8" fill={color} stroke="#181c23" strokeWidth="1.5" />
        </g>
      )}
      {detail && (
        <>
          <line
            x1={selected[0]}
            x2={selected[0]}
            y1={top}
            y2={height - bottom}
            stroke="#8d96a7"
            strokeDasharray="5 6"
          />
          {cursor && (
            <MousePointer2
              x={selected[0] + 12}
              y={selected[1] + 12}
              width={25}
              height={25}
              fill="#f5f6f8"
              stroke="#657186"
              strokeWidth={1.5}
            />
          )}
          <circle
            cx={selected[0]}
            cy={selected[1]}
            r="6"
            fill={color}
            stroke="#181c23"
            strokeWidth="3"
          />
          <g
            transform={`translate(${Math.max(left, Math.min(selected[0] - 110, width - right - 205))},${Math.max(8, selected[1] - 120)})`}
          >
            <rect width="205" height="94" rx="12" className="tooltip-box" />
            <text x="18" y="30" fontSize="18" fill="currentColor">
              {clock(pointIndex)}:00
            </text>
            <text x="18" y="66" fontSize="22" fill={color}>
              买入价 {(SERIES[pointIndex] + valueOffset).toFixed(2)}
            </text>
          </g>
          {Array.from({ length: 5 }, (_, i) =>
            clock(first + ((last - first) * i) / 4),
          ).map((label, i) => (
            <text
              key={label}
              x={left + (i / 4) * innerW}
              y={height - 12}
              fontSize="18"
              fill="currentColor"
              textAnchor={i === 0 ? "start" : i === 4 ? "end" : "middle"}
            >
              {label}
            </text>
          ))}
        </>
      )}
    </svg>
  );
}
function Peek({
  mode = "chart",
  unread = false,
  price = "781.19",
  progress = 1,
  locked = false,
  opening,
}: {
  mode?: "micro" | "price" | "dual" | "chart";
  unread?: boolean;
  price?: string;
  progress?: number;
  locked?: boolean;
  opening?: OpeningState;
}) {
  if (mode === "micro")
    return (
      <div className="peek peek-micro">
        <ArrowUpRight className="rise" size={26} />
        <strong>{price}</strong>
      </div>
    );
  return (
    <div className={"peek peek-" + mode}>
      <div className="peek-head">
        <span>
          广发银行{" "}
          <em>{mode === "dual" ? "积存金" : "买入价"}</em>
        </span>
        <div>
          {locked ? <LockKeyhole /> : <LockKeyholeOpen />}
          <MoreHorizontal />
          <X />
        </div>
      </div>
      {mode === "dual" ? (
        <div className="dual-price">
          <div>
            <span>买入价</span>
            <strong>{price}</strong>
            <Delta />
          </div>
          <div>
            <span>卖出价</span>
            <strong>777.69</strong>
            <Delta text="+1.00%" />
          </div>
        </div>
      ) : (
        <div className="peek-value">
          <strong>{price}</strong>
          <Delta text={opening?.change} />
        </div>
      )}
      {mode === "chart" && (
        <>
          <LineChart width={404} height={96} progress={progress} series={opening?.curve} pulse={opening?.pulse} />
          <div className="peek-range">
            <span>低 {opening?.low ?? LOW}</span>
            <span>高 {opening?.high ?? HIGH}</span>
          </div>
        </>
      )}
      {mode === "dual" && (
        <div className="peek-range">
          <span>价差 3.50 元/克</span>
        </div>
      )}
      {mode === "chart" && (
        <div className="peek-rule">
          <ReminderBell size={16} unread={unread} />
          <span>
            {unread ? "广发银行买入价已达到目标价" : "买入价 ≥ 782.00 · 监控中"}
          </span>
          {unread && <Check size={17} />}
        </div>
      )}
      <div className="peek-foot">
        <span>
          <Clock3 />
          {opening?.clock ?? "20:36:08"}
        </span>
        {mode === "price" ? (
          <Bell unread={unread} size={21} />
        ) : (
          <span>
            <Settings2 />
            <ArrowUpRight />
          </span>
        )}
      </div>
    </div>
  );
}
function Taskbar({ unread = false, opening }: { unread?: boolean; opening?: OpeningState }) {
  return (
    <div className="taskbar-demo">
      <div className="windows-logo">
        <i />
        <i />
        <i />
        <i />
      </div>
      <span className="taskbar-app" />
      <span className="taskbar-app second" />
      <div className="taskbar-space" />
      <Img
        src={staticFile(opening ? openingTaskbarFile(opening.price) : unread ? "taskbar-unread.png" : "taskbar-empty.png")}
        className="taskbar-native"
      />
      <div className="taskbar-clock">
        20:36<small>2026/12/03</small>
      </div>
    </div>
  );
}
function BankRow({
  mini = false,
  bankIndex = 0,
}: {
  mini?: boolean;
  bankIndex?: number;
}) {
  return (
    <div className={"banks " + (mini ? "mini" : "")}>
      {BANKS.map((b, i) => (
        <div
          key={b.short}
          className={"bank-card " + (i === bankIndex ? "active" : "")}
        >
          <div>
            <span className={"bank-icon bank-" + i}>{b.short}</span>
            <span>{b.name}</span>
            {i === bankIndex && <Check size={17} />}
          </div>
          <strong>{b.price}</strong>
          <div className={b.up ? "rise" : "fall"}>
            {b.delta}
            <svg width="63" height="25" viewBox="0 0 63 25">
              <path
                d="M1 17L6 13L11 16L16 9L20 12L25 6L29 13L34 9L39 15L44 10L49 12L55 5L62 3"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              />
            </svg>
          </div>
        </div>
      ))}
    </div>
  );
}
function Dashboard({
  mobile = false,
  compact = false,
  chartProgress = 1,
  bankIndex = 0,
}: {
  mobile?: boolean;
  compact?: boolean;
  chartProgress?: number;
  bankIndex?: number;
}) {
  const bank = BANKS[bankIndex];
  return (
    <div className={"dashboard " + (mobile ? "mobile-dashboard" : "")}>
      {!mobile && (
        <aside>
          <Brand />
          <div className="side-label">工作空间</div>
          {[
            "行情总览",
            "走势分析",
            "银行对比",
            "涨跌日历",
            "历史价格",
            "提醒中心",
          ].map((s, i) => (
            <div className={"side-nav " + (i === 0 ? "active" : "")} key={s}>
              {i === 0 ? (
                <LayoutDashboard size={17} />
              ) : (
                React.createElement(
                  [
                    LayoutDashboard,
                    ChartCandlestick,
                    ChartNoAxesCombined,
                    CalendarDays,
                    History,
                    ReminderBell,
                  ][i],
                  { size: 17 },
                )
              )}
              {s}
            </div>
          ))}
          <div className="side-label bottom-label">
            桌面金价速览
            <Check size={16} />
          </div>
        </aside>
      )}
      <main>
        <div className="dashboard-bar">
          <span>{mobile ? <Brand /> : "工作空间 / 行情总览"}</span>
          <Bell size={22} />
        </div>
        <div className="dashboard-inner">
          <div className="dash-title">
            <h2>行情总览</h2>
            <span>六家银行 · 人民币 / 克</span>
          </div>
          <BankRow mini={mobile} bankIndex={bankIndex} />
          <div className="dash-chart">
            <header>
              <span>
                <b className="bank-icon">{bank.short}</b>
                {bank.name}积存金
              </span>
              <em>京东</em>
              <Expand size={19} />
            </header>
            <div className="dash-prices">
              <div>
                <span>
                  买入价 <small>元/克</small>
                </span>
                <strong>{bank.price}</strong>
              </div>
              <div>
                <span>
                  卖出价 <small>元/克</small>
                </span>
                <strong>{(Number(bank.price) - 3.5).toFixed(2)}</strong>
              </div>
            </div>
            <div className="reference">
              <span>
                买入昨收 <b>773.50</b>
              </span>
              <span>
                日内涨跌{" "}
                <b className={bank.up ? "rise" : "fall"}>{bank.delta}</b>
              </span>
            </div>
            <div className="chart-tabs">
              <span>分时</span>
              <span>五日</span>
              <span>近一月</span>
              <span>
                更多 <ChevronDown size={15} />
              </span>
            </div>
            <LineChart
              width={mobile ? 278 : 780}
              height={mobile ? 194 : compact ? 110 : 200}
              detail={!mobile && !compact}
              progress={chartProgress}
              valueOffset={Number(bank.price) - 781.19}
            />
          </div>
        </div>
      </main>
    </div>
  );
}
function Hero({
  frame,
  coverReady = false,
}: {
  frame: number;
  coverReady?: boolean;
}) {
  const { fps } = useVideoConfig();
  const reveal = coverReady
    ? 1
    : spring({ frame, fps, config: { damping: 23, stiffness: 75 } });
  const opening = coverReady ? getOpeningState(frame) : undefined;
  // The full cover stays readable while live demonstration ticks begin immediately.
  const drift = coverReady
    ? interpolate(frame, [0, fps * 5], [0, 1], {
        extrapolateLeft: "clamp",
        extrapolateRight: "clamp",
      })
    : 0;
  return (
    <Shell scene={0}>
      <div
        className="hero-copy"
        style={{
          opacity: reveal,
          transform: `translateY(${(1 - reveal) * 28}px)`,
        }}
      >
        <span className="eyebrow">YOUR PERSONAL GOLD WORKSPACE</span>
        <h1>
          让金价，
          <br />
          留在<span>视线里。</span>
        </h1>
        <p>积存金行情，融入你的工作日常。</p>
        <div className="hero-tags">
          <span>六家银行</span>
          <span>桌面速览</span>
          <span>到价提醒</span>
        </div>
      </div>
      <div className="hero-orbit" />
      <div className="hero-price-echo">
        Au<span>79</span>
      </div>
      <div
        className="hero-peek"
        style={{
          opacity: reveal,
          transform: `translateY(${(1 - reveal) * 45 - drift * 6}px) rotate(${-3 + drift * 0.35}deg)`,
        }}
      >
        <Peek
          price={opening?.price}
          opening={opening}
          progress={
            coverReady
              ? 1
              : interpolate(frame, [8, 85], [0.05, 1], {
                  extrapolateLeft: "clamp",
                  extrapolateRight: "clamp",
                })
          }
        />
      </div>
      <div
        className="hero-taskbar"
        style={{
          opacity: coverReady
            ? 1
            : interpolate(frame, [30, 65], [0, 1], {
                extrapolateLeft: "clamp",
                extrapolateRight: "clamp",
              }),
        }}
      >
        <span className="object-caption">也可以，藏进任务栏。</span>
        <Taskbar opening={opening} />
      </div>
    </Shell>
  );
}
function Workspace({
  frame,
  animated = false,
}: {
  frame: number;
  animated?: boolean;
}) {
  const reveal = spring({ frame, fps: 30, config: { damping: 24 } });
  return (
    <Shell scene={1}>
      <div className="workspace-copy">
        <span className="eyebrow">ONE CLEAR VIEW</span>
        <h1>
          六家银行，
          <br />
          一处关注。
        </h1>
        <p>
          买入与卖出，清楚呈现。
          <br />
          价格与走势，随时掌握。
        </p>
        <div className="vertical-features">
          <span>
            <Check />
            买入 / 卖出双向报价
          </span>
          <span>
            <Check />
            默认 2 秒刷新
          </span>
          <span>
            <Check />
            无需登录银行账号
          </span>
        </div>
        <small>刷新间隔不等于来源报价更新频率</small>
      </div>
      <div
        className="workspace-window"
        style={{
          opacity: reveal,
          transform: `translateX(${(1 - reveal) * 70}px)`,
        }}
      >
        <div className="window-chrome">
          <span>
            <i />
            <i />
            <i />
          </span>
          <em>Aurum · 积存金工作台</em>
          <Expand size={15} />
        </div>
        <Dashboard
          bankIndex={animated && frame >= 115 && frame < 205 ? 1 : 0}
          chartProgress={interpolate(frame, [5, 80], [0.15, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          })}
        />
      </div>
    </Shell>
  );
}
function Modes({ frame, tour = false }: { frame: number; tour?: boolean }) {
  const modes = ["micro", "price", "dual", "chart"] as const;
  return (
    <Shell scene={2}>
      <Heading
        eyebrow="LESS SPACE. MORE FOCUS."
        title="四种速览，刚好适合你。"
        description="想看多少，由你决定。"
      />
      <div className="mode-columns">
        {modes.map((mode, i) => {
          const t = spring({
            frame: frame - i * 8,
            fps: 30,
            config: { damping: 24, stiffness: 100 },
          });
          return (
            <div
              className={
                "mode-column mode-column-" +
                mode +
                (tour && frame > 38 && frame < 275
                  ? i === Math.min(3, Math.floor((frame - 39) / 59))
                    ? " feature-focus"
                    : " feature-muted"
                  : "")
              }
              key={mode}
              style={{ opacity: t, transform: `translateY(${(1 - t) * 40}px)` }}
            >
              <span className="mode-number">0{i + 1}</span>
              <div className="mode-object">
                <Peek mode={mode} />
              </div>
              <div className="mode-caption">
                <h2>{["极简", "简洁", "双价", "走势"][i]}</h2>
                <p>
                  {
                    [
                      "一眼，只看价格。",
                      "价格、涨跌与提醒。",
                      "买入卖出，同时看。",
                      "当天波动，尽收眼底。",
                    ][i]
                  }
                </p>
              </div>
            </div>
          );
        })}
      </div>
    </Shell>
  );
}
function Calendar() {
  const offset = (new Date(Date.UTC(2026, 11, 1)).getUTCDay() + 6) % 7;
  return (
    <div className="calendar-card">
      <header>
        涨跌日历 <span>2026 年 12 月</span>
      </header>
      <div className="week">
        {["一", "二", "三", "四", "五", "六", "日"].map((d) => (
          <span key={d}>{d}</span>
        ))}
      </div>
      <div className="calendar-grid">
        {Array.from({ length: 35 }, (_, i) => {
          const day = i - offset + 1;
          return day < 1 || day > 31 ? (
            <div className="empty-day" key={i} />
          ) : (
            <div key={i} className={day % 4 === 0 ? "negative" : "positive"}>
              <span>{day}</span>
              <b>
                {day % 4 === 0 ? "−" : "+"}
                {(0.12 + day * 0.013).toFixed(2)}%
              </b>
            </div>
          );
        })}
      </div>
    </div>
  );
}
function Exploration({
  frame = 90,
  animated = false,
  light = true,
  cursorVisible = true,
}: {
  frame?: number;
  animated?: boolean;
  light?: boolean;
  cursorVisible?: boolean;
}) {
  const clamp = {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  } as const;
  const zoom = animated ? interpolate(frame, [125, 165], [0, 1], clamp) : 0;
  const pan = animated ? interpolate(frame, [206, 252], [0, 1], clamp) : 0;
  const first = zoom * 20 + pan * 12,
    last = 99 - zoom * 16 + pan * 12;
  const selected = animated
    ? interpolate(frame, [45, 120, 170, 205, 255], [48, 77, 68, 59, 84], clamp)
    : 77;

  return (
    <Shell scene={3} light={light}>
      <Heading
        eyebrow="FROM A GLANCE TO THE DETAILS"
        title="看见波动，读懂走势。"
        description="吸附读数 · 缩放平移 · 历史回看"
      />
      <div className="explore-chart">
        <header>
          <b>广发银行积存金</b>
          <span>
            分时 <i /> 买入价
          </span>
        </header>
        <div className="explore-summary">
          <strong>781.19</strong>
          <Delta />
          <span>元 / 克</span>
        </div>
        <LineChart
          width={1030}
          height={326}
          detail
          selectedIndex={selected}
          startIndex={first}
          endIndex={last}
          cursor={animated && cursorVisible}
          progress={animated ? interpolate(frame, [0, 40], [0.1, 1], clamp) : 1}
        />
        <div className="explore-bottom">
          <span>
            买入价 <i /> 昨收参考
          </span>
          <span>
            <Expand size={17} />
            {animated
              ? frame < 125
                ? "吸附查看点位"
                : frame < 206
                  ? "Ctrl＋滚轮缩放，聚焦区间"
                  : "拖拽平移，查看前后"
              : "鼠标与键盘 / 纯鼠标"}
          </span>
        </div>
      </div>
      <div className="explore-calendar">
        <Calendar />
        <div className="history-strip">
          <Clock3 size={24} />
          <div>
            <b>历史查询与导出</b>
            <span>价格记录，随时回看。</span>
          </div>
          <Download size={23} />
        </div>
      </div>
    </Shell>
  );
}
const FILM_NOTICE: DesktopNotice = {
  id: "promo-notice", eventId: "promo-event", title: "Aurum 金价提醒",
  message: "广发银行买入价已达到目标", bank: "广发银行", side: "buy",
  price: 781.19, target: 781, direction: "above", test: false,
};
const noop = () => {};
function Alerts({ frame, triggerFrame = 85 }: { frame: number; triggerFrame?: number }) {
  const active = frame >= triggerFrame;
  const expanded = frame >= triggerFrame + 50;
  const enter = spring({frame: frame - triggerFrame, fps:30, config:{damping:24,stiffness:110}});
  const cursor = interpolate(frame,[triggerFrame+25,triggerFrame+46],[0,1],{extrapolateLeft:"clamp",extrapolateRight:"clamp"});
  return <Shell scene={4}>
    <div className="alert-copy">
      <span className="eyebrow">SET IT. GET BACK TO WORK.</span>
      <h1>设好目标价，<br/>到价再关注。</h1>
      <p>不用一直盯盘。<br/>重要变化，让 Aurum 提醒你。</p>
      <div className="alert-state"><Bell size={35}/><span>监控中</span><span className="state-arrow">→</span><Bell unread size={35}/><span>1 条未读</span></div>
    </div>
    <div className="notice-stage-label">{!active?"01 · 设置提醒目标":expanded?"03 · 展开查看详情":"02 · 到价，弹出桌面提醒"}</div>
    {!active ? <div className="alert-rule-card">
      <div className="rule-card-title"><ReminderBell size={25}/><span>提醒规则</span><span className="monitoring-label">监控中</span></div>
      <div className="rule-bank">广发银行 <span>买入价</span></div>
      <div className="rule-condition"><span>高于或等于</span><strong>781.00<small>元/克</small></strong></div>
      <div className="rule-current">当前报价 <b>780.96</b><span>等待目标价</span></div>
    </div> : <div className="film-notice" style={{opacity:enter,transform:`translateY(${(1-enter)*16}px) scale(1.7)`}}>
      {expanded ? <DesktopNoticeCard notice={FILM_NOTICE} onClose={noop} onOpen={noop} onCollapse={noop}/> : <DesktopNoticeBanner notice={FILM_NOTICE} onClose={noop} onOpen={noop} onExpand={noop}/>}
    </div>}
    {active&&!expanded&&<MousePointer2 className="notice-demo-cursor" size={31} fill="#eef0f5" color="#101217" style={{left:1450-cursor*304,top:650-cursor*176,opacity:cursor}}/>}
    <div className="notice-stage-caption">{!active?"按银行与报价方向，设定目标价。":expanded?"同一条提醒，按需展开与收起。":"点击「查看详情」，了解目标与当前报价。"}</div>
    <div className="alert-surfaces"><span>主界面</span><span>悬浮窗</span><span>任务栏</span><span>桌面提醒</span></div>
    <p className="alert-note">桌面需保持程序运行；网页仅前台监控。</p>
  </Shell>;
}
function Everywhere({ frame = 0 }: { frame?: number }) {
  const analysis=frame>=78;
  const point=frame>=117;
  return (
    <Shell scene={5}>
      <Heading
        eyebrow="AT YOUR DESK. ON THE GO."
        title="电脑与手机，随时查看。"
      />
      <div className="device-desktop">
        <div className="window-chrome">
          <span>
            <i />
            <i />
            <i />
          </span>
          <em>Aurum Web</em>
          <Expand size={15} />
        </div>
        <Dashboard compact />
      </div>
      <div className="phone actual-phone">
        <div className="phone-notch" />
        <div className="actual-phone-screen"><Img src={staticFile(point?"mobile-analysis-point.png":analysis?"mobile-analysis.png":"mobile-overview.png")} /></div>
        {analysis&&!point&&<div className="phone-touch" style={{left:205,top:416,opacity:interpolate(frame,[90,106,115],[0,.8,0],{extrapolateLeft:"clamp",extrapolateRight:"clamp"})}}/>}
        <div className="home-bar" />
      </div>
      <div className="phone-feature-label">{point?"点击曲线，读数清楚呈现":analysis?"切换走势，查看当天波动":"双列总览，报价清楚易读"}</div>
      <div className="everywhere-cta">
        <span>Windows 桌面版</span>
        <i /> <span>电脑 / 手机网页</span>
        <b>woniu101.github.io/aurum</b>
      </div>
    </Shell>
  );
}

export function Scene({
  scene,
  still = false,
}: {
  scene: number;
  still?: boolean;
}) {
  const frame = useCurrentFrame();
  const f = still ? 90 : frame;
  if (scene === 0) return <Hero frame={f} />;
  if (scene === 1) return <Workspace frame={f} />;
  if (scene === 2) return <Modes frame={f} />;
  if (scene === 3) return <Exploration />;
  if (scene === 4) return <Alerts frame={f} />;
  return <Everywhere />;
}
export function Teaser() {
  const f = useCurrentFrame();
  return (
    <AbsoluteFill style={{ background: "#101217" }}>
      <Audio src={staticFile("ambient.wav")} volume={0.55} />
      {[0, 1, 2].map((scene) => (
        <Sequence key={scene} from={scene * 150} durationInFrames={150}>
          <Scene scene={scene} />
        </Sequence>
      ))}
      <AbsoluteFill
        style={{
          background: "#101217",
          opacity: interpolate(f, [0, 10, 440, 449], [1, 0, 0, 1], {
            extrapolateLeft: "clamp",
            extrapolateRight: "clamp",
          }),
          pointerEvents: "none",
        }}
      />
    </AbsoluteFill>
  );
}

export {
  Bell,
  Brand,
  Shell,
  Heading,
  Peek,
  Taskbar,
  Dashboard,
  Hero,
  Workspace,
  Modes,
  Exploration,
  Alerts,
  Everywhere,
};
