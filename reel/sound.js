// The score, made in the browser: one low pulse per lap of the loop. It starts at shot 3, stops dead for
// the tether, returns, and becomes a full rhythm by shot 8. schedule() can start from any time, so scrubbing works.
const BEATS = [
  ...[10.6, 12.2, 13.8].map((t) => [t, 0.55]),
  [19.5, 1], [21, 0.6], [22.5, 0.6], [24.4, 0.4], [26.2, 0.4],
  ...[28, 28.9, 29.7, 30.4, 31, 31.5, 31.9].map((t) => [t, 0.85]),
  [35, 0.7], [36.2, 0.7], [37.4, 0.7], [38.4, 0.8], [39.4, 0.9], [40.2, 0.9],
  ...Array.from({ length: 14 }, (_, i) => [41 + i * 0.5, 0.8 + i * 0.015]),
  ...Array.from({ length: 11 }, (_, i) => [48 + i * 0.5, 0.9]),
  [55.7, 0.9], [57, 0.7], [58.3, 0.5], [59.3, 0.3],
];
// [start, end, root note in Hz, loudness]: slow chords, silent for the tether's descent and for nightfall.
const PADS = [[0.2, 5, 55, 0.8], [5, 10, 49, 0.7], [10, 15.1, 55, 0.7], [19.4, 24.2, 65.4, 0.8], [24, 28, 82.4, 0.6], [28, 32.3, 41.2, 0.7], [32.3, 35.2, 98, 0.7], [35, 41, 55, 0.6], [41, 48, 65.4, 0.8], [48, 54.4, 73.4, 0.9], [55.7, 59.9, 55, 0.8]];
// Filtered noise: [start, end, low Hz, high Hz, loudness]. Rocket, landing, aerobraking. All are heard from inside or on Earth.
const RUSH = [[0, 2.6, 420, 90, 2.2], [5, 8.25, 160, 420, 1.1], [19.4, 21.5, 120, 900, 0.25], [28.8, 32.4, 180, 1100, 1.2], [48, 50, 200, 1500, 0.3]];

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
