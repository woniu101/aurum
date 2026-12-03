import { execFileSync, spawnSync } from "node:child_process";
import { existsSync, readFileSync, statSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";
import { CAPTIONS, DURATION_SECONDS, FPS, TIMELINE } from "../src/timeline.ts";
const revision =
  process.argv.find((arg) => arg.startsWith("--revision="))?.slice(11) || "";
if (revision && !/^[a-zA-Z0-9-]{1,24}$/.test(revision))
  throw new Error("Invalid revision");
const base = "Aurum-Film-60s" + (revision ? "-" + revision : "");
let end = 0;
for (const segment of TIMELINE) {
  assert.equal(segment.start, end, "chapter gap or overlap");
  end += segment.seconds;
}
assert.equal(end, DURATION_SECONDS);
for (const [from, to] of CAPTIONS) {
  assert.ok(from >= 0 && to > from && to <= 60);
}
const result = [];
let openingPreview;
for (const suffix of ["", "-Web"]) {
  const file = `out/${base}${suffix}.mp4`;
  const probe = JSON.parse(
    execFileSync(
      process.env.AURUM_FFPROBE || "ffprobe",
      ["-v", "error", "-show_streams", "-show_format", "-of", "json", file],
      { encoding: "utf8" },
    ),
  );
  const video = probe.streams.find((s) => s.codec_type === "video");
  const audio = probe.streams.find((s) => s.codec_type === "audio");
  assert.equal(video.codec_name, "h264");
  assert.equal(video.width, 1920);
  assert.equal(video.height, 1080);
  assert.equal(video.r_frame_rate, "30/1");
  assert.equal(Number(video.nb_frames), DURATION_SECONDS * FPS);
  // Full-range 4:2:0 can be reported as yuvj420p by older FFprobe builds.
  assert.ok(
    (suffix ? ["yuv420p"] : ["yuv420p", "yuvj420p"]).includes(video.pix_fmt),
  );
  assert.equal(audio.codec_name, "aac");
  assert.ok(Math.abs(Number(probe.format.duration) - 60) < 0.15);
  if (suffix) {
    assert.ok(
      statSync(file).size < 10_000_000,
      "web version must stay below 10 MB",
    );
    const data = readFileSync(file);
    const atoms = [];
    let offset = 0;
    while (offset + 8 <= data.length) {
      const short = data.readUInt32BE(offset);
      const tag = data.toString("ascii", offset + 4, offset + 8);
      const size =
        short === 1
          ? Number(data.readBigUInt64BE(offset + 8))
          : short === 0
            ? data.length - offset
            : short;
      assert.ok(size >= 8);
      atoms.push(tag);
      offset += size;
    }
    assert.ok(
      atoms.indexOf("moov") >= 0 &&
        atoms.indexOf("moov") < atoms.indexOf("mdat"),
      "faststart must put metadata before media",
    );
    const openingFrame = (frame) =>
      execFileSync(process.env.AURUM_FFMPEG || "ffmpeg", [
        "-v", "error", "-i", file,
        "-vf", `select=eq(n\\,${frame}),scale=160:90`,
        "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
      ]);
    const first = openingFrame(0);
    const held = openingFrame(FPS - 1);
    const cover = execFileSync(process.env.AURUM_FFMPEG || "ffmpeg", [
      "-v", "error", "-i", "out/Aurum-Poster.png", "-vf", "scale=160:90",
      "-frames:v", "1", "-pix_fmt", "rgb24", "-f", "rawvideo", "-",
    ]);
    assert.equal(first.length, 160 * 90 * 3);
    assert.equal(held.length, first.length);
    assert.equal(cover.length, first.length);
    let visible = 0, change = 0, coverDifference = 0;
    for (let i = 0; i < first.length; i += 3) {
      if (Math.max(first[i], first[i + 1], first[i + 2]) > 80) visible++;
      for (let channel = 0; channel < 3; channel++) {
        change += Math.abs(first[i + channel] - held[i + channel]);
        coverDifference += Math.abs(first[i + channel] - cover[i + channel]);
      }
    }
    openingPreview = {
      visibleFraction: visible / (160 * 90),
      firstSecondMeanChange: change / first.length,
      coverMeanDifference: coverDifference / first.length,
    };
    assert.ok(openingPreview.visibleFraction > 0.025,
      "the encoded first frame must show the complete cover rather than a dark fade");
    assert.ok(openingPreview.coverMeanDifference < 4,
      "the encoded first frame must match the complete rendered cover");
    assert.ok(openingPreview.firstSecondMeanChange < 2,
      "the opening cover must remain stable for the first second");
    execFileSync(process.env.AURUM_FFMPEG || "ffmpeg", [
      "-v", "error", "-y", "-i", file, "-frames:v", "1",
      `out/${base}-FirstFrame.png`,
    ]);
  }
  result.push({
    file,
    bytes: statSync(file).size,
    frames: Number(video.nb_frames),
    fps: video.r_frame_rate,
    duration: Number(probe.format.duration),
    audio: audio.codec_name,
    pixelFormat: video.pix_fmt,
  });
}
const srt = readFileSync(`out/${base}.zh-CN.srt`, "utf8");
assert.equal((srt.match(/ --> /g) || []).length, CAPTIONS.length);
assert.ok(srt.includes("00:01:00,000"));
assert.ok(!srt.includes("\\n"));
for (const file of [
  "out/Aurum-Poster.png",
  `out/${base}.html`,
  `out/${base}.manifest.json`,
])
  assert.ok(existsSync(file));
const scan = spawnSync(
  process.env.AURUM_FFMPEG || "ffmpeg",
  [
    "-hide_banner",
    "-i",
    `out/${base}-Web.mp4`,
    "-vn",
    "-af",
    "volumedetect",
    "-f",
    "null",
    "-",
  ],
  { encoding: "utf8" },
);
assert.equal(scan.status, 0, "audio decode must succeed");
const meanDb = Number(scan.stderr.match(/mean_volume: ([\-\d.]+) dB/)?.[1]);
const peakDb = Number(scan.stderr.match(/max_volume: ([\-\d.]+) dB/)?.[1]);
assert.ok(
  Number.isFinite(meanDb) && meanDb > -25 && meanDb < -14,
  "music must be audible at the revised music-only level",
);
assert.ok(
  Number.isFinite(peakDb) && peakDb < -0.1,
  "audio must retain peak headroom",
);
const musicLevel = { meanDb, peakDb };
writeFileSync(
  `out/${base}.verification.json`,
  JSON.stringify(
    {
      passed: true,
      files: result,
      captionCues: CAPTIONS.length,
      chapters: TIMELINE.length,
      musicLevel,
      openingPreview,
    },
    null,
    2,
  ),
);
console.log(
  JSON.stringify(
    {
      passed: true,
      files: result,
      captionCues: CAPTIONS.length,
      chapters: TIMELINE.length,
      musicLevel,
      openingPreview,
    },
    null,
    2,
  ),
);
