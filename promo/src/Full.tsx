import {
  AbsoluteFill,
  Audio,
  Sequence,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
} from "remotion";
import {
  Check,
  Download,
  ExternalLink,
  LockKeyholeOpen,
  MousePointer2,
  Moon,
  Sun,
} from "lucide-react";
import {
  Bell,
  Brand,
  Shell,
  Peek,
  Taskbar,
  Hero,
  Modes,
  Workspace,
  Exploration,
  Alerts,
  Everywhere,
} from "./Scenes";
import { FPS, TIMELINE, type FilmSegment } from "./timeline";
import "./full.css";

const ease = (frame: number, from: number, to: number) =>
  interpolate(frame, [from, to], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

function Desktop({ frame }: { frame: number }) {
  const placement = ease(frame, 26, 73);
  const focus = ease(frame, 100, 128);
  return (
    <Shell scene={0}>
      <div className="desk-copy">
        <span className="eyebrow">FOCUS ON WHAT YOU DO.</span>
        <h1>
          在忙，
          <br />
          也能瞄一眼。
        </h1>
        <p>
          置顶速览，轻轻放在一旁。
          <br />
          原生任务栏，让金价融入桌面。
        </p>
        <div className="desk-feature">
          <LockKeyholeOpen size={25} />
          <span>解锁拖动，锁定位置</span>
        </div>
        <div className="desk-feature">
          <Check size={25} />
          <span>小空间，也能看清楚</span>
        </div>
        <small>任务栏嵌入支持 Windows 10 主屏标准水平任务栏</small>
      </div>
      <div className="work-desktop">
        <div className="work-top">
          <span>工作记录</span>
          <span>今日安排 / 迭代计划</span>
        </div>
        <div className="work-document">
          <span className="document-label">PROJECT NOTES</span>
          <h2>把注意力，留给重要的事。</h2>
          <p>梳理目标，做好今天的计划。</p>
          <div className="document-items">
            {["整理需求与优先级", "完成方案与交付", "记录进展，安排下一步"].map(
              (text, i) => (
                <div key={text}>
                  <span className={frame > 105 + i * 34 ? "done" : ""}>
                    {frame > 105 + i * 34 && <Check size={15} />}
                  </span>
                  {text}
                </div>
              ),
            )}
          </div>
          <div className="document-line" />
          <div className="document-line short" />
        </div>
        <div
          className="desk-peek"
          style={{
            transform: `translate(${(1 - placement) * -118}px,${(1 - placement) * -28}px)`,
            opacity: ease(frame, 6, 28),
          }}
        >
          <Peek mode="price" locked={frame >= 80} />
        </div>
        <MousePointer2
          className="desk-cursor"
          size={30}
          fill="#eef0f5"
          color="#101217"
          style={{
            left: 711 + (1 - placement) * -118,
            top: 139 + (1 - placement) * -28,
            opacity: 1 - ease(frame, 75, 85),
          }}
        />
        <div className="desk-native">
          <Taskbar />
        </div>
      </div>
      <div
        className="taskbar-closeup"
        style={{
          opacity: focus,
          transform: `translateY(${(1 - focus) * 20}px)`,
        }}
      >
        <span>
          无需切换窗口。
          <br />
          价格，就在这里。
        </span>
        <Taskbar />
      </div>
    </Shell>
  );
}

function AlertJourney({ frame }: { frame: number }) {
  const sync = ease(frame, 205, 217);
  return (
    <>
      <Alerts frame={frame} triggerFrame={85} />
      <div
        className="alert-sync"
        style={{ opacity: sync, transform: `translateY(${(1 - sync) * 12}px)` }}
      >
        <h2>一次提醒，多处可见。</h2>
        <p>同一组铃铛，同一条未读。</p>
        <span className="sync-label">主界面</span>
        <div className="sync-main">
          <Brand />
          <span>行情总览</span>
          <span className="sync-notification">
            <Bell unread size={29} />
          </span>
        </div>
        <div className="sync-peek-label">金价速览</div>
        <div className="sync-peek">
          <Peek mode="price" unread />
        </div>
        <div className="sync-taskbar-label">原生任务栏</div>
        <div className="sync-taskbar">
          <Taskbar unread />
        </div>
        <small>桌面需保持程序运行；网页仅前台监控。</small>
      </div>
    </>
  );
}

function Outro({ frame }: { frame: number }) {
  const enter = spring({
    frame,
    fps: FPS,
    config: { damping: 24, stiffness: 90 },
  });
  return (
    <AbsoluteFill className="film outro">
      <div className="outro-glow" />
      <div
        className="outro-content"
        style={{
          opacity: enter,
          transform: `translateY(${(1 - enter) * 22}px)`,
        }}
      >
        <Brand large />
        <h1>让金价，留在视线里。</h1>
        <p>你的积存金工作台</p>
        <div className="outro-actions">
          <span>
            <Download size={25} />
            下载桌面版
          </span>
          <span>
            <ExternalLink size={25} />
            在线体验
          </span>
        </div>
        <div className="outro-url">woniu101.github.io/aurum</div>
        <div className="outro-repo">github.com/woniu101/aurum</div>
      </div>
      <div className="outro-small">画面行情为演示数据 · 实际报价以来源为准</div>
    </AbsoluteFill>
  );
}

function AnimatedDevices({ frame }: { frame: number }) {
  return (
    <div
      className="device-motion"
      style={{
        transform: `translateY(${(1 - ease(frame, 0, 35)) * 18}px)`,
        opacity: ease(frame, 0, 18),
      }}
    >
      <Everywhere frame={frame} />
    </div>
  );
}

function ThemedExploration({ frame }: { frame: number }) {
  const mix = ease(frame, 32, 48);
  const chartFrame = Math.max(90, frame + 8);
  const visible = 1 - ease(frame, 112, 132);
  const travel = ease(frame, 8, 28);
  return (
    <AbsoluteFill>
      <AbsoluteFill>
        <Exploration
          frame={chartFrame}
          animated
          light={false}
          cursorVisible={frame >= 82}
        />
      </AbsoluteFill>
      <AbsoluteFill style={{ opacity: mix }}>
        <Exploration
          frame={chartFrame}
          animated
          light
          cursorVisible={frame >= 82}
        />
      </AbsoluteFill>
      <div
        className={"theme-cue " + (mix > 0.5 ? "is-light" : "")}
        style={{ opacity: visible }}
      >
        <span>深浅主题，随心切换</span>
        <div className="theme-options">
          <div className={frame < 32 ? "active" : ""}>
            <Moon size={23} />
            深色
          </div>
          <div className={frame >= 32 ? "active" : ""}>
            <Sun size={23} />
            浅色
          </div>
        </div>
        <MousePointer2
          size={28}
          fill="#eef0f5"
          color="#657186"
          className="theme-pointer"
          style={{
            left: 145 + travel * 60,
            top: 116 - travel * 42,
            opacity: 1 - ease(frame, 55, 70),
          }}
        />
        <i
          className="theme-click"
          style={{
            opacity: interpolate(frame, [30, 33, 45], [0, 0.8, 0], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
            }),
            transform: `scale(${0.5 + ease(frame, 30, 45) * 0.9})`,
          }}
        />
      </div>
    </AbsoluteFill>
  );
}

