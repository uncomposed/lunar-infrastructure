// node sparkle.mjs <built html, full path> <out.png>   Draws consecutive frames of four moments and marks in red what flashes for one frame only. Moving edges always show; glowing blobs or speckled surfaces are a fault.
import { createRequire } from "node:module"; import { writeFileSync } from "node:fs";
const { chromium } = createRequire("/opt/pw-browsers/")("playwright"); const [html, out] = process.argv.slice(2);
const b = await chromium.launch({ args: ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
const W = 1280, H = 720, sets = { s02: 6.2, s02b: 7.6, s03: 13.0, s04: 21.0 };
await Promise.all(Object.entries(sets).map(async ([name, t0]) => {
  const p = await b.newPage({ viewport: { width: W, height: H } }); await p.goto(`file://${html}?still=1&t=${t0}`); await p.waitForSelector("body[data-ready]", { timeout: 90000 });
  const shots = []; for (let i = 0; i < 7; i++) { await p.evaluate((t) => window.reel.seek(t), t0 + i / 60); shots.push((await p.screenshot()).toString("base64")); }
  const r = await p.evaluate(async ([shots, W, H]) => {
    const get = async (s) => { const i = new Image(); i.src = "data:image/png;base64," + s; await i.decode(); const c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d"); g.drawImage(i, 0, 0); return g.getImageData(0, 0, W, H).data; };
    const f = await Promise.all(shots.map(get)), L = (d, i) => 0.3 * d[i] + 0.6 * d[i + 1] + 0.1 * d[i + 2]; let n = 0; const map = new Uint8ClampedArray(W * H * 4);
    for (let i = 0; i < W * H * 4; i += 4) { let m = 0; for (let k = 1; k < f.length - 1; k++) { const a = L(f[k - 1], i), b = L(f[k], i), c = L(f[k + 1], i); m = Math.max(m, Math.min(b - a, b - c)); } if (m > 45) n++; const v = L(f[3], i) * 0.5; map[i] = v + m * 3; map[i + 1] = map[i + 2] = v; map[i + 3] = 255; }
    const c = document.createElement("canvas"); c.width = W; c.height = H; c.getContext("2d").putImageData(new ImageData(map, W, H), 0, 0); return { n, png: c.toDataURL().split(",")[1] };
  }, [shots, W, H]);
  console.log(name, "one-frame flashes:", r.n, "pixels"); writeFileSync(out.replace(".png", `-${name}.png`), Buffer.from(r.png, "base64")); await p.close();
}));
await b.close();
