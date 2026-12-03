// Original upbeat instrumental: major-key plucks, rounded keys and soft percussion.
// Deterministic synthesis only; no third-party music or sampled instruments.
import { mkdirSync, writeFileSync, unlinkSync } from "node:fs";
import { execFileSync } from "node:child_process";
const RATE = 48000,
  BPM = 104,
  BEAT = 60 / BPM;
const CHORDS = [
  [293.6648, 369.9944, 440, 493.8833], // D6
  [195.9977, 246.9417, 293.6648, 329.6276], // G6
  [220, 277.1826, 329.6276, 369.9944], // A6
  [293.6648, 369.9944, 440, 587.3295], // D
];
function score(seconds, name) {
  const length = Math.round(seconds * RATE),
    left = new Float32Array(length),
    right = new Float32Array(length);
  function add(start, duration, pan, voice) {
    const first = Math.max(0, Math.round(start * RATE)),
      last = Math.min(length, Math.round((start + duration) * RATE));
    const gl = Math.sqrt((1 - pan) / 2),
      gr = Math.sqrt((1 + pan) / 2);
    for (let i = first; i < last; i++) {
      const t = (i - first) / RATE,
        v = voice(t);
      left[i] += v * gl;
      right[i] += v * gr;
    }
  }
  function note(start, freq, duration, gain, pan, kind = "keys") {
    add(start, duration, pan, (t) => {
      const p = 2 * Math.PI * freq * t,
        attack = Math.min(1, t / 0.006),
        release = Math.min(1, (duration - t) / 0.06);
      const v =
        kind === "wood"
          ? Math.sin(p) * Math.exp(-t * 5.8) +
            0.16 * Math.sin(p * 3.99) * Math.exp(-t * 12) +
            0.025 * Math.sin(p * 9.99) * Math.exp(-t * 20)
          : (Math.sin(p) +
              0.27 * Math.sin(p * 2) * Math.exp(-t * 5) +
              0.095 * Math.sin(p * 3) * Math.exp(-t * 8)) *
            Math.exp(-t * 4.2);
      return v * gain * attack * release;
    });
  }
  let rng = 20261203;
  const noise = () => {
    rng = (Math.imul(rng, 1664525) + 1013904223) >>> 0;
    return rng / 2147483648 - 1;
  };
  const bars = Math.ceil(seconds / (4 * BEAT));
  for (let bar = 0; bar < bars; bar++) {
    const start = bar * 4 * BEAT,
      chord = CHORDS[bar % 4];
    // Light eighth-note accompaniment with a small human-feel offset.
    const order = [0, 2, 1, 2, 3, 2, 1, 2];
    for (let k = 0; k < 8; k++)
      note(
        start + (k * BEAT) / 2 + (k % 2 ? 0.014 : 0),
        chord[order[k]],
        0.76,
        k % 2 ? 0.061 : 0.078,
        k % 2 ? 0.3 : -0.3,
        "keys",
      );
    // A sparse, higher-register wooden melody avoids a heavy sustained pad.
    const melody = [chord[2], chord[1] * 2, chord[3], chord[0] * 2];
    for (let k = 0; k < 4; k++)
      if ((bar + k) % 3 !== 1)
        note(
          start + k * BEAT + 0.04,
          melody[k],
          0.85,
          0.067,
          k % 2 ? -0.15 : 0.15,
          "wood",
        );
    // Rounded, mid-bass notes support the downbeats without a sub-bass drone.
    for (const beat of [0, 2])
      note(start + beat * BEAT, chord[0] / 2, 0.35, 0.115, 0, "keys");
    for (let beat = 0; beat < 4; beat++) {
      if (beat % 2 === 0)
        add(
          start + beat * BEAT,
          0.16,
          0,
          (t) =>
            Math.sin(2 * Math.PI * (65 * t + 2.3 * (1 - Math.exp(-t * 25)))) *
            0.13 *
            Math.exp(-t * 29) *
            Math.min(t / 0.003, 1),
        );
      else
        add(
          start + beat * BEAT,
          0.1,
          0.06,
          (t) =>
            (noise() * 0.7 + Math.sin(2 * Math.PI * 185 * t) * 0.3) *
            0.035 *
            Math.exp(-t * 43) *
            Math.min(t / 0.002, 1),
        );
      for (const off of [0, 0.5])
        add(
          start + (beat + off) * BEAT,
          0.045,
          off ? 0.45 : -0.3,
          (t) => noise() * 0.012 * Math.exp(-t * 100) * Math.min(t / 0.002, 1),
        );
    }
  }
  // A short chime accompanies the same demonstrated threshold event as before.
  if (seconds > 46) {
    note(44.84, 783.991, 0.55, 0.1, 0, "wood");
    note(45.02, 1046.502, 0.65, 0.085, 0.1, "wood");
  }
  // Short stereo reflections give the plucked tones some air.
  for (let i = length - 1; i >= 0; i--) {
    for (const [delay, gain] of [
      [0.113, 0.1],
      [0.231, 0.065],
      [0.353, 0.035],
    ]) {
      const from = i - Math.round(delay * RATE);
      if (from >= 0) {
        left[i] += right[from] * gain;
        right[i] += left[from] * gain;
      }
    }
  }
  const pcm = Buffer.alloc(length * 4);
  for (let i = 0; i < length; i++) {
    const t = i / RATE,
      fade = Math.min(1, t / 0.28, (seconds - t) / 1.35);
    pcm.writeInt16LE(
      Math.round(Math.max(-0.98, Math.min(0.98, left[i] * fade)) * 32767),
      i * 4,
    );
    pcm.writeInt16LE(
      Math.round(Math.max(-0.98, Math.min(0.98, right[i] * fade)) * 32767),
      i * 4 + 2,
    );
  }
  const header = Buffer.alloc(44);
  header.write("RIFF");
  header.writeUInt32LE(36 + pcm.length, 4);
  header.write("WAVEfmt ", 8);
  header.writeUInt32LE(16, 16);
  header.writeUInt16LE(1, 20);
  header.writeUInt16LE(2, 22);
  header.writeUInt32LE(RATE, 24);
  header.writeUInt32LE(RATE * 4, 28);
  header.writeUInt16LE(4, 32);
  header.writeUInt16LE(16, 34);
  header.write("data", 36);
  header.writeUInt32LE(pcm.length, 40);
  mkdirSync("public", { recursive: true });
  mkdirSync("out", { recursive: true });
  const raw = "public/" + name.replace(".wav", "-raw.wav"),
    target = "public/" + name;
  writeFileSync(raw, Buffer.concat([header, pcm]));
  // A stable, audible music-only level with peak headroom for AAC encoding.
  execFileSync(
    process.env.AURUM_FFMPEG || "ffmpeg",
    [
      "-hide_banner",
      "-y",
      "-i",
      raw,
      "-af",
      "loudnorm=I=-18:TP=-1.5:LRA=7:print_format=json",
      "-ar",
      String(RATE),
      "-ac",
      "2",
      "-c:a",
      "pcm_s16le",
      target,
    ],
    { encoding: "utf8", stdio: ["ignore", "ignore", "pipe"] },
  );
  unlinkSync(raw);
}
score(15, "ambient.wav");
score(60, "ambient-full.wav");
console.log(
  "Original upbeat score ready: 104 BPM, major-key, normalized music level",
);
