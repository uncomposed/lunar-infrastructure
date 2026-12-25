// The score, made in the browser: one low pulse per lap of the loop. It starts at shot 3, stops dead as
// the tether comes down, returns, and becomes a full rhythm by shot 8. schedule() can start from any time, so scrubbing works.
const BEATS = [
  ...[[10.14, 0.55], [11.58, 0.55], [13.02, 0.55], [14.1, 0.5], [15, 0.5], [15.95, 0.6], [16.85, 0.7], [17.75, 0.8], [21.7, 1], [23.13, 0.6], [24.57, 0.6], [25.92, 0.7], [27.44, 0.9], [29.02, 0.4], [30.46, 0.4], [31.9, 0.85], [32.73, 0.85], [33.47, 0.85], [34.11, 0.85], [34.67, 0.85], [35.13, 0.85], [35.5, 0.85], [37.8, 0.7], [38.8, 0.7], [39.8, 0.7], [40.63, 0.8], [41.47, 0.9], [42.13, 0.9]],
  ...Array.from({ length: 14 }, (_, i) => [42.8 + i * 0.45, 0.8 + i * 0.015]),
  ...Array.from({ length: 11 }, (_, i) => [49.1 + i * 0.5, 0.9]),
  [56.13, 0.9], [57.3, 0.7], [58.47, 0.5], [59.37, 0.3],
];
// [start, end, root note in Hz, loudness]: slow chords, silent for the tether's last drop to the ground and for nightfall.
const PADS = [[0.2, 5.0, 55, 0.8], [5.0, 9.6, 49, 0.7], [9.6, 14.1, 55, 0.7], [14.1, 18.9, 58.3, 0.7], [21.61, 28.86, 65.4, 0.8], [28.7, 31.9, 82.4, 0.6], [31.9, 35.86, 41.2, 0.7], [35.86, 37.97, 98, 0.7], [37.8, 42.8, 55, 0.6], [42.8, 49.1, 65.4, 0.8], [49.1, 54.96, 73.4, 0.9], [56.13, 59.91, 55, 0.8]];
// Filtered noise: [start, end, low Hz, high Hz, loudness]. Rocket, landing, aerobraking. All are heard from inside or on Earth.
const RUSH = [[14.2, 15.8, 420, 90, 0.8], [16.7, 18.6, 90, 520, 0.9], [0.0, 2.6, 420, 90, 2.2], [5.0, 7.99, 160, 420, 1.1], [21.61, 24.7, 120, 900, 0.25], [32.64, 35.94, 180, 1100, 1.2], [49.1, 50.93, 200, 1500, 0.3]];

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
