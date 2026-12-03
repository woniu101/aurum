// Deterministic demonstration ticks shared by the chart, quote and native assets.
export const DEMO_SERIES = Array.from({ length: 100 }, (_, i) =>
  773 + i * 0.075 + Math.sin(i * 0.19) * 1.4 + Math.sin(i * 0.8) * 0.47 -
  Math.exp(-Math.pow((i - 33) / 10, 2)) * 4.8,
);
DEMO_SERIES[99] = 781.19;
const TICKS = [781.19, 781.34, 781.27, 781.44, 781.31, 781.51, 781.42];
const INTERVAL = 24; // 0.8 seconds at 30 fps.
const PREVIOUS_CLOSE = 773.53;
export const openingTaskbarFile = (price: string) =>
  `taskbar-hero-${price.replace(".", "-")}.png`;

export function getOpeningState(frame: number) {
  const time = Math.max(0, Math.min(161, frame));
  const index = Math.min(TICKS.length - 1, Math.floor(time / INTERVAL));
  const phase = (time % INTERVAL) / INTERVAL;
  const blend = Math.min(1, (time % INTERVAL) / 8);
  const eased = blend * blend * (3 - 2 * blend);
  const price = (index === 0 ? TICKS[0] :
    TICKS[index - 1] + (TICKS[index] - TICKS[index - 1]) * eased).toFixed(2);
  const value = Number(price);
  const history = [...DEMO_SERIES, ...TICKS.slice(1, index), value, value];
  // Keep 100 visible points. The provisional flat tail lets the full curve
  // move smoothly even between ticks, without inventing a second quote.
  if (index === 0) history.splice(100, history.length - 100, value);
  const offset = index + phase;
  const curve = Array.from({ length: 100 }, (_, i) => {
    const p = offset + i, left = Math.floor(p), mix = p - left;
    const a = history[Math.min(left, history.length - 1)];
    const b = history[Math.min(left + 1, history.length - 1)];
    return a + (b - a) * mix;
  });
  const change = (value / PREVIOUS_CLOSE - 1) * 100;
  const seconds = 8 + Math.floor(time / 30);
  return {
    price,
    change: `${change >= 0 ? "+" : "−"}${Math.abs(change).toFixed(2)}%`,
    curve,
    low: Math.min(...DEMO_SERIES).toFixed(2),
    high: Math.max(...history).toFixed(2),
    clock: `20:36:${String(seconds).padStart(2, "0")}`,
    pulse: (Math.sin(time / 30 * Math.PI * 2 / 1.4) + 1) / 2,
  };
}
export type OpeningState = ReturnType<typeof getOpeningState>;
