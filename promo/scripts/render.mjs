import { bundle } from "@remotion/bundler";
import {
  getCompositions,
  openBrowser,
  renderMedia,
  renderStill,
} from "@remotion/renderer";
import { copyFileSync, existsSync, mkdirSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { CAPTIONS, DURATION_SECONDS, FPS, TIMELINE } from "../src/timeline.ts";
import { getOpeningState, openingTaskbarFile } from "../src/opening.ts";

const root = path.resolve(fileURLToPath(new URL("..", import.meta.url)));
process.chdir(root);
mkdirSync("public", { recursive: true });
mkdirSync("out", { recursive: true });
execFileSync(process.execPath, ["scripts/audio.mjs"], { stdio: "inherit" });
copyFileSync("../public/favicon.svg", "public/aurum-logo.svg");
for (const [source, target] of [
  ["taskbar-dark-192-0.png", "taskbar-empty.png"],
  ["taskbar-dark-192-1.png", "taskbar-unread.png"],
]) {
  const asset = path.resolve("../.qa/taskbar-b-native", source);
  if (!existsSync(asset))
    throw new Error(
      "Native taskbar preview missing. Run the documented taskbar render test first.",
    );
  copyFileSync(asset, path.join("public", target));
}
const openingQuotes = new Map();
for (let frame = 0; frame < 162; frame++) {
  const quote = getOpeningState(frame);
  openingQuotes.set(quote.price, {
    price: quote.price, change: quote.change, file: openingTaskbarFile(quote.price),
  });
}
writeFileSync("out/opening-quotes.json", JSON.stringify([...openingQuotes.values()]));
execFileSync("cargo", [
  "run", "--manifest-path", "native-taskbar/Cargo.toml", "--locked",
  "--target-dir", "../src-tauri/target", "--",
  path.resolve("out/opening-quotes.json"), path.resolve("public"),
], { stdio: "inherit" });
const serveUrl = await bundle({
  entryPoint: path.resolve("src/index.ts"),
  publicDir: path.resolve("public"),
  webpackOverride: (config) => ({
    ...config,
    resolve: {
      ...config.resolve,
      alias: {
        ...config.resolve?.alias,
        react: path.resolve("node_modules/react"),
        "react-dom": path.resolve("node_modules/react-dom"),
      },
    },
  }),
});
const browserExecutable =
  process.env.AURUM_CHROME ||
  [
    "C:/Program Files/Google/Chrome/Application/chrome.exe",
    "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
  ].find(existsSync);
const browser = await openBrowser("chrome", {
  browserExecutable,
  chromiumOptions: { headless: true },
  logLevel: "error",
});
const teaser = process.argv.includes("--teaser");
const id = teaser ? "AurumTeaser" : "AurumFilm";
const revision =
  process.argv.find((arg) => arg.startsWith("--revision="))?.slice(11) || "";
if (revision && !/^[a-zA-Z0-9-]{1,24}$/.test(revision))
  throw new Error("Invalid revision");
const base =
  (teaser ? "Aurum-Teaser-15s" : "Aurum-Film-60s") +
  (revision ? "-" + revision : "");
try {
  const compositions = await getCompositions(serveUrl, {
    puppeteerInstance: browser,
  });
  const composition = compositions.find((c) => c.id === id);
  if (!composition) throw new Error("Missing composition " + id);
  if (process.argv.includes("--proofs")) {
    const frames = [0, 12, 29, 270, 570, 810, 1012, 1135, 1310, 1365, 1400, 1485, 1575, 1640, 1675, 1765];
    const selected=process.argv.find(arg=>arg.startsWith("--frames="))?.slice(9);
    const proofFrames=selected?selected.split(",").map(Number):frames;
    if(proofFrames.some(f=>!Number.isInteger(f)||f<0||f>=composition.durationInFrames))throw Error("Invalid proof frame");
    for (const frame of proofFrames.filter(
      (f) => f < composition.durationInFrames,
    )) {
      await renderStill({
        serveUrl,
        composition,
        frame,
        output: path.resolve(
          `out/Film-Proof-${String(frame).padStart(4, "0")}.png`,
        ),
        puppeteerInstance: browser,
        imageFormat: "png",
        logLevel: "error",
      });
      console.log(`Film proof ${frame}/${composition.durationInFrames}`);
    }
  } else {
    for (let i = 1; i <= 6; i++) {
      const still = compositions.find((c) => c.id === "Keyframe" + i);
      await renderStill({
        serveUrl,
        composition: still,
        output: path.resolve(`out/Aurum-Keyframe-0${i}.png`),
        frame: 90,
        puppeteerInstance: browser,
        imageFormat: "png",
        logLevel: "error",
      });
      console.log(`Keyframe ${i}/6 ready`);
    }
    if (!process.argv.includes("--stills-only")) {
      let last = -1;
      await renderMedia({
        serveUrl,
        composition,
        outputLocation: path.resolve(`out/${base}.mp4`),
        codec: "h264",
        crf: 18,
        pixelFormat: "yuv420p",
        puppeteerInstance: browser,
        concurrency: 3,
        logLevel: "error",
        licenseKey: "free-license",
        metadata: {
          title: "Aurum · 让金价，留在视线里。",
          comment: "Demonstration data. Not live market prices.",
        },
        onProgress: ({ progress }) => {
          const step = Math.floor(progress * 20);
          if (step !== last) {
            last = step;
            console.log(`${id} ${Math.min(step * 5, 100)}%`);
          }
        },
      });
      if (!teaser) {
        const stamp = (seconds) => {
          const ms = Math.round(seconds * 1000);
          return `${String(Math.floor(ms / 3600000)).padStart(2, "0")}:${String(Math.floor(ms / 60000) % 60).padStart(2, "0")}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")},${String(ms % 1000).padStart(3, "0")}`;
        };
        writeFileSync(
          `out/${base}.zh-CN.srt`,
          CAPTIONS.map(
            ([from, to, text], i) =>
              `${i + 1}\n${stamp(from)} --> ${stamp(to)}\n${text}\n`,
          ).join("\n"),
        );
        // Use the actual encoded composition's first frame as its cover.
        await renderStill({
          serveUrl,
          composition,
          frame: 0,
          output: path.resolve("out/Aurum-Poster.png"),
          puppeteerInstance: browser,
          imageFormat: "png",
          logLevel: "error",
        });
        console.log("Preparing web-optimized H.264 version");
        execFileSync(
          process.env.AURUM_FFMPEG || "ffmpeg",
          [
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-i",
            `out/${base}.mp4`,
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "22",
            "-maxrate",
            "1100k",
            "-bufsize",
            "2200k",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-movflags",
            "+faststart",
            `out/${base}-Web.mp4`,
          ],
          { stdio: "inherit" },
        );
        writeFileSync(
          `out/${base}.html`,
          `<!doctype html><html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Aurum 宣传片</title><style>body{margin:0;background:#101217;color:#eef0f5;font:17px "Segoe UI","Microsoft YaHei",sans-serif;padding:32px}main{max-width:1200px;margin:auto}h1{font-size:27px}p{color:#a4adbc}video{width:100%;border-radius:14px;border:1px solid #d6b47844;background:#101217}a{color:#d6b478}</style><main><h1>Aurum · 让金价，留在视线里。</h1><p>60 秒完整宣传片 · 演示数据 · 非实时报价</p><video controls playsinline preload="metadata" poster="Aurum-Poster.png" src="${base}-Web.mp4"></video><p><a href="${base}.mp4" download>下载高质量版本</a> · <a href="${base}-Web.mp4" download>下载网页版本</a> · <a href="${base}.zh-CN.srt" download>中文字幕</a></p></main></html>`,
        );
      }
      writeFileSync(
        `out/${base}.manifest.json`,
        JSON.stringify(
          {
            width: 1920,
            height: 1080,
            fps: FPS,
            durationSeconds: teaser ? 15 : DURATION_SECONDS,
            frames: composition.durationInFrames,
            demoData: true,
            video: `${base}.mp4`,
            webVideo: teaser ? null : `${base}-Web.mp4`,
            chapters: teaser ? null : TIMELINE,
          },
          null,
          2,
        ),
      );
    }
  }
} finally {
  await browser.close({ silent: true });
}