function FilmLayer({ segment }: { segment: FilmSegment }) {
  const frame = useCurrentFrame();
  const content =
    segment.id === "hero" ? (
      <Hero frame={frame} coverReady />
    ) : segment.id === "desk" ? (
      <Desktop frame={frame} />
    ) : segment.id === "modes" ? (
      <Modes frame={frame} tour />
    ) : segment.id === "market" ? (
      <Workspace frame={frame} animated />
    ) : segment.id === "explore" ? (
      <ThemedExploration frame={frame} />
    ) : segment.id === "alerts" ? (
      <AlertJourney frame={frame} />
    ) : segment.id === "devices" ? (
      <AnimatedDevices frame={frame} />
    ) : (
      <Outro frame={frame} />
    );
  return (
    <AbsoluteFill
      className={
        "film-layer " +
        (segment.id === "explore" && frame >= 40 ? "light-layer" : "")
      }
      style={{ opacity: segment.id === "hero" ? 1 : ease(frame, 0, 12) }}
    >
      {content}
      {segment.id !== "outro" && (
        <div className="feature-footer">
          <span>{segment.chapter}</span>
          <div className="feature-progress">
            {TIMELINE.slice(0, -1).map((s) => (
              <i
                key={s.id}
                className={s.id === segment.id ? "active" : ""}
                style={{ width: s.seconds * 4 }}
              />
            ))}
          </div>
          <span>AURUM / 积存金工作台</span>
        </div>
      )}
    </AbsoluteFill>
  );
}

export function FullFilm() {
  return (
    <AbsoluteFill className="feature-film" style={{ background: "#101217" }}>
      <Audio src={staticFile("ambient-full.wav")} volume={1} />
      {TIMELINE.map((segment) => (
        <Sequence
          key={segment.id}
          from={segment.start * FPS}
          durationInFrames={Math.min(
            segment.seconds * FPS + 12,
            (60 - segment.start) * FPS,
          )}
        >
          <FilmLayer segment={segment} />
        </Sequence>
      ))}
    </AbsoluteFill>
  );
}
