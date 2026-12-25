import { SHOTS, clock } from "./timeline.js";
// The score, made in the browser: one low pulse per lap of the loop. It starts at shot 3, stops dead as
// the tether comes down, returns, and becomes a full rhythm by shot 8. schedule() can start from any time, so scrubbing works.
// All times are [shot, seconds on that shot's own clock], so the score moves with the picture when the timeline changes.
const T = Object.fromEntries(SHOTS.map((s) => [s.id, clock(s.id)]));
const BEATS = [
  ...[["s03", 0.59, 0.55], ["s03", 2.18, 0.55], ["s03", 3.76, 0.55], ["s03", 4.95, 0.5], ["s03", 5.93, 0.5], ["s03", 6.98, 0.6], ["s03", 7.97, 0.7], ["s03", 8.96, 0.8], ["s04", 3.45, 1], ["s04", 5.09, 0.6], ["s04", 6.75, 0.6], ["s04", 8.3, 0.7], ["s04", 9.28, 1], ["s04", 12.2, 0.9], ["s05", 0.4, 0.4], ["s05", 2.2, 0.4], ["s06", 0.0, 0.85], ["s06", 0.9, 0.85], ["s06", 1.7, 0.85], ["s06", 2.4, 0.85], ["s06", 3.0, 0.85], ["s06", 3.5, 0.85], ["s06", 3.91, 0.85], ["s07", 0.0, 0.7], ["s07", 1.2, 0.7], ["s07", 2.4, 0.7], ["s07", 3.4, 0.8], ["s07", 4.4, 0.9], ["s07", 5.2, 0.9]],
  ...Array.from({ length: 14 }, (_, i) => ["s08", i * 0.5, 0.8 + i * 0.015]),
  ...Array.from({ length: 10 }, (_, i) => ["s09", 0.6 + i * 0.54, 0.9]),
  ["s10", 1.7, 0.9], ["s10", 3, 0.7], ["s10", 4.3, 0.5], ["s10", 5.3, 0.3],
].map(([s, t, v]) => [T[s](t), v]);
// [from, to, root note in Hz, loudness]: slow chords, silent for the tether's last drop to the ground and for nightfall.
const PADS = [["s01", 0.2, "s01", 5.0, 55, 0.8], ["s02", 0.0, "s02", 5.0, 49, 0.7], ["s03", 0.0, "s03", 5.16, 55, 0.7], ["s03", 4.95, "s03", 10.22, 58.3, 0.7], ["s04", 3.35, "s04", 11.68, 65.4, 0.8], ["s05", 0.0, "s05", 4.0, 82.4, 0.6], ["s06", 0.0, "s06", 4.3, 41.2, 0.7], ["s06", 4.3, "s06", 6.58, 98, 0.7], ["s07", 0.0, "s07", 6.0, 55, 0.6], ["s08", 0.0, "s08", 7.0, 65.4, 0.8], ["s09", 0.0, "s09", 6.39, 73.4, 0.9], ["s10", 1.7, "s10", 5.9, 55, 0.8]].map(([a, t, b, u, ...x]) => [T[a](t), T[b](u), ...x]);
// Filtered noise: [from, to, low Hz, high Hz, loudness]. Rocket, landing, aerobraking. All are heard from inside or on Earth.
const RUSH = [["s03", 0.0, "s03", 1.98, 380, 90, 0.7], ["s03", 6.7, "s03", 8.79, 90, 480, 0.7], ["s01", 0.0, "s01", 2.6, 420, 90, 2.2], ["s02", 0.0, "s02", 3.25, 160, 420, 1.1], ["s04", 3.35, "s04", 6.9, 120, 900, 0.25], ["s06", 0.8, "s06", 4.38, 180, 1100, 1.2], ["s09", 0.0, "s09", 2.0, 200, 1500, 0.3]].map(([a, t, b, u, ...x]) => [T[a](t), T[b](u), ...x]);

export function schedule(ctx, out, from) {
  const t0 = ctx.currentTime + 0.05 - from, live = [];
  const env = (g, a, b, v, up, down) => { const s = Math.max(a, from), top = s > a + up ? v : v * Math.max(0, (s - a) / up); g.gain.setValueAtTime(Math.max(1e-4, top), t0 + s); if (a + up > s) g.gain.linearRampToValueAtTime(v, t0 + a + up); g.gain.setValueAtTime(v, t0 + Math.max(s, a + up, b - down)); g.gain.linearRampToValueAtTime(1e-4, t0 + b); };
  const node = (n, a, b) => { n.start(t0 + Math.max(a, from)); n.stop(t0 + b); live.push(n); };
  for (const [t, v] of BEATS) if (t >= from) {
    const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(118, t0 + t); o.frequency.exponentialRampToValueAtTime(43, t0 + t + 0.16);
    g.gain.setValueAtTime(1e-4, t0 + t); g.gain.linearRampToValueAtTime(0.85 * v, t0 + t + 0.008); g.gain.exponentialRampToValueAtTime(1e-3, t0 + t + 0.75); o.connect(g).connect(out); node(o, t, t + 0.8);
    // A knock an octave or two up, so small speakers carry the pulse too.
    const h = ctx.createOscillator(), e = ctx.createGain(); h.type = "triangle"; h.frequency.setValueAtTime(330, t0 + t); h.frequency.exponentialRampToValueAtTime(130, t0 + t + 0.1);
    e.gain.setValueAtTime(1e-4, t0 + t); e.gain.linearRampToValueAtTime(0.22 * v, t0 + t + 0.005); e.gain.exponentialRampToValueAtTime(1e-3, t0 + t + 0.22); h.connect(e).connect(out); node(h, t, t + 0.25);
  }
  for (const [a, b, root, v] of PADS) if (b > from + 0.7) for (const [k, w] of [[1, 1], [1.5, 0.5], [2, 0.5], [2.5, 0.22], [3, 0.2]]) for (const d of [-4, 4]) {
    const o = ctx.createOscillator(), g = ctx.createGain(), f = ctx.createBiquadFilter(); o.type = "sawtooth"; o.frequency.value = root * k; o.detune.value = d; f.type = "lowpass"; f.frequency.value = 420 + 500 * v; env(g, a, b, 0.075 * v * w, 0.6, 0.6); o.connect(f).connect(g).connect(out); node(o, a, b);
  }
  const len = ctx.sampleRate * 2, buf = ctx.createBuffer(1, len, ctx.sampleRate), x = buf.getChannelData(0); let s = 1; for (let i = 0; i < len; i++) { s = (Math.imul(s, 1103515245) + 12345) & 0x7fffffff; x[i] = s / 0x3fffffff - 1; }
  for (const [a, b, lo, hi, v] of RUSH) if (b > from + 0.5) {
    const n = ctx.createBufferSource(), g = ctx.createGain(), f = ctx.createBiquadFilter(), at = Math.max(a, from), mid = lo * (hi / lo) ** ((at - a) / (b - a)); n.buffer = buf; n.loop = true; f.type = "lowpass"; f.frequency.setValueAtTime(mid, t0 + at); f.frequency.exponentialRampToValueAtTime(hi, t0 + b); env(g, a, b, 0.35 * v, 0.35, 0.4); n.connect(f).connect(g).connect(out); node(n, a, b);
  }
  return () => live.forEach((n) => { try { n.stop(); } catch {} });
}
